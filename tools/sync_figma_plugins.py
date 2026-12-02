"""从 GitHub 更新 figma_plugins/<插件>/ 里的插件文件（只取仓库里已构建好的产物，不在服务器上构建）。

用法（在 /opt/pim）：
  sudo -u tlhweb .venv/bin/python tools/sync_figma_plugins.py figma2psd [分支或提交]
  sudo -u tlhweb env GITHUB_TOKEN=... .venv/bin/python tools/sync_figma_plugins.py product-image
私有仓库（product-image）要临时给 GITHUB_TOKEN（只读即可），令牌不会写进任何文件。
更新后跑 test_figma，再 systemctl restart pim（页面缓存了 ZIP），确认无误后提交。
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


def _get(url, token):
    req = urllib.request.Request(url, headers={"User-Agent": "pim-sync", "Accept": "application/vnd.github+json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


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
    # Figma2PSD 根目录 ui.html 是 npm run build 从 src/ui.html 复制来的，不一致说明作者忘了构建
    if slug == "figma2psd" and files["ui.html"] != files.get("src/ui.html"):
        sys.exit("ui.html 与 src/ui.html 不一致，请先在插件仓库 npm run build 后提交")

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
    (out / "SOURCE.json").write_text(json.dumps(
        {"repo": p["repo"], "commit": sha, "date": date, "version": version}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"{slug} 已更新到 {('v' + version + '，') if version else ''}{sha[:7]}（{date}）")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PLUGINS:
        sys.exit(f"用法：tools/sync_figma_plugins.py {{{'|'.join(PLUGINS)}}} [分支或提交]")
    sync(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "main")
