# /cv3 生成步骤（在本机跑，服务器上没有 Chromium）

`/cv3` = `/cv2` 的精简版（用户嫌作品集太长，要求单独复制一份缩短）：TUMI、Ray‑Ban、Oakley 合并成「高端配饰」一章，Arena、UGG、AI 提效收短，Nike 一项没减，还多了三段。**不要直接改 `cv3/`**：改 `src/` 或 `cv2/`，再重新生成。依赖 Pillow、playwright（用本机 Edge）、fonttools、brotli。

`cv3/` 和 `tools/cv3_build/img/`（新增的 13 张图）先不入库，等用户确认；服务器 `/opt/pim` 上有。

在仓库根目录运行：

1. 生成网页（最常用）：`python -X utf8 tools/cv3_build/build.py cv2 tools/cv3_build/src tools/cv3_build/img cv3`。输出目录整个重建，`/cv2/` 换成 `/cv3/`，`?v=` 按文件内容重算，没人引用的图会去掉。文字、数字、图片都从 `/cv2` 的页面里原样截取，不手抄；`/cv2` 改版后截不到会直接报错，不会悄悄漏掉。
2. 页面上的字有增减时要重做字体子集：
   1. 先按第 1 步生成一次；
   2. `python -X utf8 tools/cv3_build/glyphs.py glyphs.json` 收集实际用字；
   3. `python -I -X utf8 tools/cv3_build/font.py cv2/font glyphs.json tools/cv3_build/src/font <未来荧黑 Extended 目录> <NotoSansSC-VF.ttf> cv3/index.html cv3/cv.js cv3/ugg3d.js`（两款都是 OFL，原字体不入库）；
   4. 再按第 1 步生成一次。
3. 核对（截图存到当前目录的 `shots/`、`shots/n/`，先建好；同时开的浏览器不要超过 5 个）：
   - `t_len.py`、`t_len_m.py`：各章多少屏。**Nike 要一直是最长的一章**（用户要求大牌子篇幅多一点）。
   - `t_sizes.py <宽x高> <light|dark> [m]`：某个尺寸从头滚到尾，报横向溢出、没出现的内容、被裁或压住的文字、手机点击区和字号。
   - `t_act.py <click|new1|new2|wheel|calm|nojs>`、`t_ai.py <click1|click2|wheel|calm|nojs|touch|font>`：桌面点击、滚动帧率、减少动态效果、没有脚本、漏字。
   - `t_touch.py <light|dark>`、`t_rows.py <1|2>`：手机横滑、页码、看大图、样机联动。
   - `t_slow.py <d|m> [ctl]`：慢网速下，裁掉的图在开始展开时到没到（`ctl` 是不提前取的对照）。
   - `t_jump.py <d|m> [ctl]`：慢网速下从底栏跳到各章，停稳时封面和标题的图到没到。列出来的 `bg_16`、`s88_*`、`oak*` 等是压在封面下面的上一章内容，看不见，不用管。
   - `shot3.py`、`scan.py` 截图，`sheet.py` 拼成一张看，`probe.py` 查元素尺寸。
4. 同步到 `/opt/pim/cv3/`，跑 `test_cv3`。

`src/`：`cv3.css` 以第一处 `@media (max-width:820px){` 分成公共段和「手机 + 桌面」段，分别插进 `cv.css`；`cv3.js` 插进 `cv.js`；`nike.html` 是 Nike 新增三段的骨架；`font/`、`svg/` 覆盖同名文件。`imgs.py` 是从设计稿导出图裁 `img/` 用的。
