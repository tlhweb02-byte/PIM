# /cv2 生成步骤（在本机跑，服务器上没有 Chromium）

`/cv2` = 第一版 `/cv` 的成品（现在在 `cv_20261204/`，`/cv` 已换成 `/cv3` 的内容）+ Nike 章节 + AI 提效章节（设计稿是 Figma `GnoLvrNIX2p9JuGi2Hbqvo` 第 18～22 页和第 48～56 页）。**不要直接改 `cv2/`**：改 `src/` 或 `cv_20261204/`，再重新生成。依赖 Pillow、numpy、playwright（用本机 Edge）、fonttools、brotli。

在仓库根目录运行：

1. 生成网页（最常用）：`python -X utf8 tools/cv2_build/build.py cv_20261204 tools/cv2_build/src tools/cv2_build/nk cv2`。输出目录整个重建，`/cv/` 换成 `/cv2/`，`?v=` 按文件内容重算。`/cv` 改版后插入点对不上会直接报错，不会悄悄插错位置。
2. 改了 Nike 或 AI 提效的文案要先补字（工作台六步的文字写在 `build.py` 的 `FLOW` 里，也会一起收）：`python -I -X utf8 tools/cv2_build/font.py cv_20261204 tools/cv2_build/src <未来荧黑 Extended 目录> <NotoSansSC-VF.ttf>`（只收 `/cv` 子集里没有的字，需要 fonttools；两款都是 OFL，原字体不入库）。
3. AI 提效的图片直接放 `src/img/ai_*.webp`（插件、桌面工具和工作台的演示数据截图，没有真实项目内容）。换 Nike 图片：`assets.py <设计稿导出图目录> tools/cv2_build/nk`。楼层在长图里的位置写在 `src/floors.json`，换了长图要一起改。
4. 核对（截图存到当前目录的 `shots/`，先建好）：
   - `shot.py <d|l|w|n|m|s> <light|dark> <前缀> [calm] [only=编号,…]`：逐个滚动位置截图，报告报错和横向溢出；`sheet.py` 拼成一张看。
   - `t_act.py <click|wheel|calm|nojs>`：桌面点击、滚动帧率、减少动态效果、没有脚本。
   - `t_touch.py <light|dark>`：手机横滑、页码、看大图。
   - AI 提效章节：`shot_ai.py`（参数同 `shot.py`）截图；`t_ai.py <click|wheel|calm|nojs|touch|font>` 查跳转、拖动对比、帧率、减少动态、没有脚本、手机点击区和字体有没有漏字。
5. 同步到 `/opt/pim/cv2/`，跑 `test_cv2`。

`src/`：`ai.html` / `ai.css` / `ai.js` 是 AI 提效章节（和 Nike 共用 `nike.js` 里的 `acts` 滚动场景，`data-scene` 是 `plug` 和 `flow`）；`nike.html` 章节、`nike.css`（基础 / 手机 / 桌面三段）、`nike.js`（滚动场景，插进 `cv.js`）、`svg/` 标志和封面贴纸、`font/` 补字子集。
