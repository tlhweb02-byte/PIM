"""本机小工具「乔丹场景图自动上传」的离线测试：python -m unittest test_scene_uploader

用 openpyxl 拼一个两页的运营表（带图片、引用别的工作表的公式、定义名称），上传换成假的，不连 rako.im。
"""
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.workbook.defined_name import DefinedName
from PIL import Image

from tools import scene_uploader as su


def _png(size=(900, 900)):
  """像照片一样难压的图（随机噪点）：PNG 很大，转 JPEG 会变小"""
  import os as _os
  im = Image.frombytes("RGB", size, _os.urandom(size[0] * size[1] * 3))
  buf = io.BytesIO()
  im.save(buf, "PNG")
  return buf


class UploaderTests(unittest.TestCase):
  def setUp(self):
    self.tmp = tempfile.TemporaryDirectory()
    self.dir = Path(self.tmp.name)
    self.scene = self.dir / "IM9162-010_LSC_1440x1920.jpg"
    Image.new("RGB", (30, 40), (120, 120, 120)).save(self.scene, "JPEG")

  def tearDown(self):
    self.tmp.cleanup()

  def _book(self):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "男子"
    ws.append(["说明"])
    ws.append(["SKU", "CN", "link", "SKU", "引用"])
    ws.append(["TS0001-010", "男子羽绒夹克", f'"{self.scene}"', "JD-1", "=女子!A1"])
    ws.append(["TS0002-010", "男子夹克", "https://img.test/a.jpg", "JD-2", None])
    ws.append(["TS0003-010", "男子马甲", str(self.dir / "缺图.jpg"), "JD-3", None])
    ws.append(["TS0004-010", "男子长裤", str(self.scene), "JD-4", None])  # 同一张图只传一次
    ws.add_image(XLImage(_png()), "G3")
    other = wb.create_sheet("女子")
    other["A1"] = "女子页"
    other.add_image(XLImage(_png((300, 300))), "B2")
    wb.defined_names["女子范围"] = DefinedName("女子范围", attr_text="女子!$A$1:$B$2")
    wb.defined_names["男子范围"] = DefinedName("男子范围", attr_text="男子!$A$1:$B$2")
    path = self.dir / "1.xlsx"
    wb.save(path)
    return path

  def test_process(self):
    src = self._book()
    calls = []
    def uploader(p):
      calls.append(p)
      return "https://rako.im/api/plugin/scene/" + "a" * 32 + ".jpg"
    out, done, failed = su.process(src, uploader, log=lambda *a: None)
    self.assertEqual(out.name, "1-场景图已上传.xlsx")
    self.assertEqual(done, 2)
    self.assertEqual(len(calls), 1)  # 同一路径只上传一次
    self.assertEqual([(r, s) for r, s, _ in failed], [(5, "TS0003-010")])
    wb = openpyxl.load_workbook(out)
    self.assertEqual(wb.sheetnames, ["男子"])  # 别的工作表不带
    ws = wb["男子"]
    self.assertTrue(ws["C3"].value.startswith("https://rako.im/api/plugin/scene/"))
    self.assertEqual(ws["C6"].value, ws["C3"].value)
    self.assertEqual(ws["C4"].value, "https://img.test/a.jpg")  # 本来就是网址，不动
    self.assertEqual(ws["C5"].value, str(self.dir / "缺图.jpg"))  # 找不到的保留原路径
    self.assertFalse(str(ws["E3"].value or "").startswith("="))  # 公式换成当前值
    self.assertEqual(len(ws._images), 1)  # 第一页的图保留
    self.assertEqual(list(wb.defined_names.keys()), ["男子范围"])
    with __import__("zipfile").ZipFile(out) as z:
      names = z.namelist()
    self.assertTrue(any(n.endswith(".jpeg") for n in names))  # 大图压成 JPEG
    self.assertFalse(any("sheet2" in n for n in names))
    self.assertLess(out.stat().st_size, src.stat().st_size)
    # 新表格里 Z 列已是网址，网站不会再要求补传
    self.assertEqual(su.local_file(ws["C3"].value), "")

  def test_local_file(self):
    self.assertEqual(su.local_file('"\\\\docs\\a\\b.jpg"'), "\\\\docs\\a\\b.jpg")
    self.assertEqual(su.local_file("C:\\Users\\a.jpg"), "C:\\Users\\a.jpg")
    self.assertEqual(su.local_file("file:///C:/a/b.jpg"), "C:/a/b.jpg")
    self.assertEqual(su.local_file("file://docs/a/b.jpg"), "\\\\docs/a/b.jpg")
    self.assertEqual(su.local_file("https://img.test/a.jpg"), "")
    self.assertEqual(su.local_file(""), "")

  def test_chinese_paths_and_urls(self):
    from urllib.parse import quote
    folder = self.dir / "商品部 素材"
    folder.mkdir()
    img = folder / "JF1108-133-素材图.jpg"
    img.write_bytes(self.scene.read_bytes())
    raw = "https://img.test/prod/JF1108-133-素材图.png?etag=1&v=2"
    done_url = "https://img.test/IR4675-010-%E7%B4%A0%E6%9D%90%E5%9B%BE.png?etag=1&v=2"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["SKU", "CN", "link", "产品图link", "图片url"])
    ws.append(["TS1", "甲", str(img), raw, done_url])
    ws.append(["TS2", "乙", raw, done_url, "#N/A"])
    ws.append(["TS3", "丙", None, None, raw])
    src = self.dir / "中文.xlsx"
    wb.save(src)
    calls = []
    hosted = "https://rako.im/api/plugin/scene/" + "a" * 32 + ".jpg"
    out, done, failed = su.process(src, lambda p: calls.append(p) or hosted, log=lambda *a: None)
    ws = openpyxl.load_workbook(out).active
    encoded = "https://img.test/prod/JF1108-133-%E7%B4%A0%E6%9D%90%E5%9B%BE.png?etag=1&v=2"
    self.assertEqual((calls, done, failed), ([str(img)], 1, []))  # 网址只编码，不上传
    self.assertEqual([c.value for c in ws[2]][2:], [hosted, encoded, done_url])  # 编码过的不重复编
    self.assertEqual([c.value for c in ws[3]][2:], [encoded, done_url, "#N/A"])
    self.assertEqual(ws["E4"].value, encoded)
    # file:/// 里编码过的中文还原成真实文件名；普通路径里的 % 不动
    self.assertEqual(su.local_file("file:///C:/a/" + quote("素材图.png")), "C:/a/素材图.png")
    self.assertEqual(su.local_file("file://///docs/" + quote("nike商品部") + "/b.jpg"), "\\\\docs/nike商品部/b.jpg")
    self.assertEqual(su.local_file("C:\\a\\100%25.jpg"), "C:\\a\\100%25.jpg")
    self.assertEqual(su.encode_url("C:\\a\\素材图.jpg"), "")

  def test_no_header(self):
    wb = openpyxl.Workbook()
    wb.active.append(["模块", "名称"])
    path = self.dir / "outlet.xlsx"
    wb.save(path)
    with self.assertRaisesRegex(SystemExit, "SKU"):
      su.process(path, lambda p: "", log=lambda *a: None)

  def test_stop_on_login_or_network_error(self):
    src = self._book()
    def uploader(p):
      raise su.ApiFailed(401, "请先登录 rako.im 账号")
    out, done, failed = su.process(src, uploader, log=lambda *a: None)
    self.assertEqual(done, 0)
    self.assertEqual(len(failed), 1)  # 第一张就因为没登录失败，后面不再试
    self.assertTrue(out.exists())

  def test_login_reuses_and_saves_token(self):
    token_file = self.dir / "rako" / "token.json"
    replies = {("GET", "/me"): su.ApiFailed(401, "登录已过期"),
               ("POST", "/login"): {"token": "T1", "user": {"username": "设计师"}}}
    def fake_api(method, path, data=None, token=None, **kw):
      r = replies[(method, path)]
      if isinstance(r, Exception):
        raise r
      return r
    with mock.patch.object(su, "TOKEN_FILE", token_file), mock.patch.object(su, "api", side_effect=fake_api), \
         mock.patch("builtins.print"):
      token_file.parent.mkdir()
      token_file.write_text(json.dumps({"token": "OLD"}))
      self.assertEqual(su.ensure_login(lambda _: "设计师", lambda _: "pw"), "T1")
      saved = json.loads(token_file.read_text())
      self.assertEqual(saved["token"], "T1")
      self.assertNotIn("pw", token_file.read_text())  # 不存密码
      replies[("GET", "/me")] = {"user": {"username": "设计师"}}
      self.assertEqual(su.ensure_login(lambda _: self.fail("不该再问账号"), lambda _: ""), "T1")


if __name__ == "__main__":
  unittest.main()
