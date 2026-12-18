"""乔丹表格场景图自动上传（在自己电脑上运行，2026-12-16 用户要求）。

乔丹运营表 Z 列（表头「link」）写的是公司共享盘上的场景图路径，网站和 Figma 插件都读不到。
把表格拖到「上传乔丹场景图.bat」上（或双击后选择表格），本工具会：
1. 用 rako.im 账号登录（第一次要输账号密码，之后 30 天免登录；只在本机存登录令牌，不存密码）；
2. 读第一个工作表，从共享盘取出 Z 列的每张图，上传到 rako.im（暂存 7 天后自动删除）；
   路径里有中文、或写成 file:///…%E7%B4%A0… 都可以，传上去的文件名是纯英文数字；
   link / 产品图link / 图片url 列里带中文的网址只做编码（素材图 → %E7%B4%A0…），图已经在线上，不重复上传；
3. 另存一份「原名-场景图已上传.xlsx」：Z 列换成图片网址，只留第一个工作表，去掉外部链接，
   公式换成当前值（WPS 单元格图片的 DISPIMG 公式保留），图片压缩，一般在 10MB 以内，可直接传到网站；
4. 打开 https://rako.im/excel?brand=jordan，把新表格传上去转换即可。

只用 Python 自带的库；装了 Pillow（PIL）时会顺便压缩表格里的图片。原表格不会被修改。
网站上的源码：tools/scene_uploader.py（服务器接口见 plugin_api.py 的 POST /api/plugin/scene）。
"""
import getpass
import html
import io
import json
import ntpath
import os
import posixpath
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from pathlib import Path

VERSION = "1.1.0"
SITE = "https://rako.im"
API = SITE + "/api/plugin"
CONVERT_URL = SITE + "/excel?brand=jordan"
TOKEN_FILE = Path(os.environ.get("APPDATA") or Path.home()) / "rako" / "scene_uploader.json"
UPLOAD_LIMIT = 10 * 1024 * 1024  # 网站上传框的上限
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
LINK_HEADER = "link"
URL_HEADERS = (LINK_HEADER, "产品图link", "图片url")  # 这几列里带中文的网址要编码，Figma 才能读
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


# ---------------------------------------------------------------- 接口
class ApiFailed(Exception):
  def __init__(self, status, message):
    super().__init__(message)
    self.status = status


def api(method, path, data=None, token=None, content_type="application/json", timeout=180):
  body = json.dumps(data).encode() if isinstance(data, dict) else data
  req = urllib.request.Request(API + path, data=body, method=method)
  req.add_header("User-Agent", f"rako-scene-uploader/{VERSION}")
  if body is not None:
    req.add_header("Content-Type", content_type)
  if token:
    req.add_header("Authorization", f"Bearer {token}")
  try:
    with urllib.request.urlopen(req, timeout=timeout) as resp:
      return json.loads(resp.read() or b"{}")
  except urllib.error.HTTPError as e:
    try:
      message = json.loads(e.read()).get("error") or f"HTTP {e.code}"
    except Exception:
      message = f"HTTP {e.code}"
    raise ApiFailed(e.code, message) from None
  except urllib.error.URLError as e:
    raise ApiFailed(0, f"连不上 rako.im：{e.reason}") from None


def _load_token():
  try:
    return json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
  except (OSError, ValueError):
    return {}


def ensure_login(ask_username=input, ask_password=getpass.getpass):
  """返回登录令牌：先用本机记住的，过期了再问账号密码"""
  saved = _load_token()
  if saved.get("token"):
    try:
      user = api("GET", "/me", token=saved["token"])["user"]
      print(f"已登录 rako.im：{user['username']}")
      return saved["token"]
    except ApiFailed as e:
      if e.status != 401:
        raise
      print("登录已过期，请重新登录。")
  print("请用 rako.im 的账号登录（和网站同一个账号；密码不会保存）")
  for _ in range(3):
    username = ask_username("账号：").strip()
    password = ask_password("密码（输入时不显示）：")
    try:
      result = api("POST", "/login", {"username": username, "password": password})
    except ApiFailed as e:
      print(f"登录失败：{e}")
      continue
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(json.dumps({"token": result["token"], "username": result["user"]["username"]}),
                          encoding="utf-8")
    print(f"登录成功：{result['user']['username']}（30 天内不用再登录）")
    return result["token"]
  raise SystemExit("登录失败次数过多，请确认账号密码后再试。")


def upload_image(path, token):
  data = Path(path).read_bytes()
  return api("POST", "/scene", data, token=token, content_type="application/octet-stream")["url"]


# ---------------------------------------------------------------- 读表格
def col_index(letters):
  n = 0
  for ch in letters:
    n = n * 26 + ord(ch) - 64
  return n


def shared_strings(parts):
  xml = parts.get("xl/sharedStrings.xml", b"").decode("utf-8")
  return [html.unescape("".join(re.findall(r"<t(?: [^>]*)?>(.*?)</t>", si, re.S)))
          for si in re.findall(r"<si>(.*?)</si>", xml, re.S)]


CELL_RE = re.compile(r'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)


def cell_text(attrs, inner, ss):
  inner = inner or ""
  if 't="inlineStr"' in attrs:
    return html.unescape("".join(re.findall(r"<t(?: [^>]*)?>(.*?)</t>", inner, re.S)))
  v = re.search(r"<v>(.*?)</v>", inner, re.S)
  if not v:
    return ""
  if 't="s"' in attrs:
    return ss[int(v.group(1))]
  return html.unescape(v.group(1))


def clean_link(text):
  """去掉 Windows「复制文件地址」带的引号"""
  return (text or "").strip().strip('"\'“”').strip()


def local_file(link):
  """共享盘、本机盘符、file:// 路径 → 本机能打开的路径；网址等返回空"""
  link = clean_link(link)
  if link.lower().startswith("file:"):
    link = urllib.parse.unquote(re.sub(r"^file:/*", "", link, flags=re.I))  # %E7%B4%A0 还原成中文文件名
    link = ("\\\\" + link) if not re.match(r"^[A-Za-z]:", link) else link
  if link.startswith(("\\\\", "//")) or re.match(r"^[A-Za-z]:[\\/]", link) or os.path.isabs(link):
    return link
  return ""


def encode_url(link):
  """网址里的中文、空格转成 %XX（等同浏览器 new URL().href），已经编码过的不重复编；不是网址返回空"""
  link = clean_link(link)
  if not re.match(r"^https?://", link, re.I):
    return ""
  return urllib.parse.quote(link, safe="%/:?#[]@!$&'()*+,;=~|")


def _rels(xml):
  out = []
  for m in re.finditer(r"<Relationship\b([^>]*?)/?>", xml):
    a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
    out.append((m.group(0), a))
  return out


def _resolve(base_part, target):
  if target.startswith("/"):
    return target[1:]
  return posixpath.normpath(posixpath.join(posixpath.dirname(base_part), target))


def _rels_path(part):
  return posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")


def first_sheet(parts):
  root = parts["_rels/.rels"].decode("utf-8")
  wb_path = next(_resolve("", a["Target"]) for _, a in _rels(root) if a.get("Type", "").endswith("/officeDocument"))
  wb = parts[wb_path].decode("utf-8")
  sheets = re.findall(r'<sheet\b[^>]*?name="([^"]*)"[^>]*?r:id="([^"]+)"[^>]*/>', wb)
  name, rid = sheets[0]
  wb_rels = parts[_rels_path(wb_path)].decode("utf-8")
  target = next(a["Target"] for _, a in _rels(wb_rels) if a.get("Id") == rid)
  return wb_path, html.unescape(name), rid, _resolve(wb_path, target), [html.unescape(n) for n, _ in sheets[1:]]


def read_table(sheet_xml, ss):
  """(表头行号, {表头: 列}, {行号: {列: 文字}})：表头行是同一行有 SKU 和 CN 的那行"""
  rows = {}
  for col, row, attrs, inner in CELL_RE.findall(sheet_xml):
    rows.setdefault(int(row), {})[col] = cell_text(attrs, inner, ss)
  for r in sorted(rows):
    head = {}
    for c, v in rows[r].items():  # 同名表头取第一列（SKU 有天猫、京东好几列，和网站一致）
      if v.strip():
        head.setdefault(v.strip(), c)
    if "SKU" in head and "CN" in head:
      if LINK_HEADER not in head:
        raise SystemExit("表头里没有「link」列（Z 列），不知道场景图在哪一列。")
      return r, head, rows
  raise SystemExit("没找到乔丹运营表的表头：第一个工作表里要有一行同时有「SKU」和「CN」。")


def column_cells(table, header):
  """[(格子, 行号, SKU, 原文)]：表头下面某一列里有内容的格子；没有这一列返回空"""
  r, head, rows = table
  col = head.get(header)
  return [(f"{col}{n}", n, rows[n].get(head["SKU"], ""), rows[n][col])
          for n in sorted(rows) if col and n > r and rows[n].get(col, "").strip()]


# ---------------------------------------------------------------- 写新表格
def _fix_cells(sheet_xml, replacements):
  """Z 列换成网址；公式换成当前值（DISPIMG 单元格图片公式保留）"""
  def one(m):
    cell = m.group(0)
    ref = m.group(1) + m.group(2)
    style = re.search(r'\ss="\d+"', m.group(3))
    if ref in replacements:
      return (f'<c r="{ref}"{style.group(0) if style else ""} t="inlineStr"><is><t>'
              f'{html.escape(replacements[ref], quote=False)}</t></is></c>')
    if "<f" not in cell or "DISPIMG" in cell:
      return cell
    cell = re.sub(r"<f\b[^>]*/>|<f\b[^>]*>.*?</f>", "", cell, flags=re.S)
    if ' t="str"' in cell:
      v = re.search(r"<v>(.*?)</v>", cell, re.S)
      text = v.group(1) if v else ""
      cell = cell.replace(' t="str"', ' t="inlineStr"')
      cell = re.sub(r"<v>.*?</v>", "", cell, flags=re.S)
      cell = cell.replace("</c>", f'<is><t xml:space="preserve">{text}</t></is></c>')
    return cell
  return CELL_RE.sub(one, sheet_xml)


def _compress(data, name):
  """大于 200KB 的图转成 JPEG（最长边 1200）；没装 Pillow 或转了反而更大就原样返回"""
  if len(data) < 200 * 1024:
    return None
  try:
    from PIL import Image
  except ImportError:
    return None
  try:
    im = Image.open(io.BytesIO(data))
    if im.mode in ("RGBA", "LA", "P"):
      im = im.convert("RGBA")
      bg = Image.new("RGB", im.size, (255, 255, 255))
      bg.paste(im, mask=im.split()[-1])
      im = bg
    else:
      im = im.convert("RGB")
    im.thumbnail((1200, 1200))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85, optimize=True)
  except Exception:
    return None
  return buf.getvalue() if buf.tell() < len(data) else None


def slim_workbook(parts, replacements, compress=True):
  """只留第一个工作表的新表格（bytes）：按关系图只带上它用得到的部件"""
  wb_path, keep_name, keep_rid, sheet_path, other_names = first_sheet(parts)
  out = dict(parts)

  # 工作簿：只留第一个工作表，去掉外部链接、计算链、数据透视缓存
  wb = out[wb_path].decode("utf-8")
  wb = re.sub(r'<sheet\b[^>]*?r:id="([^"]+)"[^>]*/>', lambda m: m.group(0) if m.group(1) == keep_rid else "", wb)
  for tag in ("externalReferences", "pivotCaches"):
    wb = re.sub(rf"<{tag}>.*?</{tag}>", "", wb, flags=re.S)
  wb = re.sub(r'\s(?:activeTab|firstSheet)="\d+"', "", wb)
  def keep_name_def(m):
    text, attrs = html.unescape(m.group(2)), m.group(1)
    local = re.search(r'localSheetId="(\d+)"', attrs)
    bad = (local and local.group(1) != "0") or "[" in text or "#REF" in text or \
          any(f"{n}!" in text or f"'{n}'!" in text for n in other_names)
    return "" if bad else m.group(0)
  wb = re.sub(r"<definedName\b([^>]*)>(.*?)</definedName>", keep_name_def, wb, flags=re.S)
  wb = re.sub(r"<definedNames>\s*</definedNames>", "", wb)
  out[wb_path] = wb.encode("utf-8")
  drop_types = ("/externalLink", "/calcChain", "/pivotCacheDefinition")
  wb_rels_path = _rels_path(wb_path)
  wb_rels = out[wb_rels_path].decode("utf-8")
  for raw, a in _rels(wb_rels):
    t = a.get("Type", "")
    if (t.endswith(("/worksheet", "/chartsheet", "/dialogsheet")) and a.get("Id") != keep_rid) or t.endswith(drop_types):
      wb_rels = wb_rels.replace(raw, "")
  out[wb_rels_path] = wb_rels.encode("utf-8")

  # 第一个工作表：换网址、去公式
  sheet_xml = _fix_cells(out[sheet_path].decode("utf-8"), replacements)
  out[sheet_path] = sheet_xml.encode("utf-8")

  # WPS 单元格图片：只留这个工作表用到的
  ids = set(re.findall(r'DISPIMG\((?:&quot;|")(ID_[0-9A-Fa-f]+)', sheet_xml))
  for raw, a in _rels(wb_rels):
    if a.get("Type", "").endswith("/cellImage"):
      ci_path = _resolve(wb_path, a["Target"])
      ci = out[ci_path].decode("utf-8")
      pics = re.findall(r"<etc:cellImage>.*?</etc:cellImage>", ci, re.S)
      keep = [p for p in pics if (re.search(r'name="(ID_[0-9A-Fa-f]+)"', p) or [None, None])[1] in ids]
      if pics:
        start, end = ci.index(pics[0]), ci.rindex(pics[-1]) + len(pics[-1])
        ci = ci[:start] + "".join(keep) + ci[end:]
        out[ci_path] = ci.encode("utf-8")
      embeds = {m for p in keep for m in re.findall(r'r:embed="([^"]+)"', p)}
      ci_rels_path = _rels_path(ci_path)
      if ci_rels_path in out:
        ci_rels = out[ci_rels_path].decode("utf-8")
        for raw2, a2 in _rels(ci_rels):
          if a2.get("Id") not in embeds:
            ci_rels = ci_rels.replace(raw2, "")
        out[ci_rels_path] = ci_rels.encode("utf-8")

  # docProps/app.xml 里列着所有工作表名，不带了
  root = out["_rels/.rels"].decode("utf-8")
  for raw, a in _rels(root):
    if a.get("Type", "").endswith("/extended-properties"):
      root = root.replace(raw, "")
  out["_rels/.rels"] = root.encode("utf-8")

  # 从根关系出发，只带上用得到的部件
  keep_parts, todo = {"[Content_Types].xml"}, [""]
  seen = set()
  while todo:
    part = todo.pop()
    if part in seen:
      continue
    seen.add(part)
    rels_path = "_rels/.rels" if part == "" else _rels_path(part)
    if part:
      keep_parts.add(part)
    if rels_path not in out:
      continue
    keep_parts.add(rels_path)
    for _, a in _rels(out[rels_path].decode("utf-8")):
      if a.get("TargetMode") == "External":
        continue
      target = _resolve(part, a["Target"]) if part else _resolve("", a["Target"])
      if target in out:
        todo.append(target)

  # 压缩图片：改名 .jpeg，并改掉引用它的关系
  renamed = {}
  if compress:
    for part in sorted(keep_parts):
      if part.startswith("xl/media/") and part.lower().endswith((".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")):
        small = _compress(out[part], part)
        if small:
          new = re.sub(r"\.\w+$", ".jpeg", part)
          if new != part and new in out:
            new = re.sub(r"\.\w+$", "_c.jpeg", part)
          out[new] = small
          renamed[part] = new
    for rels_path in [p for p in keep_parts if p.endswith(".rels")]:
      owner = "" if rels_path == "_rels/.rels" else posixpath.join(
        posixpath.dirname(posixpath.dirname(rels_path)), posixpath.basename(rels_path)[:-5])
      xml = out[rels_path].decode("utf-8")
      for raw, a in _rels(xml):
        if a.get("TargetMode") == "External":
          continue
        old = _resolve(owner, a["Target"])
        if old in renamed:
          new_target = posixpath.relpath(renamed[old], posixpath.dirname(owner) or ".")
          xml = xml.replace(raw, raw.replace(f'Target="{a["Target"]}"', f'Target="{new_target}"'))
      out[rels_path] = xml.encode("utf-8")
    keep_parts = (keep_parts - set(renamed)) | set(renamed.values())

  ct = out["[Content_Types].xml"].decode("utf-8")
  ct = re.sub(r'<Override PartName="/([^"]+)"[^>]*/>', lambda m: m.group(0) if m.group(1) in keep_parts else "", ct)
  if renamed and 'Extension="jpeg"' not in ct.lower():
    ct = ct.replace("<Default ", '<Default Extension="jpeg" ContentType="image/jpeg"/><Default ', 1)
  out["[Content_Types].xml"] = ct.encode("utf-8")

  buf = io.BytesIO()
  order = ["[Content_Types].xml", "_rels/.rels"] + sorted(p for p in keep_parts if p not in ("[Content_Types].xml", "_rels/.rels"))
  with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for p in order:
      z.writestr(p, out[p])
  return buf.getvalue()


# ---------------------------------------------------------------- 主流程
def process(xlsx_path, uploader, out_path=None, compress=True, log=print):
  """上传 Z 列场景图并写出新表格；uploader(本机路径) → 网址。返回 (新表格路径, 成功张数, 失败列表)"""
  xlsx_path = Path(xlsx_path)
  with zipfile.ZipFile(xlsx_path) as z:
    parts = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}
  ss = shared_strings(parts)
  _, sheet_name, _, sheet_path, others = first_sheet(parts)
  log(f"工作表：{sheet_name}" + (f"（另外 {len(others)} 个工作表不带：{'、'.join(others)}）" if others else ""))
  table = read_table(parts[sheet_path].decode("utf-8"), ss)
  replacements, done, failed, cache = {}, 0, [], {}
  for header in URL_HEADERS:
    changed = 0
    for ref, _, _, raw in column_cells(table, header):
      url = encode_url(raw)
      if url and url != raw:
        replacements[ref] = url
        changed += 1
    if changed:
      log(f"  ✓ 「{header}」列 {changed} 个网址带中文或空格，已编码成 Figma 能读的写法")
  for ref, row, sku, raw in column_cells(table, LINK_HEADER):
    path = local_file(raw)
    if not path:
      continue  # 已经是网址了
    name = ntpath.basename(path.replace("/", "\\"))
    if not name.lower().endswith(IMAGE_EXTS):
      failed.append((row, sku, f"不是图片文件：{name}"))
      log(f"  ✗ 第 {row} 行 {sku}：不是图片文件（{name}）")
      continue
    if not os.path.isfile(path):
      failed.append((row, sku, f"找不到文件：{path}"))
      log(f"  ✗ 第 {row} 行 {sku}：找不到 {path}（确认连上了公司网络、路径没写错）")
      continue
    try:
      if path not in cache:
        cache[path] = uploader(path)
      replacements[ref] = cache[path]
      done += 1
      log(f"  ✓ 第 {row} 行 {sku}：{name}")
    except ApiFailed as e:
      failed.append((row, sku, str(e)))
      log(f"  ✗ 第 {row} 行 {sku}：上传失败，{e}")
      if e.status in (0, 401, 429):
        break  # 断网、没登录、超额：后面的也传不了
  data = slim_workbook(parts, replacements, compress=compress)
  out_path = Path(out_path) if out_path else xlsx_path.with_name(f"{xlsx_path.stem}-场景图已上传.xlsx")
  out_path.write_bytes(data)
  return out_path, done, failed


def _pick_file():
  try:
    import tkinter
    from tkinter import filedialog
    root = tkinter.Tk()
    root.withdraw()
    path = filedialog.askopenfilename(title="选择乔丹运营表", filetypes=[("Excel 表格", "*.xlsx")])
    root.destroy()
    return path
  except Exception:
    return input("把表格拖进这个窗口（或粘贴路径），回车：").strip().strip('"')


def main(argv):
  print(f"乔丹场景图自动上传 v{VERSION} · rako.im\n")
  path = argv[1] if len(argv) > 1 else _pick_file()
  if not path:
    print("没有选择表格。")
    return 1
  path = clean_link(path)
  if not path.lower().endswith(".xlsx"):
    print("只支持 .xlsx 表格（.xls 请先另存为 .xlsx）。")
    return 1
  token = ensure_login()
  print(f"\n处理：{path}")
  out, done, failed = process(path, lambda p: upload_image(p, token))
  size = out.stat().st_size
  print(f"\n上传了 {done} 张场景图（rako.im 暂存 7 天后自动删除）" + (f"，{len(failed)} 张没成功" if failed else ""))
  print(f"新表格：{out}（{size / 1024 / 1024:.1f}MB）")
  if size > UPLOAD_LIMIT:
    print("⚠ 新表格超过 10MB，网站传不上去：可以在表格里删掉用不到的图片后再运行一次。")
  if failed:
    print("没成功的行，表格里还是原来的路径，网站上会标红，可以在转换页再补传。")
  print(f"\n接下来把新表格传到：{CONVERT_URL}")
  try:
    webbrowser.open(CONVERT_URL)
  except Exception:
    pass
  return 0 if not failed else 2


if __name__ == "__main__":
  try:
    sys.exit(main(sys.argv))
  except ApiFailed as e:
    print(f"\n出错：{e}")
    sys.exit(1)
  except KeyboardInterrupt:
    print("\n已取消。")
    sys.exit(1)
