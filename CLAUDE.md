# Rako 工作台（PIM）——给 Claude 的项目说明

改代码前先读完这份说明。这里记录的是**踩过坑、实测后才定下来的决定**。不要按直觉把它们改回去；确实要改，先说明理由并征得用户同意。

所有回复、注释、提交说明都用简体中文。

## 运行环境

- 服务器：香港 VPS（RAKsmart），Ubuntu 22.04，2 核、1.9G 内存。SSH 端口 27508，用户 `root`。
- 代码目录：`/opt/pim`，属主 `tlhweb`。服务以 `tlhweb` 用户运行，git 命令也要用这个用户：`sudo -u tlhweb git ...`。
- 服务：systemd `pim.service` → `python serve.py`（先起智能扩图对外接口，再 `streamlit run app.py`，见「智能扩图对外接口」），只监听 `127.0.0.1:8501`；nginx 反向代理到它，已配 HTTPS（见下文「HTTPS / 证书」一节）。
- Python 虚拟环境：`/opt/pim/.venv`。

## 改代码的规矩

1. **同一时间只让一个会话修改网站代码。** 曾经两个会话同时改同一批文件，互相覆盖。动手前先看文件修改时间（`ls -la --time-style=full-iso`）和 `git status`。如果发现别人刚改过，先停下来问用户。
2. **改之前备份**，命名为 `原文件名.bak-简短说明`（例如 `dam_api.py.bak-net`）。`.gitignore` 已经忽略 `*.bak-*`。
3. **改完跑测试**，全部通过才算完成：
   ```bash
   cd /opt/pim && sudo -u tlhweb .venv/bin/python -m unittest test_dam test_dam_flow test_auth test_trial test_plugin_api test_cv_gate test_expand_api test_scene_store test_scene_uploader test_cv test_cv2 test_cv3
   ```
   `test_pages`、`test_expand` 等会连真实接口，比较慢，按需运行。
4. **改完要手动重启**才会生效：`systemctl restart pim`。
   - **不要**在启动参数里加回 `--server.runOnSave=true`。线上开着保存即重载时，保存文件的瞬间正在使用网站的人会看到 `KeyError` / `ImportError` 报错页。
   - 重启会断开所有人的页面，正在出图的素材生成任务要本人到页面上点「继续查询」找回。重启前先看一下有没有人在用：`ss -tnH state established "( sport = :8501 )" | wc -l`。
5. **在服务器上用 `pkill -f` / `pgrep -f` 时要小心**：`ssh pim '...'` 这条命令自身的命令行里就包含匹配串，会把自己的 SSH 会话也杀掉。
6. 不要提交、也不要在对话里贴出 `.streamlit/secrets.toml` 里的任何内容（宝尊账号、QQ 邮箱授权码、设备令牌、邀请码等）。

## Git 与 GitHub

- 仓库：`github.com/tlhweb02-byte/pim`。服务器上的 `/opt/pim` 平时停在 `main` 分支，线上运行的就是 `main` 的代码。
- 服务器用**部署密钥**（`/home/tlhweb/.ssh/id_ed25519_github`，已在 GitHub 仓库 Deploy keys 里开启写入权限）拉取和推送，已写进仓库配置 `core.sshCommand`。不要向用户索要 GitHub 令牌或密码。
- 在服务器上改完、测试通过、重启验证后，**要提交并推送**，别再让改动长期停留在工作区：
  ```bash
  cd /opt/pim && sudo -u tlhweb git add -A && sudo -u tlhweb git commit -m "说明" && sudo -u tlhweb git push origin main
  ```
  提交前用 `git status` 确认没有带上密钥、数据库、备份文件（`.gitignore` 已覆盖常见情况）。
- 推送前先 `git fetch`，看远程 `main` 有没有别人（例如云端会话）的新提交，有的话先合并再推。
- GitHub 上的 `claude/clever-edison-kla6fv` 分支有一个未合并的提交：“通过 GitHub Actions 自动部署到香港服务器”。启用前要先和用户确认，并检查它会不会覆盖服务器上未提交的改动。

## 网站账号（`modules/auth.py`）

- **不登录也能浏览网站**（用户要求，不能一进网站就让人登录）。访客可看首页；表格转化、图片压缩、智能扩图、素材生成各免费体验一次，用完后提示用邀请码注册登录（`modules/trial.py`）。
  - 品牌字体、数据统计、账号仍要登录（`/pc` 只限站长，见「其他页面」）：显示登录 / 注册页，原网址不变，登录后直接进入。`/vpn` 只凭口令，见「其他页面」。
  - 用量按访客 Cookie（`pim_trial`）记在 `data/trials.db`（不入库）。防刷：同一 IP 每项 30 天最多 5 次；智能扩图、素材生成花宝尊额度，全站 24 小时各最多 30 次（`IP_LIMIT` / `DAILY_LIMIT`）。失败会退还访客，但仍计入这两个上限。
  - 访客每次只出 1 张；看不到「我的生成记录」、技能（名字里有合作品牌）、「接着改」、宝尊验证码框和内部报错。上传有文件数、解压大小、像素限制（服务器内存小）。这些限制不要去掉。
  - 宝尊预热（`get_dam_api()`）只在有人登录时由 `app.py` 触发；访客打开素材生成页时才会用到。
- 用户名 2～20 位，中文、字母、数字、下划线，中间可以有空格（用户要求）；注册和登录都先经 `normalize_username` 去首尾空格、合并连续空格。
- 注册需要邀请码，配置在 `secrets.toml` 的 `INVITE_CODE`。清空就关闭注册；改完要重启服务。
- 账号存在 `data/users.db`（SQLite，权限 600，已加入 `.gitignore`）。密码用 scrypt 加盐哈希，登录令牌只存 SHA-256 摘要。
- 「30 天内免登录」默认勾选：Cookie `pim_session` 有效 30 天；不勾选时关闭浏览器即失效，服务端最多保留 12 小时。Cookie 通过 `st.html(..., unsafe_allow_javascript=True)` 写入，用 `st.context.cookies` 读取。
- 同一用户名连续输错 5 次密码，锁定 10 分钟（锁定记录只存在内存里，重启服务即清空）。
- 目前没有管理后台。删除用户、重置密码要直接操作数据库。
- 测试：`test_auth.py`（使用临时数据库，不影响线上账号）。
- **注册用户同步到 Google 表格**（用户要求，`modules/users_sheet.py`）：`app.py` 启动后台线程，有人注册立即写入，另外每分钟核对一次，失败自动重试，不影响注册。写「用户明细」「注册统计」两个工作表的 A～C 列（每次整列覆盖），其他工作表和列不动；时间是北京时间。
  - 表格 ID 在 `/etc/systemd/system/pim.service.d/users-sheet.conf` 的 `PIM_USERS_SHEET_ID`（不在代码仓库里），改完要 `systemctl daemon-reload` 再重启；没有这个变量就不同步，跑测试因此不会写到真实表格，不要改成写死在代码里。
  - 写入用「数据统计」同一个 Google 服务账号，表格要共享给它「编辑者」。Google API key 不能写表格（401），服务账号云端硬盘配额为 0、不能自己新建表格。
  - 只写编号、用户名、注册时间，不要写密码哈希、令牌。表格不要开「知道链接的任何人可查看」。
  - 测试：`test_users_sheet`（离线）。

## Figma 插件账号接口（`plugin_api.py`，2026-12-07 用户要求）

- 让 rako.im 的注册用户在 Figma 插件（浣客·图层搬家 v1.8.0 起、浣客·妙笔排图 v1.3.0 起、浣客·表格转稿 v1.1.0 起、浣客·切图命名 v1.1.0 起）里直接登录：插件打开后先登录，登录后才能用。账号与网站**同一套**（直接调用 `modules/auth.py` 的 `login` / `register` / `create_session` / `user_from_token` / `delete_session`，读写同一个 `data/users.db`），插件里也能凭邀请码注册。
- Streamlit 提供不了普通 HTTP 接口，所以是**单独的小服务**：只用标准库（`http.server`），不加依赖；systemd `pim-api.service` → `.venv/bin/python plugin_api.py`，以 `tlhweb` 用户运行、只监听 `127.0.0.1:8502`；nginx 把 `https://rako.im/api/plugin/` 反代过去。两份配置的模板在 `deploy/`（`pim-api.service`、`nginx-pim-api.conf`，后者放 `/etc/nginx/snippets/pim-api.conf` 并在 443 块 include）。与 pim 是两个进程，互不影响：改 `plugin_api.py` 或 `modules/auth.py` 后要 `systemctl restart pim-api`（不会断开网站上的人）。
- 接口：`POST /login`、`POST /register`、`GET /me`、`POST /logout`、`GET /health`，请求和返回都是 JSON，出错返回 `{error: 中文提示}`（与网站表单的提示相同）。
- 插件界面在 Figma 的 iframe 里（Origin 是 `null`），带不了 Cookie，所以用 `Authorization: Bearer <令牌>`，CORS 只能放开 `*`（不用 Cookie，别的网站借用不了登录状态）。令牌就是网站 `sessions` 表里的会话（只存 SHA-256 摘要），30 天有效；在网站上改密码会让插件里的登录一起失效。
- 防刷：除了 `auth` 里按用户名锁定（这个计数在 pim-api 进程里单独一份），同一 IP（nginx 的 `X-Real-IP`）10 分钟内最多 20 次登录 / 注册（`IP_LIMIT`，只存内存）。请求体最多 4KB。日志只记方法、路径、状态码和 IP，**不记请求体**（含密码），排查看 `journalctl -u pim-api`。
- 插件里注册的用户也会同步到 Google 表格：pim-api 进程不跑同步线程，网站进程每分钟核对一次时带上。
- 邀请码仍读 `secrets.toml` 的 `INVITE_CODE`（`st.secrets` 在普通 Python 进程里也能读，工作目录必须是 `/opt/pim`）；改了要同时重启 pim 和 pim-api。
- **插件热更新**（2026-12-07 用户要求，浣客·图层搬家 v1.9.0 起）：`GET /api/plugin/update/figma2psd` 返回版本、`app.js` / `ui.html` 的地址、大小、SHA-256 和 `manifest.json` 的 SHA-256；`GET /api/plugin/update/figma2psd/app.js|ui.html` 发文件。**不需要登录**（登录页本身也要能更新）。文件直接读 `figma_plugins/figma2psd/`（按修改时间缓存），所以**网站同步了插件新版本就等于发布更新**，不用重启 pim-api。
  - 插件的启动器（FigmaPSD `src/loader.ts`）把下载的新版本存在 Figma 本机，下次打开时运行；新版本 `manifest.json` 有改动（SHA-256 不同）时插件只提示去 `/figma` 重新下载。`SOURCE.json` 可写 `min_loader`（整数）要求更新的启动器，平时不用写。
  - 文件一律按 `text/plain` + `nosniff` 发，不让 `ui.html` 在 rako.im 域名下被当成网页打开。只发 `UPDATE_FILES` 白名单里的文件。
  - `app.js` 由同步脚本按 `mod_figma.PLUGINS[...]["update_files"]` 同步，只供热更新、不打进压缩包（`code.js` 里已内置同一份），同步时会核对它确实包含在 `code.js` 里；同步老版本（没有 `app.js`）时会删掉旧的 `app.js`。
  - v1.8.0 及更早的插件没有启动器，要手动下载安装一次 v1.9.0，之后才能自动更新。
  - **浣客·妙笔排图 v1.3.0 起同样支持热更新**（2026-12-07 用户要求，照搬图层搬家的启动器、`upd:` 协议和登录，`LOADER_VERSION` 同为 1）：`GET /api/plugin/update/product-image`，`UPDATE_FILES` 里是 `app.js`、`ui.html`。下发的 `ui.html` 就是 `figma_plugins/product-image/ui.html`，同步时已用 `scrub()` 清空表格 ID 和 API Key（`test_plugin_api` 核对），所以热更新后插件里这两项是空的；`app.js` 不经过 `scrub()`（要和 `code.js` 里内置的一致），同步脚本发现里面有 Google API Key 就拒绝同步。v1.2.2 及更早没有启动器，要手动下载安装一次 v1.3.0。
  - **浣客·表格转稿 v1.1.0 起同样支持热更新和登录**（2026-12-08 用户要求，照搬妙笔排图，`LOADER_VERSION` 同为 1）：`GET /api/plugin/update/table-to-figma`，`UPDATE_FILES` 里是 `app.js`、`ui.html`；界面没有预填内容，不经过 `scrub()`。v1.0.0 没有启动器，要手动下载安装一次 v1.1.0。
  - **浣客·切图命名 v1.1.0 起同样支持热更新和登录**（2026-12-17 用户要求，照搬妙笔排图，`LOADER_VERSION` 同为 1）：`GET /api/plugin/update/slice-naming`，`UPDATE_FILES` 里是 `app.js`、`ui.html`；界面没有预填内容，不经过 `scrub()`。插件 manifest 的 `networkAccess` 只放行 `https://rako.im`。v1.0.0 没有启动器，要手动下载安装一次 v1.1.0。
- 测试：`test_plugin_api`（离线，本机随机端口起真实服务，账号库、插件目录换成临时文件）。

## 素材生成（宝尊 DAM，`modules/baozun_dam/`）

### 网络背景（最重要）

这台香港服务器到宝尊（阿里云上海，3 个 IP：`106.14.206.162`、`139.196.46.90`、`47.101.184.165`）的线路**先绕道洛杉矶**（GTT），再进电信 163 骨干网。延迟 190～280ms，**丢包 10～40%**，晚高峰更严重。建立一次 TLS 连接经常要 7～25 秒，甚至超时。下面的设计都是为了应对这一点：

- **DAM 请求用独立的 `requests.Session`**（`DamAPI.http`），**不占** `api._lock`。DAM 后台只认请求头里的凭据，不需要统一认证的 Cookie（已实测验证）。只有换凭据的 UAAC 接口（`_uaac`）走共用会话和 `api._lock`。不要改回“所有请求都走共用会话加锁”，否则 DAM 的一个慢请求会把智能扩图也堵住。
- **换凭据单独一把锁**（`_login_lock`）：同一时间只有一个线程在换，已有凭据的请求直接发，不用等。
- **快失败、快重试**：`DAM_TIMEOUT = (10, 30)`，即建立连接（含 TLS 握手）最多等 10 秒，失败后按 `RETRY_BACKOFF = (1, 2, 4)` 秒换新连接重试。丢包线路上，新连接往往比干等更快成功。**不要把连接超时调回 30 秒。** 提交出图（`send`）这类不能重复的请求默认不重试，超时后会到会话里找回任务，避免重复扣费。
- **后台保活**（`start_keepalive`）：有人登录网站后（根目录 `app.py` 会调用 `get_dam_api()`），后台线程先换好凭据，之后每 50 秒读取一次模型列表，让连接不断开。实测复用连接时请求中位 0.27 秒，每次新建连接中位 4 秒、最慢 16 秒。遇到需要人工邮箱验证码时保活会自动停止，避免反复触发验证码邮件。
- **模型列表和参数缓存在磁盘**（`data/dam_options.json`），服务重启后页面直接用缓存渲染（约 0.8 秒），过期数据在后台刷新。
- 修改 `DamAPI` 类后，把 `API_VERSION` 加 1，让 `st.cache_resource` 换用新对象。

### 功能要点

- 自定义尺寸低于模型下限时（例如 GPT 系列要求总像素至少 655360，800×800 不够），自动按原比例放大到最小合规尺寸出图（800×800 → 816×816），下载前再缩回用户填的尺寸（`fit_custom_size` / `resize_to`）。
- 生成结果只显示缩略图（用户嫌原来撑满整页太大）：单张最大 420×420，多张每张最大 240×300、一行 4 张，放不下自动换行；细节点「查看大图」在弹窗里看，下载的仍是原图（`_result_gallery`、`assets/dam.css`）。不要改回 `width="stretch"`。
- 等待出图上限 18 分钟（`WAIT_TIMEOUT`）：宝尊自己约 15 分钟判「任务运行超时」，要比它多等才能显示真正的原因，不要调回 15 分钟。失败后要清掉进度条。
- GPT 图片模型带参考图时，「自动」或大尺寸容易在宝尊卡到超时（2026-12-01 连续两次，原因在宝尊一侧，样本少），页面只提醒不拦截（`slow_hint`）。
- 与智能扩图共用同一个宝尊账号（`modules/baozun_expand/baozun_api.py` 的 `BaozunExpandAPI`）。所有人共用这个账号，所以页面**不能直接列平台历史**（会看到别人的图）。
- 页面不再提供「质量」选择项（用户要求，2026-12-07），一律按「标准」（DAM 的 `low`）出图；不要加回高 / 超高。
- **技能**（2026-12-23）：`DamAPI.skills()` / `skill_options`，选中的代码放进 `skillCodes`；平台强制的不列，由 DAM 自动附加。同名技能只留一个，优先内置的那份（代码不是 `skill_` 开头）。说明来自 `/api/ai/skills`，缓存在 `dam_options.json` 的 `caps._skills`。最多选 5 个是本站自己定的。
- **接着改**（2026-12-23）：结果图可「当参考图」、送去抠图 / 放大 / 扩图（`modules/carry.py`，目标页面由 `app.py` 的 `carry.register` 登记）。「再来一张」用同样设置再出 1 张，会扣额度，`_start_again` 防连点，不要去掉。
- **任务不丢**（2026-12-23，`jobs.py`，`stats.db` 的 `dam_jobs` 表）：提交成功后立刻登记，页面刷新或等超时后本人可「继续查询」，只查不重发。只有 `JobFailed`（平台明确说失败）才算失败；断网、超时、下载中断都保留任务，这时不记统计，等有结论再记。`jobs.finish` 保证两个标签页同时查也只记一次。访客不登记，失败照旧退还次数。
- **历史按用户分开**（2026-12-23）：「我的生成记录」读本站存档（`gallery` 表，按用户名过滤），不读平台历史；「访客」「历史日志」两个名字下的图不给任何人列。
- 测试：`test_dam.py`、`test_dam_flow.py`（离线，不连宝尊）。

## 数据统计（`/stats`，`modules/mod_stats.py` + `modules/usage.py`）

- 2026-12-04 用户要求优化并接入浣客生图的数据。页面：时间范围（今天 / 近 7 天 / 近 30 天 / 本月 / 今年 / 全部 / 自定义）→ 五个指标（生图出图张数、生图任务数、压缩图片、转化表格、节约工时，非「全部」时显示与上一个同样长度时段的差值）→ 浣客生图（每日按工具堆叠的出图柱状图、按工具的任务 / 成功率 / 出图 / 平均耗时、按模型线路、按使用者）→ 图片压缩与表格转化 → 每日明细（只列有数据的日子）。超过 92 天的范围图表按月汇总。全部按**北京时间**分日（原来按服务器 UTC，`get_today_key` 已改）。
- **版式按 ui-ux-pro-max 的数据仪表盘规则（2026-12-04，用户要求）**，样式在 `assets/stats.css`（只用 motion.css 的颜色变量）：页头 → 筛选条（时间范围、图表粒度 按日 / 按周 / 按月，默认一个月内按日、半年内按周、再长按月）→ 一句话结论（`insight`）→ 五张指标卡（自写 HTML，等宽数字，环比是「箭头 + 正负号 + 较上期」，不只靠颜色）→ 浣客生图 → 压缩与表格 → 每日明细（可导出 CSV）。图表用 Altair：坐标轴带单位、悬停显示精确数值；生图图例是网页元素画的（`legend_html`，窄屏能换行，画布里的图例会被截掉）；配色 `mod_stats.PALETTE` 写死在代码里（画布读不到 CSS 变量），五色亮度都在 0.11～0.30，白底和深色底对比度都不低于 3:1，避开红绿成对，改色要守住这个范围。没数据时显示说明和去出图 / 压缩的按钮，不画空图表；Google 表格连不上有「重试」。按钮、下拉框至少 44px，窄屏时间范围按钮换行、指标卡两列。
- **两个数据来源，不要合并**：表格转化、图片压缩仍写 Google 表格「提效中台数据统计」（原有逻辑没动）；浣客生图（素材生成、智能扩图、一键抠图、图层拆分、高清放大）每次任务记一行到 `data/stats.db`（`usage.record`，SQLite，权限 600，不入库），成功和失败都记，含出图张数、上传张数、耗时、模型 / 线路中文名、使用者（未登录记「访客」）。写失败只打印，不影响出图。
- 只统计本站自己的记录：宝尊账号共用，DAM 历史里有不经过本站的任务，不要改成从 DAM 拉历史。
- 埋点在各页面拿到结果 / 报错的地方：`baozun_dam/app.py` 的 `_record`、`baozun_expand/app.py` 的 `_record`、`baozun_dam/tools.py` 的 `_record`（`USAGE_TOOLS` 对照页面 key）。非访客遇到「需要邮箱验证码」时任务还在等，不记失败。新增浣客生图工具时在 `usage.TOOLS` 加一项并埋点。
- 页面测试（AppTest）会走完出图流程：`usage._skip()` 在 `streamlit.testing.v1` 已导入且没换 `DB_PATH` 时不写线上库，测试里要写就 patch `usage.DB_PATH` 到临时文件（见 `test_usage`）。
- 上线前的历史从 journal 补录（`tools/backfill_usage.py`，使用者记「历史日志」，只有成功任务和访客失败，没有张数的按 1 张计，可重复运行会去重）：`journalctl -u pim -o short-unix --no-pager | sudo -u tlhweb .venv/bin/python tools/backfill_usage.py`（tlhweb 读不了 journal，所以由 root 管道传入）。2026-12-04 已补录 2026-11-25 起的记录。
- 「按使用者」会显示用户名，页面只给登录用户看。「节约工时」仍只按表格 0.5 小时、压缩图 0.05 小时估算，不含生图（没有依据，不要编系数）。
- 测试：`test_usage`（离线，不连 Google、不连宝尊）。

## 智能扩图的两套线路

- 登录用户可选「扩图线路」：**快速**（默认，原来的 ROSS 接口 `/iforce/art/image/imageExpand`）、**图可丽**、**火山云**（DAM 任务系统 `/api/ai/material-tasks`，`modules/baozun_dam/outpaint.py`，与素材生成共用 DAM 凭据和连接）。访客只能用快速线路。
- DAM 一律用 `FREE_EDGES` 模式：网站算好画布，换算成四边比例提交；限制是单边最多 100%、画布最大 4096、宽高比 3:1。「比例」里的「四边」可以分别设上下左右，三条线路都能用。
- DAM 用原图，点生成后才处理：画布超过 4096 先缩小；火山云传 JPEG，图可丽传带透明边的 PNG（透明区域就是扩展区域），超过上限再逐级缩小。
- **启动任务（`/run`）会扣额度，只发一次**：先记 `run_sent` 再发，超时后只查状态判断 DAM 有没有收到，不要改成自动重发。
- 结果图是临时签名地址，会过期；可到 DAM 智能扩图的历史记录找回。
- **扩展范围在预览图上直接拖**（用户要求，2026-12-03，原来「四边」是四个滑块）：`modules/baozun_expand/stage.py` + `assets/expand_stage.js` / `.css`，Streamlit 自带的 `st.components.v2` 内联组件，不用另装依赖。拖虚线框的边 / 角改扩展比例，拖原图在画布里挪位置（靠近居中、靠边会吸附），Shift 两侧对称，双击手柄归零，手柄可用键盘方向键微调。拖动中缩放比例固定，松手才发回整数百分比；回调写 `exp_edge_*` 并把「目标比例」切到「四边」，所以预设比例、自定义尺寸也能接着拖。「四边」模式右侧只剩数值和「归零」按钮，不要再加回滑块。单边最多 100%（预设本来超过 100% 的那一边以当前值为上限）。组件按 `get_bidi_component_manager()` 缓存注册，换运行时（测试）会重新注册。
- 测试：`test_outpaint`（离线）、`test_expand`。

## 智能扩图对外接口（`modules/expand_api.py`，2026-12-09 用户要求：给 AI 调用）

- `https://rako.im/api/expand/`：`GET /health`、`GET /options`（参数说明，给 AI 看）、`POST /jobs`（JSON 里 `image` 为 base64，或 multipart 的 `image` 文件）→ 202 和任务编号、`GET /jobs/<id>?wait=50`（长轮询，任务结束立刻返回）。参数与网站页面一致：`route` quick / tukeli / volcengine，`count` 1～4，扩展方式三选一（`ratio`+`expand`+`anchor` / `width`+`height` / `top` `bottom` `left` `right` 百分比），`prompt` 只对 DAM 线路。结果是平台临时签名地址。出错返回 `{error: 中文提示}`，报错过 `public()`，不出现「宝尊」。
- **跑在网站进程里**（后台线程，只听 `127.0.0.1:8503`），不放 pim-api：要和网站共用同一个平台登录会话（`get_api()`）和 DAM 连接 / 保活，两个进程各自登录会各自触发邮箱验证码。出图流程直接复用页面的 `prepare_image` / `compute_canvas` / `outpaint` / `material.execute`，DAM 启动只发一次的规矩不变。代价：重启 pim 会丢掉进行中的接口任务（任务表只存内存，结束后保留 24 小时）。
- Streamlit 只在有人打开网页时才运行 `app.py`，所以 `pim.service` 改由 `serve.py` 启动（drop-in `/etc/systemd/system/pim.service.d/expand-api.conf`，模板 `deploy/pim-expand-api.conf`）：先起接口再 `streamlit run app.py`。`app.py` 里的 `expand_api.start()` 是兜底，重复调用只起一次。不要删 `serve.py` 或改回直接 `streamlit run`，否则重启后接口要等第一个访客才可用。
- nginx：`/etc/nginx/snippets/pim-expand-api.conf`（模板 `deploy/nginx-pim-expand-api.conf`，443 块 include，备份 `pim.bak-expandapi`），请求体上限 21m、读超时 90 秒。
- 鉴权 `Authorization: Bearer <密钥>`：密钥属于网站账号，存 `data/users.db` 的 `api_keys` 表（只存 SHA-256，`rk_` 开头，不过期），`sudo -u tlhweb .venv/bin/python -m tools.api_keys create <用户名> [备注]` / `list` / `revoke <编号>`；也接受网站 / 插件登录令牌。用户 `longhui` 有一把「AI扩图」（#1）。只给注册用户，不走访客体验。
- 限制（`expand_api.py` 顶部常量）：图片 15MB、6000 万像素；每人同时 2 个、全部同时 4 个、每人每天 100 个（只存内存）。平台需要邮箱验证码时任务失败并提示站长到网站智能扩图页输入。每次任务照常记 `usage.record("expand", …)`，使用者是账号名。日志只记方法、路径、状态码、IP，不记请求头（含密钥）。
- 测试：`test_expand_api`（离线，假平台接口，本机随机端口起真实服务）。

## 生图记录（`/gen-log`，`modules/mod_gen_log.py`，2026-12-23 用户要求）

- 只给 `longhui`（`mod_pc.OWNER`）看：素材生成有谁在用、每天出多少图、图片本身。入口在「更多」，权限规则与 `/pc` 相同，页面内部再核对一次身份（里面是所有人的图和描述，不要放开）。
- 次数、张数来自 `stats.db` 的 `events`；图片存档在同一个库的 `gallery` 表和 `data/gallery/`（`modules/gallery.py`，最长边 1024 的预览图，不入库）。原图不存，按编号从 DAM 取。
- 素材生成页成功出图后调用 `_archive` 存档，失败只打印。页面中途断开的任务，要等本人回来点「继续查询」取到图后才有记录和存档。
- 上线前的图用 `tools/backfill_gallery.py` 从 DAM 历史补录（只读、复用缓存登录、不触发验证码，可重复运行）。
- 测试：`test_gen_log`（离线）。

## 一键抠图 / 图层拆分 / 高清放大（`modules/baozun_dam/tools.py`）

- 从宝尊 DAM 搬来的图像处理工具（用户要求），网址 `/cutout`、`/layers`、`/upscale`，收在导航「浣客生图」的下拉菜单里，**只给登录用户**（每次都扣宝尊额度）。
- 抠图、放大与 DAM 扩图共用任务系统 `material.py`；图层拆分是单独的接口 `layers.py`（`POST /api/ai/layer-decompositions` 提交即扣额度）。扣额度的请求都只发一次，网络中断不重发。
- 一次最多 5 张、单张 6000 万像素（服务器内存小），不合 DAM 限制的图先自动缩小、转格式（`normalize`）。各模型的限制抄自 DAM 的能力接口，写在文件顶部。
- **生图相关页面不出现「宝尊」中文名**（用户要求）：文案写「平台」，接口返回的报错和说明显示前过 `public()`（`baozun_expand/app.py`）。代码注释、日志不受限；`account_api.py` 里识别验证码邮件的关键词「宝尊」不能改，否则收不到验证码。`test_pages` 会检查。
- 导航「浣客生图」（用户定的名字，原来叫素材生成；页面本身仍叫素材生成）：鼠标移上去展开智能扩图（排第一，用户要求，2026-12-03）、三个工具和图片压缩，点按钮直接进素材生成；触屏和键盘点一下展开、菜单里多一项素材生成。是 Streamlit 的分组菜单加 `assets/nav.js` 的悬停脚本，「浣客软件库」是同一套脚本，用图标 `photo_library` / `auto_awesome` 认按钮（点按钮进哪页在 `nav.js` 的 `HOME`）；位置和高亮在 `motion.css`（Streamlit 固定把分组排在普通页面后面，靠 order 挪）。改页面网址要同步 `nav.js`。
- 没做：图层拆分的手动框选、批量，从 DAM 素材库选图、入库。
- 测试：`test_tools`（离线）。

## 宝尊线路守护（服务器系统层，不在代码仓库里）

- 曾尝试让宝尊流量经用户家里的小米路由器（Tailscale 子网路由）中转。实测发现家宽也是上海电信，同样要经过绕道美国的那段拥堵线路，晚高峰反而比直连更差（HTTPS 成功率 5/20 对比直连 14/20）。**目前设置为强制直连。**
- 守护脚本：`/usr/local/bin/baozun-route-guard.sh`，由 `baozun-route-guard.timer` 每分钟运行一次。
  - 模式开关：`/etc/baozun-route.mode`，写 `direct` 为强制直连（当前设置），写 `auto` 为“经路由器能连上宝尊就走中转，连不上自动切回直连”。
  - 切换记录：`journalctl -t baozun-route`。
  - 直连是靠优先级 5000 的 `ip rule`（`to <宝尊IP> lookup main`）绕开 Tailscale 路由表 52 实现的。
- 路由器端（`xiaomi-be6500pro`）：Tailscale 发布了宝尊的 3 个 `/32` 路由（已在 Tailscale 后台批准），防火墙放行规则由 `/data/tailscale/fw_ts.sh` 在开机时加载。
- **根治办法是换成带 CN2 GIA 或大陆优化线路的香港服务器**，到上海约 30ms，基本不丢包。

## HTTPS / 证书（服务器系统层，不在代码仓库里）

- 域名 `rako.im`（含 `www.rako.im`）已解析到本机公网 IP `107.149.102.74`（A 记录），未套 CDN，直连 nginx。
- 证书用 **Let's Encrypt**，由 **certbot（nginx 插件）** 签发和部署：`certbot --nginx -d rako.im -d www.rako.im`。证书路径 `/etc/letsencrypt/live/rako.im/`。
- nginx 配置 `/etc/nginx/sites-available/pim`：443 块由 certbot 写入（含 Streamlit 的 websocket 代理头，`X-Forwarded-Proto $scheme` 让 Streamlit 识别为 https、走 wss）；80 块对 `rako.im`/`www.rako.im` 返回 301 跳转到 https，其它 Host（含裸 IP 访问）返回 404。
- **自动续期**：`certbot.timer`（systemd）每天检查，临近到期自动续并 reload nginx，无需手动干预。手动验证续期：`certbot renew --dry-run`。
- 443 开了 HTTP/2（`listen 443 ssl http2`，备份 `pim.bak-h2`）；Streamlit 的 WebSocket 由浏览器另开 HTTP/1.1 连接，不受影响。
- 压缩和搜索文件：`/etc/nginx/snippets/pim-web.conf`（模板 `deploy/nginx-pim-web.conf`，443 块 include，备份 `pim.bak-web`，2026-12-23）。nginx 默认只压 HTML，Streamlit 的 JS、CSS 要靠这里的 `gzip_types`，不要删。
- TCP 拥塞控制用 BBR（`/etc/sysctl.d/60-pim-bbr.conf`、`/etc/modules-load.d/pim-bbr.conf`）：到国内电信、联通丢包多，cubic 一丢包就大幅降速。要还原就删这两个文件并 `sysctl -w net.ipv4.tcp_congestion_control=cubic`。
- 改 nginx 配置前先备份（已有 `pim.bak-https-*`）；`nginx -t` 通过再 `systemctl reload nginx`（reload 不断连接，比 restart 温和）。

## 其他页面

- 顶部导航：首页、Rako 工作台（2026-12-22 用户要求，`https://work.rako.im`，独立站点、新标签页打开，首页第二屏「Rako 工作台」的「开始使用」也进这里，地址是 `mod_home.WORK_URL`；导航项和「开始使用」按钮**所有人可见**，包括未登录的访客（2026-12-23 晚用户要求；当天中午曾改成只给 `longhui` 看，已取消）；工作台凭邀请码使用，由它自己的登录页把关）、浣客生图（悬停菜单，点按钮进素材生成：智能扩图 `/expand`（用户要求放第一个，2026-12-03，原来是单独的顶层链接）、一键抠图、图层拆分、高清放大、图片压缩）、浣客软件库（悬停菜单，分三组：浣客·图层搬家 `/figma`、浣客·妙笔排图 `/figma-product`、浣客·表格转稿 `/figma-table`、浣客·切图命名 `/figma-slice`，然后是 Orca 插件 Claude 账号总览 `/claude-accounts`，最后是独立软件快下图 `/kuaixiatu`）、表格转化 `/excel`（2026-12-16 用户要求与作品集对调）、账号页（显示用户名）、「更多」下拉菜单（最前面是 AI 服务 `/ai`，它有二级菜单：Claude 检测 `/Claude`、ChatGPT 检测 `/gpt`、分流测试 `/split`、模型指纹检测、Agent 编程榜（2026-12-23 用户要求，原来是单独的「AI 服务」悬停菜单）。Streamlit 不支持多级菜单：`app.py` 里仍是平级，`motion.css` 在「更多」里隐藏这五项，`nav.js` 末尾一段复制出 `.rako-sub` 浮层，点击转给隐藏的原链接；触屏点第一下展开、第二下进 `/ai`，手机侧栏改为缩进显示。改网址要同步这两个文件；然后是作品集 `/cv`（所有人可见）、品牌字体、数据统计、电脑开关 `/pc`、VPN 订阅 `/vpn`）。`/vpn` 凭口令。
- **`/pc`（电脑开关）只限 `longhui` 账号**（用户要求，`mod_pc.OWNER`，在 `app.py` 判断）：其他账号没有这个页面（显示「页面未找到」），未登录访问只显示登录页且导航里不出现。不要把 `longhui` 账号删掉后放任别人注册同名账号。
  - 03 号（ThinkStation P328，原名 Apple iMac）经家里 NAS 唤醒，服务器要走 Tailscale 到家里；2026-12-19 实测丢包约 60%、会整段断开约 30 秒，开机报「连接 NAS 失败：TimeoutError」。所以 `wake_via_nas` 连不上时最多试 5 次（约 1 分钟），密码错误不重试、唤醒命令发出后不重发。不要改回只连一次。
- `/vpn`（VPN 订阅，`modules/mod_vpn.py`）：FlowerCloud 订阅更新开关、账号密码复制、各客户端订阅链接和图文教程。配置在 `secrets.toml` 的 `[vpn]`（portal / account / account_password / links），不入库。
  - 开关链接是抓包得到的 GET 请求 `clientarea.php?action=productdetails&id=<产品ID>&V2raySocksAction=ActivateSublink&Serviceid=<产品ID>`，返回 `success`，只靠浏览器登录 Cookie 鉴权。页面按钮只是让用户在**自己的浏览器**里打开它。
  - **不要改成服务器代调**：flower.yt 全站在 Cloudflare 人机验证之后（服务器请求 403），`cf_clearance` 与浏览器指纹、IP 绑定；订阅接口也拒绝机房 IP（2026-11-29 实测）。
  - 页面左侧竖排导航切换三部分：01 订阅开关 / 02 订阅链接 / 03 合租分摊，选中项写进网址 `?tab=switch|links|split`。`[vpn]` 里设了 `password` 时要先输口令。
  - **`/vpn` 不需要网站账号，凭口令进入**（用户要求）。只有配置了 `password` 才对未登录的人开放（`is_public()`）；清空口令后未登录的人会看到登录页，不要改成直接放行。
  - 输对口令后 30 天内免重输：Cookie `pim_vpn` 存“到期时间 + HMAC 签名”，密钥在 `data/vpn_cookie.key`（不入库，权限 600）。改口令或删掉密钥文件，所有人都要重输。
  - 口令是唯一一道门，所以同一 IP 连续输错 5 次锁 10 分钟（按 nginx 的 `X-Real-IP`，只存内存，重启即清空），不要去掉。
  - 03 合租分摊（`modules/vpn_split.py`）由用户提供的「合租分摊计算器.html」移植，与原网页 JS 对照 301 组随机数据结果一致。数据存 `data/vpn_split.json`（不入库），页面上点「保存并计算」写入；表格控件的 key 带 `rev`，每次保存后换新，避免 data_editor 的旧编辑记录叠加到新数据上。
  - 测试：`test_vpn`、`test_vpn_split`（离线，页面测试把合租数据换成临时文件）。
  - 复制框是自己用 `execCommand("copy")` 写的：这是当初网站只有 HTTP、浏览器没有 `navigator.clipboard` 时的方案。现已配 HTTPS，`navigator.clipboard` 可用，但这个自写复制框仍正常工作，保留。
- `/ai`（AI 服务，`modules/mod_ai.py` + `assets/ai.css`）：对外的远程配置服务介绍页，不需要登录；套餐价格、电话（微信同号）、退款约定都在文件顶部的常量里。文案是自己写的，参考过 aiip.si/service 的套餐结构，不要照搬它的原文；价格按它的 50% 定、去掉五毛（49 / 199 / 449），标为「活动价，随时涨价」，不显示划线原价、不做假倒计时。用户要求：退款一律写「协商」，不写比例；不提供 KYC 陪跑。版式按 ui-ux-pro-max（2026-12-04，用户要求）：首屏有「微信 / 电话咨询」（实心，跳 `#ai-contact`）和「查看套餐」（描边，跳 `#ai-plans`）两个按钮，下面三条卖点 `HIGHLIGHTS` 只写本页流程、退款里已有的事实；自助检测入口紧跟首屏、四个一排，作为次要入口；每张套餐卡底部有「立即咨询」，推荐档是深色卡片加一圈描边（深色模式下靠描边区分）；红色只用在活动价通知条和价格旁的描边小标签；章节标题是 `h2`；按钮、链接有焦点框，点击区至少 44px，减少动态效果时不做过渡；颜色只用变量，黑色卡片上的文字色集中在 `ai.css` 顶部。导航排在首页后面，首页第一屏也是它（首页上显示为「浣客 AI」（2026-12-03 用户要求去掉「服务」两个字，小字是全站 slogan「AI 生图、智能扩图，Claude / ChatGPT 配置，一站搞定。」），`mod_home.DISPLAY`，中间「AI」两个字是流光动效，样式在 `home.css` 末尾，右侧播放商品图扩成海报的粒子演示，开了「减少动态效果」时显示静态画面；用户要求，在浣熊 Logo 的网站标题屏之前；`mod_home.SECTIONS` 与 `particles.js` 的 `SHAPES` / `VIEWS` 顺序要一致）。
- 检测类页面：`/Claude`（小写 `/claude` 是隐藏的同一页）、`/gpt`（ChatGPT 检测）、`/split`（分流测试），不需要登录，收在导航「更多」→「AI 服务」的二级菜单（用户要求，2026-12-23，原来在「AI 服务」悬停菜单），`/ai` 顶部也有入口（`mod_ai.CHECKS`）。功能参考 aiip.si 的同类页面，代码、文案、样式自己写，**不照搬原文，不调用它的 `/api`**。
  - 入口 `modules/mod_claude.py` / `mod_gpt.py` / `mod_split.py`，公共部分 `modules/netcheck.py`。脚本：`assets/netlib.js`（公共函数）拼 `netcheck.js`（Claude、ChatGPT 共用，差异在 CFG）或 `split.js`（网站清单 `GROUPS`）；样式 `netcheck.css`。
  - 全部在访客浏览器里检测，不经过本站服务器（数据源：`/cdn-cgi/trace`、ipip.net、ipquery.io、ipwho.is、ipleak.net、官方状态页；国内站点另用网易、字节、爱奇艺 CDN）。远程返回的内容只用 `textContent` 写入。换数据源或加网站前先在浏览器里确认允许跨域，并同步更新页面底部的说明。
  - 网站 Logo 在 `static/logos/`（各站 favicon，48px PNG，文件名就是脚本里的 key），国旗在 `static/flags/`（flagcdn，公有领域，按两位国家代码）。`static/` 通过 `/app/static/` **公开访问，不要放别的文件**。国旗在脚本里用 emoji 表示、显示时换成图片（Windows 的 Chrome 不显示国旗 emoji），导出报告时去掉。加网站时补一个 Logo，没有也不会报错。
- 首页粒子（`assets/particles.js`，用户要求细腻）：WebGL2 画约 2 万个小圆点（手机 7000），不支持时退回 Canvas 2D 小方点（1 万 / 3000）；不要改回少而大的带光晕粒子。取点是格子加抖动（疏密均匀），不要改成纯随机；平均帧长超过 24ms 会自动少画（最少 35%）。文件每次打开首页都现读，改线上文件会立刻生效，先在副本里试。内置浏览器没有 WebGL，测着色器用无头 Chromium（`--use-angle=swiftshader`）。
- 首页左右交替（用户要求，手法参考 91ais.com，代码自己写）：桌面端单数屏文案在右、粒子在左，`particles.js` 的 `leftSide()` 与 `home.css` 的 `.st-key-home-sec-1/3/5` 要一致；769px 以下不交替：文案靠上（第一屏 `padding-top: 7vh`、其他屏 18vh），粒子在下方居中（`cy = 0.64` 屏高，大小也受屏高约束）；窄屏没有横穿的路程，过渡时粒子拉成一股从侧边划弧再收拢（`swing`，左右交替）；窄屏图形还要跟着滚动走（`follow = 0.4`，按章节实际位置视差，过渡时从上一屏的位置流到下一屏的位置），不要改回固定位置（手指一滑只有文字动、粒子像钉在原地，用户反馈），和桌面端一样是流过去的，不要改回原地变形（用户要求手机端也要无缝衔接），不要改回文案居中、粒子贴底（手机上半屏会空出一大块，用户反馈）。衔接靠四点，不要拆掉：滚动进度带惯性；粒子各自动身（靠近目的地一侧先走），收成一股横穿屏幕边飞边变形，不整块平移、不炸开；约 9% 的粒子是常驻尘埃，不变形；文案按离屏幕中线的距离淡出（`--home-show`，默认 1）。每屏高 116vh 是留给横穿的路程。「减少动态效果」时不横穿，直接换形态。
- 首页章节按顶部导航排序（用户要求，`mod_home.SECTIONS`）：AI 服务（第一屏不动）、网站标题、浣客生图、浣客软件库、作品集、表格转化，共 6 屏；账号、电脑开关、VPN 订阅不放。**Claude / ChatGPT 检测、图片压缩、智能扩图、品牌字体、数据统计 2026-12-24 用户要求从首页移除，不要加回来**（页面和导航入口都还在）。每屏一个粒子形态，`particles.js` 的 `POINTS` / `VIEWS` 顺序要一致：商品图扩成海报、浣熊、图片、拼图、作品卡片、网格（去掉的几屏的形态已从脚本删除，要用从 git 历史找）；视角左右要跟着单双数屏换正负号。增减章节后 `home.css` 的右侧选择器也要跟着改。作品集链接是网址，新标签页打开。
- 首页每屏的按钮（ui-ux-pro-max，2026-12-04，用户要求）：原来是「→ 打开」文字链接，改成高 44px 的胶囊按钮，文字写清去处（`mod_home.CTA`，按首页上的名字取，没写的显示「打开」）；前两屏实心、其余描边，样式在 `home.css`「每屏的按钮」一段。右侧章节圆点外观不变，`home.css` 用伪元素把点击区扩到 44px 宽并加焦点框，没有改 `particles.js`。增减章节时给 `CTA` 补一条。第一屏有两个按钮（2026-12-23 用户要求）：实心「了解 AI 服务」和次按钮「免费试用生图」（`mod_home.TRIAL`，进素材生成 `/dam`，访客免费体验 1 次），所有人看到的一样。
- **右侧章节圆点是一个共用的选中胶囊**（2026-12-04，用户按「界面连续性动画改造规范」要求，模式 g）：`particles.js` 的 `syncDots`。11 个圆点固定 6px、间距 10px，只用 `transform` 定位；选中位空出 16px，跟着滚动进度连续打开 / 合上，相邻圆点平移让位。胶囊（`nav` 的最后一个子元素，`aria-hidden`）只改 `translateY` + `scale`，两端各自追目标：顺着运动方向的一端快（速率 34/秒）、另一端慢（桌面 10/秒约 0.3 秒、手机 7/秒），途中拉长、最长时宽度约 85%，中途反向从当前帧接着走。被胶囊整个盖住的圆点不画（否则从圆角抗锯齿边上透出来），静止画面与原来「选中点变成 6×22」逐像素一致。不要改回给 `height` 做动画。「减少动态效果」时直接落到最近一屏、不拉伸。当前圆点带 `aria-current`。
- 首屏海报演示依次播放商品原图（1080 × 1080）、横版扩图（1920 × 1080）和两个替换场景，随后回到原图。
- 首页海报演示与标题「AI」联动：左边标题的「AI」先是黑色，右边商品图场景分出粒子流飞过去，从右往左点亮，之后留少量细流，滚到第二屏归零、回来重播。`particles.js` 的 `link()` 在第一屏容器上写 `--ai-charge` / `--ai-pulse`，`home.css` 据此显示；默认值 0 就是黑色，去掉脚本里的赋值左边会一直黑。开了「减少动态效果」时直接彩色、不飞粒子。
- **浣客软件库**（导航下拉菜单，2026-12-24 用户要求，原来叫「Figma 插件」）：用户自己做的插件和软件都在这里，按「装在哪个软件里」分三组：Figma 插件（四款）、Orca 插件（Claude 账号总览）、独立软件（快下图），组名前放对应软件的 logo，要一眼看出是谁的插件。
  - Streamlit 的菜单不能再分组：组名和 logo 是 `motion.css` 用 `::before` 加在每组第一项上面的（按网址认），电脑下拉菜单和手机侧栏共用；logo 是三个变量 `--host-figma`、`--host-orca`、`--host-app`，页脚同一栏每项前面也用它们（`footer.css`）。
  - 增减软件、改顺序时同步：`app.py` 的 `plugins`、`motion.css` 的组名、`nav.js` 的 `data-figma`、`site_footer.COLUMNS`、`footer.css`、`mod_home.SECTIONS` 那一屏的说明；`test_pages` 会核对菜单顺序和组名。
- **Figma 插件**（`modules/mod_figma.py` + `assets/figma.css`）：在导航「浣客软件库」菜单的第一组（菜单排在浣客生图后面，用户要求），四个插件各一页介绍和下载，不需要登录。都是用户自己做的插件。
  - `/figma` 浣客·图层搬家（原 Figma2PSD-Pro，画板导出分层 PSD），GitHub **公开**仓库 `tlhweb02-byte/FigmaPSD`；`/figma-product` 浣客·妙笔排图（原 商品图片生成器 / Product Image Generator，从 Google 表格填 Figma 商品卡），GitHub **私有**仓库 `tlhweb02-byte/ProductImageGenerator-order-fixed`，页面上不放源码链接。
  - 菜单与「浣客生图」同一套（但没有自己的页面，点按钮保持展开）：`app.py` 的分组 `:material/extension: 浣客软件库`，`nav.js` 的 `ICONS` 靠图标 `extension` 认按钮、`data-figma` 高亮，`motion.css` 用 order 12 排位。改网址要同步 `nav.js`。
  - 插件文件在 `figma_plugins/<插件>/`（各仓库里已构建好的产物），版本和来源提交记在 `SOURCE.json`；各插件的文案、文件清单都在 `mod_figma.PLUGINS`。下载时在内存里打成 ZIP（插件名文件夹 + 安装说明），按文件修改时间缓存。不要在服务器上构建插件。
  - **浣客·妙笔排图原版界面预填了用户的 Google 表格 ID 和 API Key，本仓库是公开的**：入库前由同步脚本、打包时再由 `scrub()` 清空这两个输入框（用户选择清空，使用的人填自己的）。不要把原版 `ui.html` 直接放进来，`test_figma` 会检查。
  - 插件更新后：`sudo -u tlhweb .venv/bin/python tools/sync_figma_plugins.py figma2psd`（公开仓库；图层搬家 v1.9.0 起、妙笔排图 v1.3.0 起，同步完已安装的插件下次打开自动更新，见「Figma 插件账号接口」）；私有仓库要临时给只读令牌，从标准输入传进环境变量，不要写进文件或命令行：`read -rs T; sudo -u tlhweb env GITHUB_TOKEN="$T" .venv/bin/python tools/sync_figma_plugins.py product-image`。然后跑 `test_figma` → `systemctl restart pim` → 提交。
  - FigmaPSD 从 v1.7 起，构建会把 PSD 导入脚本内联进根目录 `ui.html`（替换 `src/ui.html` 里的 `/*__PSD_IMPORT_BUNDLE__*/` 占位），所以两份文件不再完全相同；同步脚本的 `built_from()` 按「占位前后完全一致」核对，仍能发现作者忘了构建（2026-12-07）。
  - 浣客·图层搬家 v1.8.0 起要先登录 rako.im 账号才能用（接口见上文「Figma 插件账号接口」）。介绍页和下载仍不用登录（「免费下载」不变）；文案在 `PLUGINS["figma2psd"]` 的 `login`（安装步骤里的「登录账号」一步、压缩包安装说明都取它）、`needs`、常见问题前两条，首屏版本信息后面有「需登录 rako.im 账号」。妙笔排图 v1.3.0 起插件本身也要登录（同一套接口），介绍页同样补上了登录说明（2026-12-07 用户确认，原来不加这一步）：`login` 两款共用常量 `mod_figma.LOGIN`，常见问题前两条由 `_login_faq(起始版本, 断网不影响的操作)` 生成，`needs` 写上 rako.im 账号；`test_figma` 两款都检查。
  - 妙笔排图 v1.3.0 起插件仓库改为 `npm run build` 构建（esbuild）：源码在 `src/`，产物 `dist/code.js`（启动器 + 内置版本）、`dist/app.js`（热更新下发，`update_files` 的 `("app.js", "dist/app.js")`）、`dist/ui.html`；版本号只在插件仓库 `package.json` 的 `version`，构建时写进 `dist/ui.html`（并核对它是文件里第一个 `vX.Y.Z`，网站据此认版本）。同步脚本按 `files` / `repo_files` 的对应关系找 `code.js`（图层搬家在根目录、妙笔排图在 `dist/`），核对 `app.js` 包含在里面。
  - 插件名以 manifest.json 的 `name` 为准（Figma 菜单里显示的名字、压缩包文件夹名），作者改名后要同步改 `PLUGINS` 的 `name` / `nav` 和 `use` 里的菜单路径；导航、首页的标题都取自 `nav`（首页 `mod_home.SECTIONS` 按标题取页，要一起改）。版本号从各插件 ui.html 里的 `vX.Y.Z` 读。
  - **介绍页风格与 `/claude-accounts` 统一**（用户要求，2026-12-23，原来参考 pszhuli.com）：苹果产品页那种科技风，大标题、大留白、少量短句，产品界面当主角；黑白灰打底，蓝色表示能点和选中，绿、橙、红只表示状态。四页共用 `modules/figma_page.py` + `assets/figma.css`，顺序：居中大标题 + 主视觉 → 三个痛点（第二屏直接讲痛点，用户要求，2026-12-03）→ 图文行 →（可选）界面介绍 → 居中大卡 → 便当格 →「看看实际操作」（分段按钮 + 深色窗口里的插件真实界面，纯 CSS 单选框切换，只写了 0～2 三个；用户不要它紧跟首屏）→ 隐私 → 准备工作 → 五步安装 → 常见问题 → 收尾下载 → 其他插件。文案在 `PLUGINS[...]["page"]`，示意图名字对应 `figma_page.HEROES` / `VISUALS` / `LOOKS` / `CANVAS`，便当格每行栏宽加起来要正好 12。
    - 主视觉各页不同：图层搬家是拆开的四层（没有透视的等轴测，第 k 层正好升高 k × 层距 × 0.848，引线和标签靠这个算位置），妙笔排图是居中的 1.5 玻璃界面、两边各一组商品卡，表格转稿是一条线把乱表划成 Figma 表格，切图命名是挂着图层名的页面模块。动效只播一次或轻微循环，「减少动态效果」时全部停在完成状态。
    - **四页都走 `st.html`，里面不能放 SVG**（会被整段删掉，不报错），所以商品插图写在 `modules/figma_art.py`，以 CSS 背景图（`.fg-art-1`～`.fg-art-10`）发出去；图底淡色是 `figma.css` 的 `--fg-t1`～`--fg-t10`。
    - **妙笔排图 v1.5.0 换成液态玻璃界面，宣传页随之重做**（用户要求，2026-12-24）：首屏徽标由 `page["badge"]` 指定，图文行后面多一段界面介绍（`page["look"]`：一张通栏放大图 + 正好三张小卡，目前只有妙笔排图写了）。
      - 示意界面是 `figma_page._plug()`，照插件 ui.html 的结构和尺寸画，单位都是 em，改字号就整块缩放；`fg-plug-l` / `fg-plug-d` 固定浅色 / 深色，不写就跟随网站。插件界面再改版时要同步改它、改顶栏里的版本号、重拍截图。里面的文字照插件原文（开关打开后价格前加的是半角 `¥`）。
      - 玻璃栏是 `.fg-gl`，折射由 `glass.js` 的 `plug`、`macro` 两种材质算。`macro` 的 `fit` 不能去掉：同一材质用在手机的矮栏上，位移会超出元素，边上露出黄、红细线。
      - 放大图和「就不透明」那条用滚动时间线跟着页面滚（`view-timeline`），所以它们的祖先不能加 `overflow: hidden / auto`；不支持的浏览器退回慢速循环动画。
      - 截图窗口高 640（要拍到吸底的底栏），截图脚本里只能给 `html` 隐藏滚动条，给 `body` 加 `overflow: hidden` 底栏就不吸底了。
    - 重置样式放在 `:where()` 里，否则会压掉各处的内边距。标题、导语用 `word-break: keep-all`，只在标点处断行。
  - 不放用户评价（没有真实评价，不编）；「数字」只写插件本身的事实（倍率、列数等），不写效率提升之类没有出处的数据。
  - 插件界面截图在 `assets/figma/*.webp`，由 `tools/figma_plugin_shots.py` 用无头 Chromium 打开插件自己的 ui.html、喂虚构示例数据、按 Figma 深色主题拍下（服务器上没有 Chromium，在本机拍好再传）；插件界面改版后重拍。截图以 data URI 写进一段样式，同一张图页面里用多次只传一份。图层搬家、妙笔排图、表格转稿、切图命名都注入了虚构的登录状态（`LOGIN`），否则拍到的是登录页；「选择画板」画布里的四个画板（`_canvas_artboards`）要和截图示例数据一致。示意图（PS 图层面板、表格、商品卡等）是 HTML/CSS 画的。**PS 图层面板按 Photoshop 真实界面画（用户要求，2026-12-03）**：`figma_page._ps_layers()`，页签「PS 里的效果」和「图层结构，原样保留」大卡共用；有图层 / 通道 / 路径页签、类型筛选、混合模式与不透明度、锁定与填充、眼睛列、组的展开三角和文件夹、文字图层 T 缩略图、像素图层缩略图、底部按钮栏，配色是 PS 深灰主题（`--fg-ps-*`，不随网站深浅变化）。对比图里的面板是紧凑版，窄屏两块上下排列。
  - 本页专用颜色在 `figma.css` 顶部浅色 / 深色两段变量里，规则里不写死颜色（`test_figma` 会查）；图标用 Streamlit 自带的 Material Symbols Rounded 字体（`fg-ms`，写图标名）。
  - 测试：`test_figma`（离线；`SyncTests` 用内存里伪造的仓库包跑同步脚本，覆盖清空界面、`app.js` 核对和密钥拒绝）。
  - **`/figma-table` 浣客·表格转稿**（2026-12-07 用户要求：把 `/excel` 表格转化做成通用、可自定义规则的 Figma 插件），GitHub **公开**仓库 `tlhweb02-byte/TableToFigma`（Release 里也有压缩包），`PLUGINS["table-to-figma"]`。v1.0.0 不需要登录、没有热更新；**v1.1.0 起（2026-12-08 用户要求）界面与另外两款统一，照搬妙笔排图的 rako.im 账号登录和热更新**：`login` 用 `mod_figma.LOGIN`，常见问题前两条 `_login_faq("v1.1.0", …)`，`update_files` 是 `("app.js", "dist/app.js")`，`test_figma` 核对。
    - 截图脚本给表格转稿注入了虚构的登录状态（先让 `fetch` 失败，插件按离线处理、用本机记住的登录），并关掉过渡动画（无头 Chromium 下页签下划线会停在半路）。
    - 插件仓库用 `npm run build`（esbuild）构建，`dist/` 随源码提交，网站照常 `tools/sync_figma_plugins.py table-to-figma` 同步（公开仓库不用令牌）。版本号在插件仓库 `package.json` 和 `src/core.js` 的 `VERSION`，构建时核对并写进 `dist/ui.html`。界面内联了 SheetJS（读写 Excel），所以 `ui.html` 约 540KB，且代码里有 `</body>` 字样：`figma_plugin_shots.py` 已改成在**最后一个** `</body>` 前注入脚本，别改回 `replace(..., 1)`。
    - 内置预设「运营线框提取（同 rako.im 表格转化）」是 `mod_07_excel.py` 的 `process_excel` / `simplify_title` / `get_component_example` 的 JS 移植（插件仓库 `src/rako.js`），插件仓库 `test/fixtures/` 是用网站原版函数生成的对照样例，`npm test` 逐格核对。**改 `/excel` 的规则时要同步改插件**（重新生成样例、发新版本）；唯一有意的差别：插件默认跳过整行为空的行。
    - `/excel` 页顶部第二行说明链接到 `/figma-table`（`test_excel_titles` 要求第一行 caption 只有版本号）。
  - **`/figma-slice` 浣客·切图命名**（2026-12-17 用户要求发布到本站）：选中 Figma 页面模块，按切图教学手册整理成 base_ / cut_ / hotspot_ / tab_ / LongSlider_ 结构并命名、做规范检查，导出给 utools plus ai 解析后用于天猫装修。GitHub **私有**仓库 `tlhweb02-byte/FigmaSliceNaming`（页面上不放源码链接），`PLUGINS["slice-naming"]`，导航图标 `label`。
    - v1.1.0 起照搬妙笔排图的 rako.im 账号登录和热更新（见「Figma 插件账号接口」），插件仓库同样 `npm run build`（esbuild），`dist/` 随源码提交，版本号只在插件仓库 `package.json`；插件仓库 `npm test` 用假 figma 对象跑 `dist/code.js` 核对启动器、账号、热更新消息。
    - 同步要临时给只读令牌（私有仓库）：`read -rs T; sudo -u tlhweb env GITHUB_TOKEN="$T" .venv/bin/python tools/sync_figma_plugins.py slice-naming`。
    - v1.2.0（2026-12-17 用户要求，按用户调整稿和手动命名稿学习）：TAB 面板全部横向展开、外层不裁剪，已画好的面板（含隐藏的）直接用；TAB 文字是占位字或重复时用序号（`cut_tab1选中` / `panel_1`）。识别规则写在插件仓库 README。
    - v1.3.0（2026-12-21 用户要求，按「天猫 NAV」分区的稿子：每个画板画一个 TAB 的状态）：选中分区（Section）或多个画板批量预览、批量应用；默认**不展开 TAB**（不复制面板、active_ 与 inactive_ 重叠放原位、不改裁剪），面板按当前选中的 TAB 命名；「展开 TAB」选项（默认关）勾上才是 v1.2.0 的横向展开。介绍页文案和三张截图已同步改。截图是在 Windows 本机用 Chrome 拍的：Windows 上无头 Chrome 窗口最窄约 500px，要把页面固定 420px 宽、开宽窗口再裁回 840 像素，否则右边被裁掉。
    - 切图规范来自用户的《教学手册》（插件仓库里 `.gitignore` 排除，不要放进任何仓库）；介绍页只写通用规则，不抄手册原文。
    - v1.4～v1.6：TAB 面板总是横向排开，「展开 TAB」选项已去掉；头图、标题、装饰合成一张 `cut_bg`；新增「转画板」。介绍页文案和三张截图 2026-12-23 按 v1.6.0 更新。
    - 截图脚本注入虚构的登录状态、命名预览和检查结果（`SLICE_*`），图层名都是虚构的。
    - 首页那一屏 2026-12-24 起随导航改名「浣客软件库」，说明写三类各有什么（原来写四款 Figma 插件的名字）；增减插件时同步改 `mod_home.SECTIONS`。
- **快下图**（`/kuaixiatu`，2026-12-24 用户要求，`modules/mod_kuaixiatu.py` + `assets/kuaixiatu.css`）：用户自己做的安踏网盘图片下载软件（Windows / Mac 桌面软件）的宣传页，不需要登录。它不是 Figma 插件，入口在「浣客软件库」菜单的「独立软件」一组（页脚也在那一栏）；**不要加进 `mod_figma.PLUGINS`**。改网址要同步 `nav.js` 的 `data-figma`、`seo/sitemap.xml`。
  - **不放安装包和源码链接**：源码仓库是私有的，安装包按用户自己的团队配置，还没有给外人用的版本；主按钮是「联系获取」。要放下载，先在软件仓库里做出通用版。
  - `assets/kuaixiatu/` 里的录屏、截图、商品图都是软件的真实界面加虚构数据（商品图是代码画的），由软件仓库 `promo/` 里的脚本在用户的 Windows 电脑上生成，步骤见那里的 README，不要手改。软件界面改了要重拍，同时改 `VERSION`、`DATE`。页面里不要出现真实的商品、货号、分享链接。
  - 素材走 Streamlit 的媒体服务（`_media`）：视频要能按段读取，iPhone 才肯播；网址按文件内容生成，换了文件不会读到旧的。视频标签是自己写的，`st.video` 没有 `playsinline`；播放由页面里的脚本触发（`PLAY`），**不要改回只靠 `autoplay`**：网慢时会一直停在第一帧，本机预览看不出来（2026-12-24 上线时发现）。
  - 三个功能的切换是纯 CSS 单选框，截图左上角的切换按钮上也盖了能点的区域；重拍后窗口大小变了，要重新量 `.kx-spot` 的位置。
  - 系统开了「减少动态效果」时不加载视频，动画全停，各处停在看得懂的画面。
  - 测试：`test_kuaixiatu`（离线）。
- **Claude 账号总览**（`/claude-accounts`，2026-12-23 用户要求，`modules/mod_claude_accounts.py` + `assets/claude_accounts.css`）：用户自己做的 Orca 插件的宣传页和下载，不需要登录。它不是 Figma 插件，入口在「浣客软件库」菜单的「Orca 插件」一组（页脚也在那一栏）；**不要加进 `mod_figma.PLUGINS`**（那套带 Figma 登录和热更新）。改网址要同步 `nav.js` 的 `data-figma`、`seo/sitemap.xml`。
  - 下载包只有「插件 + 切换程序」（用户决定）：`orca_plugins/claude-accounts/` 里的 `plugin/`、`switcher/`，下载时在内存里打成 ZIP，附安装说明（与页面共用 `STEPS`、`NEEDS`、`MISSING`）。源码仓库是私有的，**隧道、修复脚本、服务器和代理相关的内容一律不放进来**，页面也不放源码链接；`test_claude_accounts` 会查密钥、邮箱、IP、本机路径。
  - **安装默认交给 AI**（2026-12-24 用户要求，原来的 6 个手动步骤太麻烦）：页面一键复制 `PROMPT`，AI 下载 `install.md` 照着做，由 `setup.mjs`（`prepare` / `apply` / `undo`）下载文件、写配置、启动切换程序并设为开机启动。两个文件在 `orca_plugins/claude-accounts-setup/`（手写的，`build.mjs` 不会动它），和插件文件一起由 nginx 直接提供：`/claude-accounts/install.md`、`/setup.mjs`、`/files/`（`deploy/nginx-pim-web.conf`），改了即时生效、不用重启。手动步骤收在「不用 AI，自己动手装」折叠框里。
    - 不能破的规矩：密钥只由用户填进记事本，不进对话、不打印；插件权限要用户点头，不能让 AI 自动带 `--approve`；默认的 Claude（`.claude/settings.json`）最后才改，而且先确认切换程序能转发，否则正在帮忙安装的 Claude 会断线；被拒绝的管理密钥立刻从记事本里清掉（连续错 5 次网关会封约 30 分钟）。
    - 插件增减文件时要同步 `setup.mjs` 的 `FILES`（`test_claude_accounts` 会查）。改了 `setup.mjs` 在 Windows 电脑上跑 `node --test tools/claude_accounts/setup.test.mjs`：全在临时文件夹和另一组端口里，不碰真实配置。
  - 插件界面改编自 GPTSWAG 的 cloud-cat-quota（MIT），压缩包里的 LICENSE 和页尾出处要保留。
  - 插件更新后在本机重新生成（服务器上没有源码和 Chrome）：`node tools/claude_accounts/build.mjs --src <claude-vps 目录> --modules <装了 esbuild、playwright-core 的目录>`。它按白名单复制文件、扫描敏感信息、写 `SOURCE.json`、打包演示、拍截图。不要手改 `orca_plugins/` 和 `assets/claude_accounts/`。
  - 「别光看图，直接点」里是插件的真实界面加虚构数据（`tools/claude_accounts/demo.ts`），不连网；截图也是用它拍的。页面里的账号和数字都是示例，不要放真实用量。
  - 主视觉是插件里的「7 格圆环」放大成的拱形仪表。绿、橙、红只表示状态，蓝色只表示能点。**带 SVG 的几段必须用 `st.markdown(unsafe_allow_html=True)`**：`st.html` 会把 SVG 整段删掉，不报错。
  - 测试：`test_claude_accounts`（离线）。
- **`/excel` 表格转化有两个入口**（2026-12-15 用户要求）：标题下方两个带 logo 的按钮「Nike 奥莱」「Nike Jordan」（2026-12-16 用户要求乔丹按钮显示英文 Jordan），默认奥莱，选中项写进网址 `?brand=outlet|jordan`（`mod_07_excel.BRANDS`）。
  - 奥莱就是原来那一套规则（`mod_07_excel.py`）；乔丹是独立规则 `modules/mod_07_excel_jordan.py`（2026-12-15 从奥莱复制，**2026-12-16 用户要求按乔丹店运营表改写**，v261216.1），改乔丹不影响奥莱。下载文件名「M月D日乔丹线框提取.xlsx」。版本号那行显示所选入口的版本。
  - **乔丹店运营表**与奥莱完全不同：没有「模块」列，按表头行（同一行有 `SKU` 和 `CN`）认列：二级 / 三级分组、local、序号、SKU、产品图link、CN、CN Reason-To-Buy、科技卖点标签、到手价。只读第一个工作表（男子页，用户要求只做这页），二级分组换成别的（女子/儿童）就停；三级分组是合并单元格，往下沿用。没有 SKU 的行跳过；`#N/A` 等公式错误当空。传奥莱的表会提示切换入口。
  - 输出列名**与 Figma 跑图模板的图层名一致**（文件 `0MsnBYU7RU2gBuXeiIDjdv`，node `20:2057`：每组「商品卡_大」1 张 + 「商品卡_服饰」5 张，图层 `#产品图link` `#CN` `#到手价` `#科技卖点标签`），表格转稿插件按列名直接填：分组、序号、卡片（local 列打 ✅ 的是 `商品卡_大`，其余 `商品卡_服饰`）、SKU、产品图link、CN、原中文名、到手价、科技卖点标签、组件示例、卖点原文。
  - **大卡用 Z 列场景图、按设计稿位置排序**（2026-12-16 用户要求，v261216.2）：local 打 ✅ 的大卡，`产品图link` 填 Z 列「link」（场景图），没填时退回产品图、`图片来源` 写「产品图（缺场景图）」并标红；其余卡用产品图link。每组按设计稿位置编 1～6：左列上下是 1、2，大卡固定第 3，底下一排 4、5、6，其余按表格原序号依次填（`_order_group`）。
  - 用户的乔丹运营表常有 60MB（WPS 单元格图片 + 外部链接），超过网站上传上限 10MB：只留男子页、去掉外部链接、图片转 JPEG 后约 1.2MB（2026-12-16 在用户电脑上另存为 `1-男子.xlsx`，原文件没动）。不要为此调大 `maxUploadSize`（服务器内存小）。
  - CN：沿用奥莱的简化规则，乔丹改了几处：识别「冲锋衣」（先于夹克）、修饰词最优先「三合一 / 两件套 / 足球 / 篮球 / 高尔夫 / 网球 / 训练」、OVERSIZE 风算「宽松」、上限 8 个字（「男子三合一冲锋衣」）；修饰词照旧避开卖点（用科技卖点标签原文）。设计稿上的四个名字（男子三合一冲锋衣、男子羽绒夹克、男子拒水马甲、男子足球夹克）是对照样例。
  - 科技卖点标签：归到 Figma 组件集「科技卖点标签」（属性 `Property 1`）的 11 个变体（`TECH_TAGS`，先看表格的科技卖点标签原文，认不出再看商品名里的 THERMA-FIT / DRI-FIT 等）；组件示例写「Property 1=变体」。设计师在 Figma 里加了新变体，要同步加进 `TECH_TAGS`。CN、科技卖点标签为空的格子标浅红。
  - **素材图**（2026-12-16 用户要求，v261216.3）：卡片里嵌的「素材图」组件集（node `20:2411`，属性 `商品类型`，12 个变体）按商品名称自动对应（`get_material_type`）：大卡有 Z 列场景图 → `场景图`；否则依次看 鞋/靴 → `静物_<男/女/大童/幼童/婴童>鞋_A图`（人群取简化后 CN 的前缀，认不出按男子）→ 套装/连体/连衣裙 → `模特_全身图` → 裤/裙 → `模特_下装图` → 衣/衫/夹克/马甲/服等 → `模特_上装图` → 帽/包/袜等 → `静物_配件`，都不像按上装。**先认衣服再认配件**（「连帽衫」有帽字、「面包服」有包字）。`细节图`、`静物_鞋类_E图` 从名称判断不出来，留给人工。
  - 组件示例改为卡片里要切的变体：`商品类型=模特_上装图`，大卡再加 `, Property 1=全长拉链`（小卡没有科技卖点标签）。素材图为空的格子同样标红。
  - **共享盘场景图补传**（2026-12-16 用户要求，v261216.4）：Z 列常是公司共享盘路径（`\\\\docs\\...\\IM9162-010_LSC_1440x1920.jpg`，「复制文件地址」带的引号会去掉）。服务器在香港进不了公司内网，浏览器也不能凭路径读本机文件，所以**做不到全自动**：转换后页面列出这几张图的文件名和所在文件夹（可粘贴到选择文件窗口地址栏），用户选中上传，按文件名（不分大小写）对上，`产品图link` 换成 rako.im 网址、`图片来源` 写「Z列场景图（rako.im 暂存 7 天）」，下载的表格重新生成（`render_scene_upload`，`mod_07_excel.render_ui` 在下载按钮前调用）。没传完的行仍是共享盘路径、标红。**只给登录用户**上传（访客只提示登录），不占访客体验次数。
  - 暂存在 `modules/scene_store.py`：`data/scene/`（不入库），文件名是内容 SHA-256 前 32 位，同一张图重复上传不多存、重新计 7 天；只收 JPG / PNG / WebP，单张 15MB（网站上传框另有 10MB 上限）。对外地址 `https://rako.im/api/plugin/scene/<文件名>` 由 pim-api 提供（沿用 /api/plugin/ 的 nginx 反代和 CORS *，不用改 nginx），过期的读到时删、pim-api 每小时兜底清理一次，网站存新图时也顺手清。改 `scene_store.py` 后 pim 和 pim-api 都要重启。网址不可猜但拿到就能看，不要用来放敏感图片。测试：`test_scene_store`、`test_plugin_api.SceneTests`、`test_excel_titles`。
  - **本机小工具全自动上传**（2026-12-16 用户要求，v261216.5）：`tools/scene_uploader.py`（只用 Python 标准库，装了 Pillow 才压图）+ `tools/scene_uploader_win/上传乔丹场景图.bat`（CRLF，`py -3` 找不到再用 `python`）+ `说明.txt`；乔丹入口有折叠框「用小工具全自动上传」，下载的压缩包由 `mod_07_excel_jordan.tool_zip()` 现打（改这三个文件就等于发布新版，不用重启）。用户电脑上装在 `Desktop\\Nike近期文件\\跑图测试\\乔丹场景图上传工具\\`。
    - 流程：第一次输入 rako.im 账号密码 → `POST /api/plugin/login` 拿令牌存 `%APPDATA%\\rako\\scene_uploader.json`（不存密码，30 天）→ 读第一个工作表的表头（同名列取第一列，和网站一致）和 `link` 列 → 共享盘 / 本机路径的图逐张 `POST /api/plugin/scene`（请求体是图片本身，要 Bearer 令牌，每账号 24 小时最多 300 张）→ 另存「原名-场景图已上传.xlsx」→ 打开乔丹转换页。断网、没登录、超额时后面的不再试；失败的行保留原路径，网站上可以再手动补传。
    - 另存的表格按**关系图从根出发只带用得到的部件**：只留第一个工作表，去掉外部链接、计算链、数据透视缓存、`docProps/app.xml`、指向别的工作表的定义名称，公式换成当前值（WPS 的 DISPIMG 单元格图片公式保留），WPS 单元格图片只留这一页用到的，大于 200KB 的图转 JPEG（最长边 1200，变大就不转）。用户 55.7MB 的原表 → 1.06MB。
    - **一键安装运行环境**（2026-12-16 用户要求，走国内镜像）：`tools/scene_uploader_win/install_env.ps1`（**UTF-8 带 BOM**，Windows 自带的 PowerShell 5.1 不带 BOM 会读乱中文）+ `安装运行环境.bat`；`上传乔丹场景图.bat` 找不到能运行的 Python 3、或 `import PIL` 失败时自动调用它。没有 Python 时从 npmmirror 下载官方安装包（失败再用 python.org），**核对写死的 SHA-256 和 Authenticode 签名（Python Software Foundation）**后 `/quiet InstallAllUsers=0 PrependPath=1` 只装给当前用户、不要管理员；装前要用户输入 Y（`-Yes` 跳过，`-DownloadOnly` 只下载校验）。pip 写进用户配置 `global.index-url` 清华镜像（阿里云备用）再装 Pillow。脚本用 `$ErrorActionPreference = "Continue"` 靠退出码判断（Stop 会把 pip 写到 stderr 的提示当错误中断）。
      - 华为云镜像的 3.13.17 安装包和官方不一致（2026-12-16 实测大小、哈希都不同），所以没用；**升级 Python 版本时要同时改 `$PyVersion` 和 `$PySha256`**（从 python.org 官方文件算，再核对 npmmirror 的一致）。
      - 用户电脑上实测：镜像下载 + 校验通过、已有环境时只设 pip 镜像（原来没有镜像设置）、启动器能找到 Python。全新电脑（没有 Python）的安装还没实测过。
    - **中文路径和网址**（2026-12-18 用户要求，工具 v1.1.0）：共享盘 / 本机路径带中文直接读，`file:///…%E7…` 先还原再读；`link`、`产品图link`、`图片url` 列里带中文或空格的**网址只编码**（`encode_url`，同浏览器 `new URL().href`，已编码的不重复编），不上传到 rako.im（原图已在线上，传了反而 7 天后失效）。**网站的乔丹转换同样处理**（2026-12-18，v261218.1，`mod_07_excel_jordan._link`），两处规则要一致，测试会核对。
    - nginx：`location = /api/plugin/scene` 单独放宽到 `client_max_body_size 16m`（模板 `deploy/nginx-pim-api.conf`，线上 `/etc/nginx/snippets/pim-api.conf`，备份 `.bak-scenetool`），其余 /api/plugin/ 接口仍是 16k、pim-api 的 JSON 请求体仍是 4KB。
  - 注意：表格转稿插件目前只会切换**模板本身**的变体（「变体列」），不会切换卡片里嵌套的 `#科技卖点标签` 实例，这一项暂时要在 Figma 里手动换或改插件。
  - 页面、上传、访客体验（两个入口共用 1 次）、统计（都记「转化表格」）都在 `mod_07_excel.render_ui` 共用；两个入口各用一个上传框（`excel-upload-<入口>`），切换时不会拿旧文件按另一套规则转。
  - logo 来自用户 Figma 品牌 LOGO 组件（NIKE 黑、JORDAN 黑），存在 `assets/brands/*.svg`，由 `_brand_css()` 转成 data URI 做按钮的 CSS 遮罩，颜色跟随按钮文字（深浅主题、选中都自动变），样式在 `assets/excel.css`，只用 motion.css 变量。
  - Figma 插件「浣客·表格转稿」的预设只对应奥莱规则；改乔丹规则不用同步插件预设。测试：`test_excel_titles`（含入口切换、乔丹规则用虚构 SKU 的合成表格，不要把用户的真实运营表放进公开仓库）。
- **`/cv` 的内容 2026-12-31 换成了 `/cv3`（用户要求）**：`cv/` 由 `python -X utf8 tools/cv3_build/to_cv.py cv3 <新目录>` 从 `/cv3` 的成品生成，只换路径和 `?v=`，不要直接改；两份各自独立，`/cv3` 以后改了，`/cv` 要重新生成才会跟着变。`/cv` 仍要口令。`cv/` 和 `cv3/` 一样不入库（`.gitignore`）。
  - 原来的第一版在 `cv_20261204/`（按最后修改时间 2026-12-04 命名，用户要求备份），已入库，网上打不开。要退回：把 `cv/` 移走，`cp -a cv_20261204 cv`。`/cv2` 也从它生成。
  - 下面这一条里写到的 `cv/` 文件和版块细节，说的是第一版；设计和动效规矩 `/cv3` 沿用，不同的地方见 `/cv3` 那一条。
- `/cv`（个人简历和作品集，用户要求）：独立的静态网页，**由 nginx 直接提供，不经过 Streamlit**，有自己的深浅切换（见下）。导航里的「作品集」入口所有人可见（用户要求，访客不登录也能看到），新标签页打开。文件在 `cv/`（`index.html`、`cv.css`、`late.css`、`cv.js`、`ugg3d.js`、`img/`、`svg/`），`/cv/` 下的文件**公开访问，不要放别的文件**。nginx 配置在 `/etc/nginx/snippets/pim-cv.conf`，由 `sites-available/pim` 的 443 块 include（模板在 `deploy/nginx-pim-cv.conf`，改模板后要拷过去再 `nginx -t` + reload）。
  - **访问口令**（2026-12-07 用户要求，做法借鉴 `/vpn`，`modules/cv_gate.py`）：口令在 `secrets.toml` 的 `[cv] password`（现为用户定的 666666），改了即时生效、不用重启；清空则对所有人公开（加口令前的状态）。**只有 `longhui` 账号登录后免口令**（用户选的，其他注册用户也要输；`cv_gate.OWNER` 与 `mod_pc.OWNER` 相同，测试会核对）。
    - 因为 `/cv` 不经过 Streamlit，口令门在 nginx：`/cv` 和 `/cv/` 下**每个文件**都先 `auth_request` 内部子请求 `/_cv/check` → pim-api（`plugin_api.py`）204 放行 / 401 转口令页（named location `@cv_gate`，同样由 pim-api 返回 HTML）；表单 `POST /cv/unlock` 输对后 303 跳回原网址（只允许 `/cv` 下的路径）。pim-api 停了时 auth_request 返回 500，不会放行。改 `cv_gate.py` / `plugin_api.py` 后 `systemctl restart pim-api`，不用重启 pim。
    - 输对后 30 天免重输：Cookie `pim_cv`（`/cv`、`/cv2`、`/cv3` 按路径各写一份，见 `cv_gate.PATHS`，不要改成 `Path=/`，免得发给主站；HttpOnly）存“到期时间 + HMAC 签名”，密钥 `data/cv_cookie.key`（不入库，600），口令参与签名，改口令所有人重输。同一 IP 连续输错 5 次锁 10 分钟（只存内存），不要去掉。
    - 静态文件的缓存从 `public` 改成 `private`，只让访客自己的浏览器缓存。链接分享（微信等）的预览图拿不到 `og.jpg`，只显示口令页标题。
    - pim-api 不导入 `mod_pc`（会带上 paramiko，pim-api 限 200M 内存）。测试：`test_cv_gate`（离线，本机随机端口起真实服务）。
  - 内容来自 Figma「2026年度作品集」，文案逐字照搬。标题和手写签名是从 Figma 导出的 SVG 轮廓（原字体没有网页授权，不要换成字体文件），图片按图层导出成 WebP；只取画板里看得见的部分（图层里有超出画板的旧内容）。
  - 尺寸按 1920 画板等比缩放：CSS 变量 `--u` 等于画板上的 1px。桌面**同时看窗口宽度和高度**，让一屏画板（1920×1200）正好放进窗口（用户嫌只按宽度铺满时画面太大），背景铺满、内容居中，`--side` 是两侧留白；品牌主图用两侧加宽的 `wide_*.webp`。820px 以下是手机布局。没有第三方脚本。
  - 导航跳转不要用浏览器自带的 smooth 滚动（跨章节几万像素一闪而过，用户看着不舒服）：近处平缓滚动，远处用 `#veil` 盖上章节名淡入淡出（时长按「界面连续性动画改造规范」：近处桌面约 0.4～0.5 秒、手机约 0.6～0.8 秒；遮罩淡入淡出桌面 220ms、手机 300ms；遮罩期间滚轮、触摸、点遮罩、Esc 都能取消，不要再锁住输入）；系统开了「减少动态效果」时也走淡入淡出（遮罩和看大图都是 150ms），不瞬间跳；其余动效在该模式下只切换状态。
  - 字号只用 `cv.css` 里的 8 级变量 `--fs-*`，不要再写零散字号；正文上限 22px，手机最小 12px、点击区至少 44px。对比度：正文 ≥ 4.5:1、大字 ≥ 3:1，浅底上的黄、绿字用加深色（用户要求）。
  - 字体按 Figma 设计稿逐段对应（用户要求），规则集中在 `cv.css` 的「字体：逐段对应设计稿」。未来荧黑（Extended/Wide）、Oswald、Fira Code 是设计稿原字体；苹方、SF Pro 是苹果专有，**不能上传**，苹果设备用本机的，其他设备用思源黑体、Inter、Mona Sans 代替。`cv/font/` 全是开源字体的子集（授权见 `OFL.txt`，共约 300KB），只含页面用字，改文案后要重新取子集。
  - 桌面导航下滑收起、上滑或鼠标移到窗口底部时出现；手机长图、多列页面、旧版页面、组件步骤都是横滑加页码点。业绩数字、履历不要自行改动。
  - 版块衔接（用户嫌接缝割裂）：浅色版块的背景首尾都要落在 `--bg`，深色版块首尾接上相邻版块的颜色；深浅切换用圆角 `--r` 叠层，规则集中在 `cv.css` 的「版块衔接」一段。
  - 字重按设计稿**渲染效果**取，不按 Figma 里的名字：苹方写着 Heavy / Bold 的实际只有 500，Medium 是 400（用户嫌按名字做太粗）。中文和数字同用苹方，不要把某几段单独换成思源黑体；非苹果设备数字字母用 Inter（`lat.woff2`）。
  - 圆角用苹果式连续圆角（用户要求）：半径乘 `--sm`，配 `corner-shape:superellipse(1.7)`；Safari 的版块大圆角用 `clip-path:shape()`。新增卡片时半径写 `calc(N*var(--u)*var(--sm))` 并加进「苹果式连续圆角」的选择器。
  - 首屏只加载必要的文件（国内线路慢，用户要求，约 143KB）：首屏之外的字体和深色底图放 `late.css`，索引版块三张图用 `data-src`，都由 `cv.js` 的 `late()` 在首屏加载完、或开始滚动 / 点击时才加载。首屏和底部导航的中文用小子集 `han-cover.woff2`（从 `han-400.woff2` 取，`LH Cover`），改这两处文案要重新取子集。不要把这些挪回 `cv.css`；新增字体也写进 `late.css`。
  - 改 `cv.css` / `late.css`（版本号在 `cv.js` 和 `index.html` 的 noscript 里）/ `cv.js` / 图片 / 字体后要改引用处的 `?v=`（浏览器缓存 7 天，图片和字体的 `?v=` 是文件内容哈希）。只改这里的文件不需要重启 pim。
  - UGG 太阳花、Arena 圆盘两个章节徽标是真 3D（`ugg3d.js`，用户要求可交互、不糊）：原生 WebGL2，快滚到时由 `cv.js` 动态加载，不支持时显示原图 `ugg_3d.webp` / `arena_3d.webp`（不要删）；改了要同步 `cv.js` 里的 `?v=`。
  - 「重绘 50+ icon」图标墙（`svg/ico_*.svg`）本来就是矢量。手机 / 触屏上不要给 `.ico` 加缩放动画或点按放大：iPhone 会把缩放图层里的 SVG 图片按缩小时的分辨率栅格化，停下后仍发糊（用户反馈）；规则在 `cv.css` 图标墙那段的 `(hover:none),(max-width:820px)`，图标取整像素、放大到格子的 62%。
  - 用户定的细节：头像后面不加投影和悬停描边；「用户思维」标签是 #FEA519 底白字（对比度低于规则，用户指定）；表格图 `tb*.webp` 不加投影蒙层；手机端组件步骤自动滚动、雷朋 618 小字居左、UGG 样机整组居中；手机端 UGG 三台（`.wall`）照桌面从底边裁半，Oakley 三台（`.trio`）完整露出，数据都在样机上方；手机长图卡片自动往下滚、到底切下一张（桌面不动）；结尾讲师手机端有展台背景 `.end-bg`。
  - 索引版块（用户要求不要挤成一团）：电脑端标题左、人物右，五张卡片在下方通栏，人物脚尖搭在卡片上沿；手机端顺序为标题、人物、卡片（`.index-l` 用 `display:contents` 排序），标题不要贴顶，卡片要留在底部导航上方。
  - 3D 徽标抗锯齿（用户要求）：两遍渲染，第二遍只给边缘像素补采样（1 倍屏 8 次、2 倍屏 4 次、3 倍屏 2 次），低于 25 帧先减采样再降分辨率。大小用户要求调小：电脑 `450*--u`，手机 `min(38vw,180px)`。
  - 页面上有电话、微信、邮箱和「在职 - 寻找机会」，所以设了 `noindex`（不让搜索引擎收录）。Figma 令牌不入库。
  - 深浅切换（用户要求）：默认浅色（设计稿原貌），点过按钮才记住，与主站共用 `rako_theme`（主站里选过的也生效，反之亦然），不跟随系统；打印一律浅色。浅色的颜色写在各处 `var(--x,浅色值)`，深色值集中在 `cv.css` 的「深色模式」一段，**新加样式不要写死浅色**；深色墨的标题 SVG 用反色滤镜，品牌主图、样机舞台、Arena 调研等本来就深的版块两种模式一样。首屏 `<head>` 里的内联脚本先设 `data-theme`，避免闪色。
  - 底部一排是「主站」按钮、章节导航、深浅按钮（`.dockbar`），一起收起和出现，不挡内容（用户要求不影响沉浸）。「主站」：鼠标移上去展开小面板（工具入口），点一下回主站；触屏第一下展开，面板里有返回链接。结尾「联系」前的 `#more` 列出主站工具（用户要求让人知道那些功能也是自己做的），不放 AI 服务、VPN、电脑开关。
  - 封面卡通头像 `memoji.webp` 是透明底 840×840（用户要求去掉白圆底、提高清晰度）：由原来 420 的图按色块重描边缘、五官重画得到，相貌不变，不要换回带白底的旧图。
  - 底栏比封面页脚左右文字之间的空隙宽时，`cv.js` 的 `fit()` 逐级收紧（`data-fit=f1…f3`）并在空隙里居中，免得压住文字。
  - 简历照片 `face.webp` + `avatar.webp`、索引人物 `index_man.webp` 都是透明底（用户嫌暗色下太亮、有光晕）：照片的圆底色由样式 `--face` 给（浅色白、深色藏蓝），深色下再压暗；人物的蓝灰投影单独放 `index_shadow.webp`，只在浅色显示。不要把白底或投影烤回图里。
  - 英文宽体（`LH Exp`，Part 01、TARGET 等）用三个固定字重文件 `exp-400/650/900.woff2`，不用可变字体：iPhone 上可变字体的粗细不生效，Part 01 会变细（用户反馈）。400 在首屏，另两个在 `late.css`。手机端 3D 徽标用户嫌大，为 `min(38vw,180px)`。
  - 「滚到才出现」的元素不能只靠 IntersectionObserver：快速滑动、跳转时会漏，内容一直透明（iPhone 实测教程轮播整块不见）。`cv.js` 的 `sweep()` 在滚动中和停下后兜底，不要删；手机端结尾的轮播、培训照片、幻灯片不做淡入。
  - 面板和 `#more` 的中文用小子集 `han-site.woff2`（思源黑体 400～600，`LH Site`，在 `late.css`），改这两处文案要重新取子集。
  - 底栏选中底色（`.pillbg`）按「界面连续性动画改造规范」做成共用胶囊（用户要求）：停住时就是原来那一整条；移动时由 `cv.js` 的 `pillTo()` 换成左端头、中段、右端头三块（`.pp`），只动 transform，前缘先到、后缘跟上，拉长时高度压扁最多 15%，桌面 300ms、手机 430ms，曲线 `cubic-bezier(.32,.72,0,1)`，中途换目标从当前位置接着走。不要给 `.pillbg` 加回 left / width 过渡。
  - 看大图（`#lb`）从缩略图展开、关闭时缩回当前这张的缩略图（FLIP，用户要求）：`cv.js` 的 `open()` / `shut()` 用 Web Animations 只动大图的 transform，背景只变颜色透明度和模糊；Esc 走 `cancel` 事件也有缩回动画；中途关闭从当前帧接着走。不要再给大图加 CSS 的 `zin` 入场动画。
  - 「主站」面板（`.hpop`）从左下角按钮处缩放展开（0.92→1，桌面 240ms、手机 360ms），链接用 `--d` 每项晚 25ms 依次淡入，收起按三分之二时长缩回；新增链接时补上对应的 `nth-child` 延时。
  - 手机横滑区的页码（`.swipe`）是一个共用胶囊 `em`，按卡片吸附位置换算成连续页数、跟手 1:1 移动（只动 transform），停下后归位到原规则的那一页；圆点间距写死 12px、胶囊 18px，改圆点尺寸要同步 `cv.js` 的 `STEP`。
  - UGG 主题标签和手风琴（`.tabs` / `.acc`）只在点击时切换（桌面原来是悬停即切换，按动效规范改为点击）：标签选中底色移动时是共用胶囊 `.tcap`，只在 `.tabs.moving` 期间给 `.tabs` 加层叠上下文、把按钮底色挪到 `::before`（静止时加了会让圆角抗锯齿变样）；手风琴用 FLIP（`cv.js` 的 `flipAcc()`），不要给 `.acc figure` 加回 flex 过渡。
  - 测试：`test_cv`（离线）。
- `/cv2`（作品集第二版，用户要求，2026-12-24：把加了 Nike 的新版 Figma 作品集做成动效网页，`/cv` 保持不动）：`/cv` 的成品加一个 Nike 章节（在 UGG 和 Arena 之间）和一个「AI 提效」章节（在 Oakley 之后，用户要求，2026-12-24），封面多一张 Nike 贴纸，索引 6 张卡加一条「07 AI 提效」入口，底栏多两项。`/cv` 的设计和动效规矩全部沿用，下面只写不同的地方。没有放进主站导航（用户没要求）。
  - **不要直接改 `cv2/`**：它由 `tools/cv2_build/build.py` 从 `cv_20261204/`（第一版的备份）+ `tools/cv2_build/src/` 生成（步骤见那里的 `README.md`），路径和 `?v=` 都是生成时写的。两个目录的文件互不引用。
  - 口令：和 `/cv` 同一个，口令页和检查接口共用（表单仍提交到 `/cv/unlock`），输一次两个网址都能看；`/cv2` 上线前解锁过 `/cv` 的浏览器，第一次打开 `/cv2` 要再输一次。nginx 配置 `/etc/nginx/snippets/pim-cv2.conf`（模板 `deploy/nginx-pim-cv2.conf`），依赖 `pim-cv.conf` 里的 `/_cv_auth` 和 `@cv_gate`，不能单独用。
  - Nike 章节的动效（`src/nike.js` 的 `acts`，按滚动位置算，只动 transform / opacity / clip-path）：左侧刻度尺和红色指针贯穿全章；阶段页钉住屏幕，三个阶段换底色和主图；活动节点的指针沿 10.7～10.29 走；四台手机依次升起、长图自动滚；楼层页钉住，左边列表、中间手机和红框、右边放大卡联动，点列表直接跳到该楼层。手机、打印、没有脚本时都是普通排版，钉住的规则一律带 `.js` 前缀。
  - AI 提效章节（`src/ai.html` / `ai.css` / `ai.js`，对应 Figma 第 48～56 页）：四款插件钉住切换（`data-scene="plug"`，标签可点，总览卡片直接跳到对应插件）、桌面工具、工作台六步钉住演示（`data-scene="flow"`，文字和蓝框位置在 `build.py` 的 `FLOW`）、返工前后拖动对比。链接指向钉住场景里的某一步时，落点由 `nike.js` 的 `stepTop()` 算。
  - 口径：「Rako 工作台」只指 work.rako.im 的派单系统；主站上的那组工具在 `/cv2` 里叫「网页工具」（`build.py` 替换，`/cv` 没动）。截图都是演示数据，页面上已注明；`Claude 账号总览` 要保留 cloud-cat-quota（MIT 许可）的出处。「3 小时到 5 分钟、正确率 100%」来自设计稿 UGG 部分的原话，不要另编提效数据。
  - 楼层红框的位置写在 `src/floors.json`（在 `nk_page1.webp` 里的 y 和高），换长图要一起改。
  - 内容照 Figma 第 18～22 页，**没有 Nike 的业绩数字，不要编**；商品价格 ¥686 是设计稿模板里的占位价。
  - 测试：`test_cv2`（离线）。
- `/cv3`（作品集第三版，用户要求，2026-12-24：嫌 `/cv2` 整体太长，单独复制一份缩短，`/cv2` 保持不动；网址用户没指定，按顺序取的）：`/cv2` 的成品重新排版，桌面约 57 屏、手机约 64 屏（`/cv2` 是 89 和 71）。没有放进主站导航（用户没要求）。`/cv`、`/cv2` 的设计和动效规矩全部沿用，下面只写不同的地方。
  - **顺序由用户定，和设计稿一致**：Nike → AI 提效 → UGG → 专业运动 → 高端配饰 → 网页工具 → 联系（AI 提效原来在 UGG 后面，2026-12-24 用户要求移到 Nike 后面）。索引五张卡（01～05）和底栏同一顺序。手机上 Nike 通栏、其余四张两两一排（用户嫌原来空两格不齐，2026-12-26），常见手机一屏放下、不被底部导航挡住；加减章节时要重新排满。
  - 篇幅按用户的意思分：**Nike 这样的大牌子要最多**，改版后仍要是最长的一章（`t_len.py` 可量）；TUMI、Ray-Ban、Oakley 合并成一章「高端配饰」（底栏叫「配饰」）；DESCENTE、Arena 合并成一章「专业运动」（底栏叫「运动」）；Arena 缩减，UGG 和 AI 提效也跟着收短。加长只用用户自己的设计稿，**不拿品牌素材照凑篇幅**：原来加过一屏鞋款平铺照（「四双黑鞋，一束侧光」），用户觉得莫名其妙，2026-12-24 已去掉。
  - **第 04 章「专业运动」= DESCENTE + Arena**（用户要求，2026-12-25，两个品牌同属 DESCENTE 集团）：DESCENTE 在前（`#sport`），Arena 是同一章里的第二个封面（`#arena`，旧链接仍可用），两者之间不加收尾，只做底色过渡。内容和作品集设计稿第 36～44 屏对应，改一边要改另一边：骨架 `src/dsc.html`，图注在 `build.py` 的 `DM`～`DD`、`DB`、`DG`、`DC`，图由 `dsc_imgs.py` 生成。**重点是讲用户自己的设计判断**（用户要求，2026-12-25）：先列五类页面各自要回答的问题，再逐段用「我的判断」说明取舍，配价格位置、滑雪路线、裁切参考线、版式骨架。里面的百分比和坐标都从设计稿量出，设计稿改了要重量；它们不是业绩数据，不要改写成大号数字的样式。判断的文字由助手根据画面代写，用户说不对就以用户的为准。没有拿到 DESCENTE 的业绩数据，页面上不写，也不要套用别的品牌的。个人简介同时写成「负责 UGG/迪桑特/Arena 品牌」，只改了 `/cv3` 和设计稿，`/cv`、`/cv2` 没动。
  - **NIKE UI Kit 四屏**（用户觉得「贯穿所有楼层的三件事」那一屏「有点简单」，要求把自己的 UI Kit 包装进来，2026-12-24）：开场的玻璃可以拖动，能切常规、清透、着色 → 13 档模块高度、渐进蒙层、玻璃分层 → 三个品牌的楼层 → 十条用法。数值和说明照设计稿里的规范原文（`build.py` 的 `KH`、`KDOC`、`KBR`），不要自己改；规范里 ACG 橙标注 #FF5000、色块却是 #FD7233，对不上，页面上没有写 ACG。UI Kit 里的内部分享会议程表没有放。交互在单独的 `kit.js`，快看到时才加载；玻璃用 WebGL2 画，不支持时退回普通磨砂。这是品牌的内部规范，而 `/cv3` 没有口令，用户要收起来时先看这四屏。
  - **封面贴纸由用户定**（2026-12-24）：Gemini 换成 Claude；去掉 Arena、C4D、Midjourney；Nike 不要底色，只留对勾（浅色主题黑、深色主题白）。现在是 UGG、Claude、Ray-Ban、TUMI、Figma、Nike、Oakley 七张 svg，由 `stickers.py` 生成，围着头像排；位置在 `build.py` 的 `CHIPS`，电脑、手机各一套。跟着鼠标动的方向要一致，方向相反的话相邻两张会撞上（`t_cover.py` 可核对）。`/cv`、`/cv2` 的封面没有动。
  - **换章衔接**（用户觉得每一章「很突然的没了，马上切了另外一个板块」，2026-12-24）：章末加约半屏的收尾，左边一句总结，右边预告下一章；底色慢慢过渡到下一章封面的主色，下一章的封面从小卡片长到满屏。**用户看过说「感觉对了」，已铺到全篇和设计稿**：四处换章都有收尾；索引 → Nike 只做底色过渡和封面放大；最后一章后面的收尾通向网页工具，右边可以直接跳到联系方式。文案和顺序在 `build.py` 的 `SEAMS`（最后一处单独写在 `.more` 前面），颜色在 `src/cv3.css` 的 `.to-nike`、`.to-ugg`、`.to-ai`、`.to-sport`、`.to-arena`、`.to-lux`、`.to-more`；六个封面都有「01 / 05」这样的编号（DESCENTE 和 Arena 都是 04），Part 编号和索引一致。改章节顺序时这几处要一起改：`--at` 是上一章末尾的底色，上一章换了就要跟着换，深底的收尾用白字；`t_seam.py` 可核对。
  - **用户在设计稿里移走的四屏，这里也不放**：UGG 的「目标一」工具箱（工时、错误率两个数跟着去掉）、AI 大赛、扫码和软件下载、结尾的培训；`/cv2` 重新生成 `/cv3` 时不要带回来，`test_cv3` 会查。剩下的三个目标顺成一、二、三，标题是转成轮廓的 svg，序号由 `goals.py` 换。`/cv`、`/cv2` 里这几屏还在。
  - **不要直接改 `cv3/`**：由 `tools/cv3_build/build.py` 从 `cv2/` + `tools/cv3_build/src/`、`img/` 生成（步骤见那里的 `README.md`）。文字、数字、图片都从 `/cv2` 的页面原样截取，不手抄；`/cv2` 改了内容要重新生成 `/cv3`，业绩数字是否一致由 `test_cv3` 核对。
  - **`cv3/` 和 `tools/cv3_build/img/` 没有入库**（`.gitignore`）：成品、新增的 82 张图和 36 张小图等用户确认后再提交，到时从 `.gitignore` 去掉那两行。生成目录在用户的电脑上，服务器上这一份不要随手删。
  - **不用口令，所有人可看**（用户要求，2026-12-24；`/cv`、`/cv2` 仍要口令）：nginx 配置 `/etc/nginx/snippets/pim-cv3.conf`（模板 `deploy/nginx-pim-cv3.conf`）里没有 `auth_request`，`/cv3/` 下的文件都是公开的，不要放别的文件。页面仍有 `noindex`，不让搜索引擎收录。`cv_gate.PATHS` 里还留着 `/cv3`，不起作用，要加回口令时只改 nginx。
  - 手机上成组的小卡片一律横滑（`src/cv3.css` 里 `.bento,.goal4 .g4,.hots,.duo,.ai-two`），新版会员页横滑说明时，上面的样机跟着滚到那一段。
  - 从下往上展开的图要提前取（`src/cv3.js` 的 `soon`，往下还有三屏时先取）：展开前是裁掉的，浏览器自带的懒加载会等动画开始才去取，网速慢时对着空框播。新加这类版块要把选择器补进去，`t_slow.py` 可核对。五章封面和结尾页的标题由 `covers` 在首屏取完后先取好（几十 KB 的标志和标题字排在封面大图前面，各版块的标题字跟在后面，15 个 svg 压缩后不到 70 KB），不然从底栏直接跳过去时标志会晚一两秒才出来，`t_jump.py` 可核对。
  - 从底栏跳转时把目标那一章的图调成高优先级（`first`）：浏览器自带的懒加载会顺带取上一章末尾的几十张图（离屏幕好几屏的也取），不调就要排在它们后面。
  - 显示得小的图用小图（`thumbs.py` 生成 `img/*-s.webp`，长图和小圆图原来比实际显示大三四倍）；能点开的长图在 `data-full` 里留着原图，看大图时先铺小图，原图到了原地换上；不是长图的（UI Kit 的楼层）要在 `data-w` 里写原图的宽，不然换图时会突然变大。
  - 测试：`test_cv3`（离线；没有 `cv3/` 目录时跳过）。
- `/zg`（张歌 · 电商视觉设计作品集，用户要求，2026-12-06）：独立静态网页，**由 nginx 直接提供，不经过 Streamlit**，改文件不用重启 pim。文件在 `zg/`（`index.html`、`zg.css`、`zg.js`、`img/`、`svg/`、`font/`），`/zg/` 下公开访问，**不要放别的文件**。nginx 配置 `/etc/nginx/snippets/pim-zg.conf`，由 `sites-available/pim` 的 443 块 include（不在代码仓库里，备份 `pim.bak-zg`）。没有放进顶部导航和首页（用户没要求）。
  - 内容来自 Figma 文件 `5GGxePQcSRHtjkm26pS8yw` 的画板「张歌 · 电商视觉设计作品集 · 暖调编辑版」（node `114:1474`，24 屏，每屏 1920×1200），文案、坐标、颜色逐项照搬；页面上有电话、邮箱、二维码，所以 `noindex`。
  - 生成方式（`tools/zg_build/`，在本机跑，服务器上没有 Chromium）：Figma MCP 的 `get_design_context` 逐屏取代码 → `extract.py` 从会话记录抽出 → `convert.py` 把 Tailwind 换成内联样式 → `raster.py` 用无头 Chromium 把含位图的图层组按可见区域截成 2 倍 WebP（手机屏里的首页长图整张截，给滚动用；手机外框带透明）→ `build.py` 换图并按图层名挂动效钩子 → `page.py` 按页面用字做字体子集、加 `?v=` 内容哈希。改设计稿后整套重跑，不要手改 `index.html` 里的坐标。
  - 文字是真文字（不是图片）；字体都是开源子集（思源宋体 / 黑体、Inter、Instrument Serif、Source Serif 4），设计稿里的 Gotham 是商业字体，用 Montserrat 代替（`mont-400.woff2`），不要上传 Gotham。
  - 画板整块 `zoom` 缩放，同时看窗口宽和高（与 `/cv` 一致）；820px 以下按宽度缩放、不钉住（手机上字很小，还没做专门的手机版式）。
  - 苹果式动效（`zg.js` 写每屏的 `--e` 进入 / `--p` 钉住进度 / `--x` 离开，`zg.css` 用 calc 换算，跟随滚动的不加 transition）：文字上浮去模糊依次出现、分隔线展开；封面两张照片自下而上揭开；章节页圆环从两侧收拢、黑色圆标放大并在钉住时推近；品牌概览右侧大图随滚动展开、数字从 0 滚到目标值；店铺首页屏钉住 150vh，**手机里的整页首页跟着滚动**，右侧楼层分层升起；海报错落升起；横版素材左右滑入；目录卡片悬停时手机里的首页自动下翻。进场 `.in` 由滚动位置判断（兜底快速拖动），不只靠 IntersectionObserver。「减少动态效果」时不位移不钉住，只做 150ms 淡入。
  - 测试：`test_zg`（离线）。
- `/zg2`（张歌 · 电商设计作品集 2026，用户要求，2026-12-20）：与 `/zg` 是两个独立页面（设计稿不同），同样是静态网页、**由 nginx 直接提供，不经过 Streamlit**，改文件不用重启 pim。文件在 `zg2/`，公开访问，**不要放别的文件**。nginx 配置 `/etc/nginx/snippets/pim-zg2.conf`（模板 `deploy/nginx-pim-zg2.conf`，443 块 include，备份 `pim.bak-zg2`）。没有放进导航和首页（用户没要求）。
  - 内容来自 Figma 文件 `GnoLvrNIX2p9JuGi2Hbqvo` 的画板「作品集-加UA-恢复的」（node `234:3`，1920×32806，隐藏图层不取），文案逐字照搬；有电话、邮箱、微信二维码，所以 `noindex`。共 16 屏：封面、介绍、AI 工作流、UA（封面、日销改版、改版前后对照、618 / IP / 日销首页）、UGG（封面、D11 / 51 / 日销首页、两屏 KV）、结尾。
  - 生成方式见 `tools/zg2_build/README.md`（本机跑）。**不要手改 `zg2/` 里的文件**：文案和版式在 `build.py`，样式、脚本源在 `src/`；样式里 `12u` 表示设计稿 12px。改完要重新生成，`?v=` 是内容哈希（浏览器缓存 7 天，`test_zg2` 会核对）。
  - 不是绝对定位照搬，是流式布局重写：1rem = 设计稿 100px，桌面同时看窗口宽和高；820px 以下是专门的手机版式（750 宽单列，右侧分栏改横滑）。
  - 字体：思源黑体子集；设计稿的 Gotham 是商业字体，正文用 Montserrat 代替，封面 / 结尾大字是 Figma 导出的 SVG 轮廓。不要上传 Gotham。封面底色按图层声明 `#F8F8F8`（Figma 截图里发灰是混合模式透出画布底色）。
  - 动效：`zg2.js` 写每屏 `--e` / `--p` / `--x`；**封面和结尾完全静止，没有入场和滚动动效、不钉住**（2026-12-20 用户要求，原来字标会滑入，不要加回去；`test_zg2`、`func.py` 核对）；**改版前后对照钉住 620svh，两页长度不同但同时到底**；**六屏店铺首页的手机样机固定显示首屏，不跟随滚动、不钉住**（2026-12-20 用户要求，原来会跟着滚，不要改回去；`test_zg2`、`phone.py` 核对）；AI 时间条依次展开；业绩数字从 0 滚到目标值。「减少动态效果」时不钉住、不位移，长图在框内自己滑动看。
  - 两个坑：一屏放得下的版块停稳后要整屏都播进场（`sweep()` 的 `full`），否则贴着屏幕底边的内容一直不出现；`--mwh`（手机上对照窗口高度）要写在版块上，只写给一个框另一页会滚过头。图片由 `frame()` 提前取好当前屏和后两屏（线路慢，2026-12-20 线上实测等滚到才下载会看到空手机框），不要改回只靠浏览器懒加载；`ahead.py` 可核对。
  - **手机上的 UA、UGG 封面大图单独出图**（`hero-*-m.webp`，2026-12-20 用户反馈发糊）：原来用桌面横图按屏高铺满，3 倍屏上放大 2.34 倍；Figma 里没有更大的原图，所以改成按宽度铺满、原图 1:1 取 1170 像素宽，上下用干净的天空 / 草地 / 毯子取色延伸（不要用镜像，会映出倒着的脚）。不要改回 `object-fit:cover` 铺满屏高。取景避开了 UA 原图右下角的「豆包 AI 生成」水印。`tools/zg2_build/hero.py` 核对放大倍数。
  - 每屏右上角 ☰ 打开章节目录（设计稿只画了图标，功能是加的），跳转用底色淡入淡出，不用平滑滚动。
  - 测试：`test_zg2`（离线）。
- `/zg3`（张歌 · 电商视觉设计作品集 2026，暖白 + 陶土橙，用户要求，2026-12-20）：与 `/zg`、`/zg2` 各自独立的静态网页，**由 nginx 直接提供，不经过 Streamlit**，改文件不用重启 pim。文件在 `zg3/`，公开访问，**不要放别的文件**。nginx 配置 `/etc/nginx/snippets/pim-zg3.conf`（模板 `deploy/nginx-pim-zg3.conf`，443 块 include，备份 `pim.bak-zg3`）。没有放进导航和首页（用户没要求）。
  - 内容来自 Figma 文件 `GnoLvrNIX2p9JuGi2Hbqvo` 的画板 node `238:3`（19 屏，1920×1200 一屏），文案照搬；图层名和实际文字常不一致，以文字为准。有电话、邮箱、微信二维码，所以 `noindex`。
  - 生成方式见 `tools/zg3_build/README.md`（本机跑）。**不要手改 `zg3/` 里的文件**；AI 工作流版块直接取自 zg2 的生成结果，只换配色，改那一段文案要先改 zg2。
  - 沿用用户在 `/zg2` 上定的规矩：**封面封底静止、手机样机固定首屏、手机大图不放大**。设计稿里缩小过的图（UGG 摄影 1024 宽、UGG 标志 32×32、二维码、对照长图）都换成了 zg2 的高清原图，不要换回设计稿导出的小图；LEGO、VERSACE 两张 KV 在 Figma 里只有 584 宽，没有更大的。
  - 动效：章节圆章由小放大并在钉住时推近；品牌概览右侧大图从右往左展开、数字滚动；改版对照先让标题退场、两页升到顶，再同时滚到底（钉住 640svh）；五栏上下交错滑入；两张海报飞入张开。「减少动态效果」时不位移不钉住。
  - 右下角页码点开是章节目录（外观与设计稿一致，功能是加的）。
  - 测试：`test_zg3`（离线）。
- `/zg4`（张歌 · 电商视觉设计作品集 2026，陶土橙海报封面，用户要求，2026-12-22）：与 `/zg`、`/zg2`、`/zg3` 各自独立的静态网页，**由 nginx 直接提供，不经过 Streamlit**，改文件不用重启 pim。文件在 `zg4/`，公开访问，**不要放别的文件**。nginx 配置 `/etc/nginx/snippets/pim-zg4.conf`（模板 `deploy/nginx-pim-zg4.conf`，443 块 include，备份 `pim.bak-zg4`）。没有放进导航和首页（用户没要求）。
  - 内容来自 Figma 文件 `GnoLvrNIX2p9JuGi2Hbqvo` 的 node `281:2`（19 屏）。与 `/zg3` 逐屏比对，只有三处不同：封面（通栏 Portfolio 轮廓字、三张叠放照片）、AI 工作流版式、封底黑色二维码；其余 16 屏直接取 zg3 的成品。有电话、邮箱、微信二维码，所以 `noindex`。
  - 生成方式见 `tools/zg4_build/README.md`（本机跑）。**不要手改 `zg4/` 里的文件**；改那 16 屏要先改 zg3 再重新生成。
  - 沿用用户在 `/zg2` 上定的规矩：**封面封底静止、手机样机固定首屏、手机大图不放大**（`test_zg4`、`func.py` 核对）。
  - 坑：`.pin` 的居中在新版 Edge / Chrome 里对块级元素也生效，手机上 AI 版块会按内容宽度收缩、被不换行的文案撑出屏幕，所以 `.wrap` 写了 `justify-self:stretch`，不要删。
  - 测试：`test_zg4`（离线）。
- 模型指纹检测是第三方网站（`mod_ai.FINGERPRINT_URL`，用户要求），只在导航「更多」→「AI 服务」的二级菜单和 `/ai` 顶部放跳转，新标签页打开，不嵌入、不搬内容。
- Agent 编程榜是第三方网站 Arena 的排行榜（`mod_ai.ARENA_URL`，2026-12-31 用户要求），只在导航「更多」→「AI 服务」的二级菜单放跳转，新标签页打开，`/ai` 页面没有放。
- 导航在页顶透明，滚动后过渡成毛玻璃（用户要求，参考 91ais.com）：`assets/nav.js` 由 `tools/brand_frontend.py` 写进入口页，滚动时给 `<html>` 加 `data-scrolled`；样式在 `motion.css` 的 `stHeader::before`；「更多」下拉菜单（`stTopNavPopoverBody`）同样是毛玻璃。改 `nav.js` 后要重启才会写进入口页。
- **首页加载动画**（用户要求，2026-12-23）：`assets/logo-intro.js`，由 `tools/brand_frontend.py` 写进入口页，`assets/splash.html` 调用它的 `start()` / `leave(show)`。打开首页时小浣熊（蓝底、敲键盘）在屏幕正中循环敲「rako.im」；内容准备好后把剩下的字快速敲完，跳回左上角变成黑白 Logo（下蹲、弧线跃出、字拖在后面、落地弹一下再眨眼；用户嫌匀速缩回太呆板，不要改回去），页面同时淡入。只在整页打开首页时播；其他页面、站内切换、系统设了减少动态效果时不播。Logo 图片以 data URI 直接写进脚本（`__LOGO_WIDE__` 占位），加载时不用再等下载。
  - 真正的 Logo 播放时只是透明（`html[data-logo-intro]`），动画层 `.rako-intro` 盖在上面、不接收点击；切换深浅、换页、出错或超时都会立即撤掉。坐标沿用 `logo-wide.svg` 的 viewBox，字是用原 Logo 图片裁切的，所以**换 Logo 时要同步改脚本里的浣熊路径**。
  - 缩回前要等 Logo 停稳（`layout.css` 的 `--edge` 生效、位置连续几帧不变，最多等 1 秒），否则会缩到错的位置。加载时头的位置（`SEATED`）和黑斑颜色要先设好，不能只写在缩回动画里；改完要看加载中的截图，不能只看收尾。
  - 改完运行 `sudo -u tlhweb .venv/bin/python tools/brand_frontend.py` 就会写进入口页，不用重启。
- **首页准备好再一起出现**（用户要求，2026-12-23）：`assets/splash.html` 由 `tools/brand_frontend.py` 写进入口页。打开首页时给 `<html>` 加 `data-splash="on"`，整个 `#root` 和深浅开关先 `visibility: hidden`，屏幕上只有加载动画；第一屏的按钮和 `home.css` 都到了再放开（最多等 30 秒）。
  - **不要提前显示任何内容**：做过先显示第一屏文案的静态首屏，用户明确不要；Streamlit 的灰色骨架占位块、样式没到位的正文同样不能露出来。不要改成 `display: none`（开场动画和导航要量尺寸）。
- **搜索和分享信息**（用户同意，2026-12-23）：描述、分享卡片、首页标题 `HOME_TITLE` 在 `tools/brand_frontend.py`，其他页面标题仍是「Rako 工作台」。所有网址共用一个入口页，**不要写 canonical / og:url**，否则其他页面不被收录。`robots.txt`、`sitemap.xml`、`og.png`（1200×630，首页截图）在 `seo/`，由 nginx 直接提供；网站地图只列公开页面，要登录或口令的（含 `/cv`）不写，增减公开页面时同步改。
- **液态玻璃**（用户要求，2026-12-23，参考 `github.com/zminbo1/liquid-glass-ui`）：导航（滚动后变成浮起的胶囊，页顶仍透明）、下拉菜单、弹窗、首页按钮。`assets/glass.js` 按元素尺寸算出折射位移贴图，做成 SVG 滤镜写到 `--lg-lens`；颜色、亮边、退路在 `assets/glass.css`。
  - **没有直接引入原库，不要改回去**：它用一张不透明画布盖住并重画整页，不显示 iframe、阴影、渐变、系统控件，表格、上传框、标题「AI」流光和首页粒子都会坏。这里只移植了折射公式和材质参数（MIT，声明在 `glass.js` 开头和 `assets/glass.LICENSE.txt`，要保留）。
  - 折射只有 Chromium（Chrome、Edge）有；Safari、Firefox 自动退回毛玻璃加亮边。只给浮在内容上面的东西加，正文、表格、输入框不加，玻璃不叠玻璃。
  - 坑：祖先元素有 `filter`（`blur(0px)` 也算）或小于 1 的 `opacity` 时，按钮取不到背后的画面，折射会消失；所以首页的入场动画 `rise` 改成 `animation-fill-mode: backwards`。弹窗的底色在 `role="dialog"` 的上一层。
  - `glass.js` 由 `tools/brand_frontend.py` 写进入口页，改后要重启；`glass.css` 刷新即生效。验证折射是否生效：在画面后面垫条纹背景截图，纯色背景看不出来。
- **深色 / 浅色开关**（用户要求）：按钮在导航最右侧，默认深色（用户要求，不跟随系统），只有点过开关才存浏览器 `rako_theme`，选过浅色的人保持浅色。`assets/nav.js` 写进入口页 `<head>`，给 `<html>` 加 `data-theme`，并接管 `matchMedia("(prefers-color-scheme: …)")`，让 Streamlit 的 System 主题实时跟着换，不刷新页面（升级 Streamlit 后要看一下是否仍生效）。
  - 自写样式一律用 `motion.css` 里的颜色变量，**不要写死颜色**；Streamlit 自带控件的颜色在 `.streamlit/config.toml` 的 `[theme.light]` / `[theme.dark]`，不要在 `[theme]` 里加回 `base` 和颜色。
- **全站页脚**（用户要求，2026-12-03，样式参考 pszhuli.com 的页脚）：`modules/site_footer.py` + `assets/footer.css`，`app.py` 在 `st.navigation(...).run()` 之后调用，每个页面底部都有。跟随网站深浅（用户要求）：浅色是浅灰底深色字、Logo 原样，深色是黑底浅色字、Logo 反白，颜色在 `footer.css` 顶部两段变量里，撑满正文区宽度（负边距抵消正文区左右留白，留白是 `layout.css` 的 `--gutter`，页脚内容与正文同样限宽 `--measure`；不要改成 `100vw` 或 `cqw`，都含滚动条会横向溢出），有页脚的页面去掉正文底部留白。左边几列站内链接（设计工具、Figma 插件、AI 服务（AI 服务 + 三个检测页，原「环境检测」栏，2026-12-03 跟导航一起并入）、关于我们（作品集）、联系我们，电话取 `mod_ai.PHONE`），右边反白 Logo 和版权。不放电脑开关、VPN 订阅、账号；没有 ICP 备案号（香港服务器），不要编。改页面网址要同步 `COLUMNS`，`test_footer` 会核对。
  - **页脚样式由 `app.py` 在导航之前调用 `site_footer.style()` 加载，不要挪回 `render()` 里**（用户反馈，2026-12-03）：切换页面时 Streamlit 先清掉旧页面内容，新页面出来前只剩旧页脚排在第一个，样式若跟页脚放在页尾会一起被清掉，页顶闪出一块没样式、发虚的链接列表（像截图）。`footer.css` 里 `stElementContainer:first-child:has(.sf)` 把这时的旧页脚藏起来；不要加 `data-stale` 条件，旧页脚先挪到第一个、几毫秒后才标成过期。
- **全站布局**（用户要求，2026-12-23，按 Apple《Human Interface Guidelines》的 Layout）：参考线、页边距、页顶留白、标题层级、点击区集中在 `assets/layout.css`（`app.py` 在 `glass.css` 后面加载），各页样式不要另写一套。
  - 导航（Logo 左边、深浅开关右边）、正文、页脚对齐同一条边；窄窗口按 `--gutter` 留边，宽窗口正文最宽 `--measure`（80rem）并居中。限宽加在正文区的每个一级内容上，不加在正文区本身，否则页脚撑不满；`max-width` 里的 `min(100%, …)` 不能省，否则固定宽度的表单在手机上会撑出屏幕。
  - 导航在正文滚动区外面，宽度含滚动条，所以 `nav.js` 把滚动条宽度写进 `--sbw`，只给导航用。导航容器用外边距、不用内边距，图标固定 1em 宽：Streamlit 算能放几项时不扣内边距，中等宽度会多放一项、压到 Logo。
  - 页顶留白 `--page-top` 跟窗口高度走（手机横屏不能让空白占掉大半屏）；内容少的页面页脚也贴底。
  - 按钮 44px 那条规则特意只用低优先级，不压各页自己更高的按钮（表格转化品牌按钮、Figma 下载等），不要加 `html body`；窄窗口和触屏上分段按钮、下拉框、输入框也加到 44px，问号图标用伪元素扩大点击区。
  - 工具页统一：左边输入（描述、上传、预览），右边设置，开始按钮在右栏末尾；手机上自然变成先输入、再设置、最后按钮。分栏都是 `[3, 2]`。
  - 首页第一屏文案按整个窗口居中（扣掉导航和底部留白），其余各屏和手机端位置不变。
  - 升级 Streamlit 后要看一下：导航不压 Logo、1440 和 1920 宽时三处左边对齐、390 宽不横向溢出。
- **导航图标和颜色统一**（用户要求，2026-12-03）：图标都用线性（描边）风格、互不重复，不用 `hd`、`font_download` 这类实心字块图标；「更多」也有图标（`apps`，分组名 `:material/apps: 更多`）。颜色在 `motion.css`：普通链接、下拉按钮、下拉菜单里的项未选中都是 `--text-2`、图标与文字同色，悬停 / 展开 / 当前页是 `--ink`（Streamlit 默认链接灰、下拉按钮黑，不要删这几条覆盖）。下拉按钮的图标大小规则按 `aria-label$=" icon"` 匹配所有分组，新增分组不用再补。
- 「图片生成」页面已经下架，不在导航里（`modules/baozun_expand/generate_app.py` 还保留着）。

- **页面上不出现 Streamlit 字样**（用户要求）：`tools/brand_frontend.py` 在 `pim.service` 启动前（`/etc/systemd/system/pim.service.d/brand.conf` 的 `ExecStartPre`）改写 Streamlit 的 `static/index.html` 和 `favicon.png`：标题、图标、语言、隐藏右上角运行状态、写入 `assets/zh-dialog.js`（「Page not found」、断线、报错框换成中文）。升级后会自动重做；升级后跑 `test_brand`，并看一下英文原文是否变了。源码里的 Apache 2.0 版权声明按许可证保留。
- 页面报错不给访客看细节（`showErrorDetails = "none"`），排查看 `journalctl -u pim`。

## 已知问题 / 待办

- 生成的图片字节保存在每个页面会话的内存里，多人同时出大图时可能内存紧张。
- 参考图在每次页面重跑时都会重新压缩，上传多张时页面会变慢。
- `curl_cffi` 没有安装，Scrapling 的 Chrome TLS 伪装没有生效，宝尊会话实际使用的是普通 `requests`。
