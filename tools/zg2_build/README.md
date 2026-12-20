# /zg2 生成步骤（在本机跑，服务器上没有 Chromium）

依赖：fonttools brotli lxml pillow playwright；`fontsrc/` 放 Google Fonts 的 NotoSansSC.ttf、Montserrat.ttf（可变字体）。

1. Figma MCP `get_design_context` 取各版块 → `extract.py <Claude 项目记录目录/>` 抽出代码和素材地址（`urls.txt`），下载到 `dl/`（地址 7 天后失效，要重新取）。
2. `assets.py`：长图拼接切片、右侧分栏、首屏大图、小图取景 → `site/img/`，字标 SVG 拼装 → `mark_*.svg`，尺寸写 `build.json`。
3. `build.py`：文案、版式数据 + `src/zg2.css`、`src/zg2.js` → `site/`（index.html、字体子集、`?v=` 内容哈希）。
4. 把 `site/` 放到 `www/zg2`、`site/index.html` 放到 `www/index.html`，起静态服务后用 `shots.py <网址> <输出目录>` 截图、`func.py <网址>` 核对目录和滚动。
   `ahead.py <网址>` 核对后两屏图片会提前加载。
   `phone.py <网址>` 核对六个手机样机固定在首屏。
   `hero.py <网址> <输出目录>` 核对两张封面大图没有被放大。
5. `site/` 内容同步到 `/opt/pim/zg2/`，跑 `test_zg2`。
