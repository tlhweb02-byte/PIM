# /cv3 生成步骤（在本机跑，服务器上没有 Chromium）

`/cv3` = `/cv2` 的精简版（用户嫌作品集太长，要求单独复制一份缩短）。顺序由用户定，和设计稿一致：Nike → AI 提效 → UGG → 专业运动（DESCENTE、Arena 合并成一章）→ 高端配饰（TUMI、Ray‑Ban、Oakley 合并成一章）。Arena、UGG、AI 提效收短，Nike 多了三段：七种比例、四套商品楼层模板，和 NIKE UI Kit 四屏（换掉了原来「贯穿所有楼层的三件事」那一屏）。用户在设计稿里移走的四屏也不放：UGG 的「目标一」工具箱、AI 大赛、扫码下载、结尾的培训；剩下的三个目标顺成一、二、三。

**不要直接改 `cv3/`**：改 `src/` 或 `cv2/`，再重新生成。依赖 Pillow、playwright（用本机 Edge）、fonttools、brotli。

`cv3/` 和 `tools/cv3_build/img/`（新增的 82 张图和 36 张小图）先不入库，等用户确认；服务器 `/opt/pim` 上有。

在仓库根目录运行：

1. 生成网页（最常用）：`python -X utf8 tools/cv3_build/build.py cv2 tools/cv3_build/src tools/cv3_build/img cv3`。输出目录整个重建，`/cv2/` 换成 `/cv3/`，`?v=` 按文件内容重算，没人引用的图会去掉。文字、数字、图片都从 `/cv2` 的页面里原样截取，不手抄；`/cv2` 改版后截不到会直接报错，不会悄悄漏掉。章节顺序、索引卡片、底栏都在这个文件末尾。
2. 页面上的字有增减时要重做字体子集：
   1. 先按第 1 步生成一次；
   2. `python -X utf8 tools/cv3_build/glyphs.py glyphs.json` 收集实际用字；
   3. `python -I -X utf8 tools/cv3_build/font.py cv2/font glyphs.json tools/cv3_build/src/font <未来荧黑 Extended 目录> <NotoSansSC-VF.ttf> cv3/index.html cv3/cv.js cv3/ugg3d.js cv3/kit.js`（两款都是 OFL，原字体不入库）；
   4. 再按第 1 步生成一次。
3. UGG 三个目标的标题是转成轮廓的 svg，只有序号和 `/cv2` 不同，由 `python -I -X utf8 tools/cv3_build/goals.py cv2/svg <未来荧黑 Extended 目录> tools/cv3_build/src/svg` 生成（文件名沿用 `/cv2` 的 `t_goal2`～`t_goal4`）。`/cv2` 改了这几个标题才要重跑。
4. 封面的七张贴纸是 svg，由 `python -I -X utf8 tools/cv3_build/stickers.py tools/cv3_build/src/stickers.json tools/cv3_build/src/svg` 生成（轮廓来自设计稿，Claude 的来自 simple-icons，CC0；角度直接写进图里）。要加减、挪位置改 `build.py` 的 `CHIPS`，电脑、手机各一套坐标；颜色、角度、留白改 `stickers.py`。挥手图由 `hand.py` 从设计稿里的原图调色得到。贴纸有哪些由用户定，见根目录 `CLAUDE.md`。
5. 核对（截图存到当前目录的 `shots/`、`shots/n/`，先建好；同时开的浏览器不要超过 5 个，`wheel` 量帧率时别同时跑别的）：
   - `t_len.py`、`t_len_m.py`：各章多少屏。**Nike 要一直是最长的一章**（用户要求大牌子篇幅多一点）。
   - `t_sizes.py <宽x高> <light|dark> [m]`：某个尺寸从头滚到尾，报横向溢出、没出现的内容、被裁或压住的文字、手机点击区和字号。
   - `t_act.py <click|new1|new2|wheel|calm|nojs>`、`t_ai.py <click1|click2|wheel|calm|nojs|touch|font>`：桌面点击、滚动帧率、减少动态效果、没有脚本、漏字。
   - `t_touch.py <light|dark>`、`t_rows.py <1|2>`：手机横滑、页码、看大图、样机联动。
   - `t_cover.py <fly|drag|fps|calm|nojs>`、`t_cover.py edge <宽x高> [dark]`：封面的入场动画、拖动、帧率（单独跑）、减少动态效果、没有脚本；`edge` 是鼠标移到四角时贴纸会不会碰到标题或出界。
   - `t_seam.py <宽x高[m]> <light|dark> [nike,ugg,…]`（第三个参数只看指定的几处，不写就是五处全看）：换章的收尾屏和封面放大，逐步截图拼成一张（先建 `shots/seam/`），并核对铺满时缩放归位、底下不露底。
   - NIKE UI Kit 四屏（截图存到 `out/k1/`，先建好）：`t_kitact.py <a|b|c|d|e>` 核对拖动玻璃、材质、高度吸附、平台、蒙层、品牌色、说明目录、键盘和各种屏宽；`t_kit.py <前缀> <d|m>` 看三种玻璃；`t_kitdoc.py <前缀>` 看十条说明；`t_kitplain.py <nojs|nogl> <前缀> [m]` 看没有脚本、没有 WebGL 时能不能看全；`t_kitlb.py` 核对楼层图点开后换成原图会不会跳；`t_fps.py [降速倍数] [m]` 量这几屏的帧率（单独跑）。
   - `t_dsc.py <d|m|nojs>`（截图存到 `shots/dsc/`，先建好）：DESCENTE 板块的看大图、横移、悬停，索引和底栏跳转，没有脚本时能不能看全。`t_sizes.py` 会把两张并排卡片里横滑的图注报成「压字」（左卡被裁掉的图注，坐标落在右卡上），画面上看不到，不用管。
   - `t_slow.py <d|m> [ctl]`：慢网速下，裁掉的图在开始展开时到没到（`ctl` 是不提前取的对照）。
   - `t_jump.py <d|m> [ctl|o]`：慢网速下从底栏跳到各章，停稳时封面和标题的图到没到；`o` 数跳过去后先取的图里有几张是目标那一章的（本机服务器是 HTTP/1.1，先后顺序和线上不一样，要准就到线上量）。列出来的 `bg_16`、`p16*`、`c17_*`、`s88_*` 是压在封面下面的上一章内容，看不见，不用管。
   - `shot3.py`、`scan.py` 截图，`sheet.py` 拼成一张看，`probe.py` 查元素尺寸。
6. 同步到 `/opt/pim/cv3/`，跑 `test_cv3`。

`src/`：`cv3.css` 以第一处 `@media (max-width:820px){` 分成公共段和「手机 + 桌面」段，分别插进 `cv.css`；`cv3.js` 插进 `cv.js`；`nike.html` 是 Nike 新增两段的骨架；`dsc.html` 是 DESCENTE 板块的骨架，图由 `dsc_imgs.py <切图目录> <img 目录>` 从设计稿切图转成 webp；`kit.html`、`kit.css`、`kit.js` 是 NIKE UI Kit 四屏的骨架、样式和交互（`kit.css` 的分段办法和 `cv3.css` 一样，数值和说明写在 `build.py` 的 `KH`、`KDOC`、`KBR`；`kit.js` 单独成文件，快看到时才加载）；`font/`、`svg/` 覆盖同名文件。`imgs.py` 是从设计稿导出图裁 `img/` 用的，UI Kit 的图由 `kit_imgs.py` 裁。`thumbs.py cv2 tools/cv3_build/img` 给显示得小的图另做小图（`-s.webp`），要加减改里面的 `WIDTH`，第 1 步会自动换上。
