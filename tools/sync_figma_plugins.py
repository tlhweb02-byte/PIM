"""从 GitHub 更新 figma_plugins/<插件>/ 里的插件文件（只取仓库里已构建好的产物，不在服务器上构建）。

用法（在 /opt/pim）：
  sudo -u tlhweb .venv/bin/python tools/sync_figma_plugins.py figma2psd [分支或提交]
  sudo -u tlhweb env GITHUB_TOKEN=... .venv/bin/python tools/sync_figma_plugins.py product-image
私有仓库（product-image）要临时给 GITHUB_TOKEN（只读即可），令牌不会写进任何文件。
更新后跑 test_figma，再 systemctl restart pim（页面缓存了 ZIP），确认无误后提交。
浣客·图层搬家 v1.9.0 起、浣客·妙笔排图 v1.3.0 起，同步完已经安装的插件下次打开就会自动更新
（plugin_api.py 直接读这里的文件，不用重启 pim-api）。
"""
import io
import json
import os
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modules.mod_figma import PLUGINS, PLUGINS_DIR, scrub  # noqa: E402

# 热更新下发的主线程代码不经过 scrub()（改了就和 code.js 里内置的对不上），所以出现 Google API Key 直接拒绝同步
GOOGLE_KEY = re.compile(rb"AIza[0-9A-Za-z_-]{30,}")


def _get(url, token):
    req = urllib.request.Request(url, headers={"User-Agent": "pim-sync", "Accept": "application/vnd.github+json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


# v1.7 起构建会把 PSD 导入脚本内联进 ui.html，替换 src/ui.html 里的这个占位（见插件仓库 scripts/build.mjs）
BUNDLE_PLACEHOLDER = b"/*__PSD_IMPORT_BUNDLE__*/"


def built_from(built: bytes, template: bytes) -> bool:
    """built 是否由 template 构建而来：没有占位时两者应完全相同；有占位时，占位前后的内容都要一致，占位处换成了脚本。"""
    if BUNDLE_PLACEHOLDER not in template:
        return built == template
    head, tail = template.split(BUNDLE_PLACEHOLDER, 1)
    return (len(built) > len(head) + len(tail) and built.startswith(head) and built.endswith(tail)
            and BUNDLE_PLACEHOLDER not in built)


def sync(slug, ref="main"):
    p = PLUGINS[slug]
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    commit = json.loads(_get(f"https://api.github.com/repos/{p['repo']}/commits/{ref}", token))
    sha, date = commit["sha"], commit["commit"]["committer"]["date"][:10]
    tar = tarfile.open(fileobj=io.BytesIO(_get(f"https://api.github.com/repos/{p['repo']}/tarball/{sha}", token)))
    files = {}
    for m in tar.getmembers():
        if m.isfile():
            files[m.name.split("/", 1)[1]] = tar.extractfile(m).read()

    for src in p["repo_files"]:
        if not files.get(src):
            sys.exit(f"仓库里缺少 {src}，未更新")
    # Figma2PSD 根目录 ui.html 是 npm run build 从 src/ui.html 生成的，不一致说明作者忘了构建
    if slug == "figma2psd" and not built_from(files["ui.html"], files.get("src/ui.html") or b""):
        sys.exit("ui.html 与 src/ui.html 不一致，请先在插件仓库 npm run build 后提交")

    # 热更新的 app.js 必须就是 code.js 里内置的那份（插件仓库 scripts/build.mjs 拼出来的），否则说明没构建。
    # code.js 在插件仓库里的路径各不相同（图层搬家在根目录、妙笔排图在 dist/），按 files 与 repo_files 的对应关系找
    code_src = p["repo_files"][[name for name, _ in p["files"]].index("code.js")]
    for _, src in p.get("update_files", ()):
        if not files.get(src):
            continue
        if files[src].decode("utf-8") not in files[code_src].decode("utf-8"):
            sys.exit(f"{src} 与 {code_src} 不一致，请先在插件仓库 npm run build 后提交")
        if GOOGLE_KEY.search(files[src]):
            sys.exit(f"{src} 里有 Google API Key，未更新")

    version = ""
    if p.get("version_in"):
        m = re.search(rb"v(\d+\.\d+\.\d+)", files[p["version_in"]])
        version = m.group(1).decode() if m else ""

    out = PLUGINS_DIR / slug
    out.mkdir(exist_ok=True)
    for src, (name, _) in zip(p["repo_files"], p["files"]):
        data = files[src]
        if name in p.get("scrub", ()):
            data = scrub(data)
        (out / name).write_bytes(data)
    for name, src in p.get("update_files", ()):
        if files.get(src):
            (out / name).write_bytes(files[src])
        else:  # 老版本没有热更新：删掉旧文件，免得 plugin_api 发出与版本不符的更新
            (out / name).unlink(missing_ok=True)
    (out / "SOURCE.json").write_text(json.dumps(
        {"repo": p["repo"], "commit": sha, "date": date, "version": version}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"{slug} 已更新到 {('v' + version + '，') if version else ''}{sha[:7]}（{date}）")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PLUGINS:
        sys.exit(f"用法：tools/sync_figma_plugins.py {{{'|'.join(PLUGINS)}}} [分支或提交]")
    sync(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "main")
