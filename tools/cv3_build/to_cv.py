"""把 /cv3 的成品另存一份给 /cv 用：python -X utf8 to_cv.py <cv3 目录> <输出目录，不能已存在>
只把路径 /cv3 换成 /cv 并按内容重算 ?v=，文字、图片、样式都不变。"""
import hashlib, re, shutil, sys
from pathlib import Path

A, B = map(Path, sys.argv[1:3])
assert not B.exists(), f"{B} 已存在"
PAGES = ("ugg3d.js", "kit.js", "late.css", "cv.css", "cv.js", "index.html")  # 先写被引用的，再写引用它们的
REF = re.compile(r"(?<!rako\.im)/cv/([\w./-]+\.(?:webp|svg|jpg|css|js|woff2))\?v=\w+")
shutil.copytree(A, B, ignore=shutil.ignore_patterns("*.bak*", "*.md", *PAGES))
for f in B.rglob("*.svg"): assert "/cv3" not in f.read_text(encoding="utf-8"), f
def stamp(m): return f"/cv/{m[1]}?v={hashlib.sha1((B / m[1]).read_bytes()).hexdigest()[:8]}"
for n in PAGES:
    s = REF.sub(stamp, (A / n).read_text(encoding="utf-8").replace("/cv3", "/cv"))
    assert "cv3" not in s, (n, re.findall(r".{0,40}cv3.{0,30}", s)[:3])
    (B / n).write_text(s, encoding="utf-8", newline="\n")
print("生成", sum(f.is_file() for f in B.rglob("*")), "个文件")
