# /zg3 生成步骤（在本机跑，服务器上没有 Chromium）

与 `tools/zg2_build` 并排放（脚本按 `../zg2` 找 zg2 的 `src/`、`site/`、`dl/`、`build.json`，按 `../ref/zg/font` 找衬线字体）。依赖同 zg2，另加 numpy。

1. Figma MCP `get_design_context` 逐屏取代码 → `extract.py <Claude 项目记录目录/>` → `urls.txt`，下载到 `dl/`（与 zg2 同名的文件内容相同，直接复用；地址 7 天后失效）。
2. `match.py`：用设计稿截图在高清原图里定位取景框（UGG 摄影在新稿里只有 1024 宽，换成 zg2 的 3122 宽原图）。
3. `panels.py`：把 6 屏的手机样机和分栏按设计代码用真实素材 3 倍渲染 → `panel/`。
4. `assets.py` → `site/img/`、`build.json`；`build.py` → `site/`（AI 工作流版块的文案和样式取自 zg2，只换配色）。
5. 核对：`shots.py <网址> <目录>` 截图、`func.py <网址>` 交互 / 静止 / 样机 / 清晰度 / 文字越界 / 页脚压字、`ahead.py <网址>` 提前加载（测时间，单独跑）。
6. `site/` 同步到 `/opt/pim/zg3/`，跑 `test_zg3`。
