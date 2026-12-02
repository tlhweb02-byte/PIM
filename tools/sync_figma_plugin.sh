#!/usr/bin/env bash
# 从 GitHub 公开仓库 tlhweb02-byte/FigmaPSD 更新 figma_plugin/ 里的插件文件。
# 只取仓库里已构建好的产物（manifest.json、code.js、ui.html、PS 脚本），不在服务器上构建。
# 用法：cd /opt/pim && sudo -u tlhweb tools/sync_figma_plugin.sh [分支或提交，默认 main]
# 更新后跑 test_figma，再 systemctl restart pim（页面缓存了 ZIP），确认无误后提交。
set -euo pipefail

REPO=tlhweb02-byte/FigmaPSD
REF=${1:-main}
DIR=$(cd "$(dirname "$0")/.." && pwd)/figma_plugin
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

curl -fsSL "https://api.github.com/repos/$REPO/commits/$REF" -o "$TMP/commit.json"
read -r SHA DATE < <(python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); print(c["sha"], c["commit"]["committer"]["date"][:10])' "$TMP/commit.json")
mkdir "$TMP/src"
curl -fsSL "https://codeload.github.com/$REPO/tar.gz/$SHA" | tar -xz -C "$TMP/src" --strip-components=1

for f in manifest.json code.js ui.html photoshop-scripts/update-text-layers.jsx; do
  [ -s "$TMP/src/$f" ] || { echo "仓库里缺少 $f，未更新" >&2; exit 1; }
done
# 根目录 ui.html 是 npm run build 从 src/ui.html 复制来的，不一致说明作者忘了构建
cmp -s "$TMP/src/ui.html" "$TMP/src/src/ui.html" || { echo "ui.html 与 src/ui.html 不一致，请先在插件仓库 npm run build 后提交" >&2; exit 1; }
VERSION=$(grep -o -m1 'v[0-9]\+\.[0-9]\+\.[0-9]\+' "$TMP/src/ui.html" | head -1 | cut -c2-)
[ -n "$VERSION" ] || { echo "ui.html 里找不到版本号" >&2; exit 1; }

cp "$TMP/src/manifest.json" "$TMP/src/code.js" "$TMP/src/ui.html" "$DIR/"
cp "$TMP/src/photoshop-scripts/update-text-layers.jsx" "$DIR/"
cat > "$DIR/SOURCE.json" <<EOF
{
  "repo": "$REPO",
  "commit": "$SHA",
  "date": "$DATE",
  "version": "$VERSION"
}
EOF
echo "已更新到 v$VERSION（$SHA，$DATE）"
