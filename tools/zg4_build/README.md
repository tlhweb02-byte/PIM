# /zg4 生成步骤（在本机跑，服务器上没有 Chromium）

设计稿是 Figma `GnoLvrNIX2p9JuGi2Hbqvo` 的 node `281:2`（19 屏）。与 `/zg3` 逐屏比对，只有三处不同：封面、AI 工作流版式、封底二维码；其余 16 屏直接取 `zg3/` 的成品，所以改那 16 屏要先改 zg3，再重新生成。依赖 Pillow、playwright（用本机 Edge）、fonttools、brotli。

1. Figma MCP `download_assets` 把新图存到 `dl/`（ugg、ua、winter、ai1～ai6、qr、word.svg；地址会失效）。
2. `font.py`：生成 `src/lat-600.woff2`（AI 屏的中等字重，Montserrat 子集）。
3. `assets.py <dl 目录> <zg4 目录>`：按设计稿取景框裁切，只缩小不放大。
4. `build.py <zg3 目录> <zg4 目录>`：替换三处、复制沿用的图和字体、写 `?v=`。样式源在 `src/`（`-m` 是手机版式），`12u` = 设计稿 12px。
5. 核对：把 `index.html` 和 `zg4/` 放进同一个目录，`serve.py <目录> <端口>` 起预览（不要用 `python -m http.server`，几个核对同时跑会拒绝连接，页面丢样式）；再跑 `shots.py`、`func.py`、`ahead.py`（参数都是网址，`shots.py` 另加输出目录）。
6. 同步到 `/opt/pim/zg4/`，跑 `test_zg4`。
