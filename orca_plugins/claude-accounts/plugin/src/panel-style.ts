// Adapted from GPTSWAG cloud-cat-quota (MIT, see LICENSE).
// Colors are Apple's published iOS system colors: blue for controls, green / orange / red only for state.
// Layout follows Apple's Human Interface Guidelines: one margin, an 8 px rhythm, one card per group, controls at the
// top. Type is in rem so it follows the text size; nothing that holds text has a fixed height.
export const PANEL_CSS = `
:root {
  color-scheme: dark;
  --edge: 16px; --gap: 8px; --group: 24px; --pad: 12px; --hit: 28px; --bar: 3.25rem;
  --t-s: .6875rem; --t-m: .75rem; --t-b: .8125rem; --t-l: .9375rem; --t-xl: 1.375rem;
  /* iOS system colors, dark. The panel sits beside other content, so it uses the elevated grouped backgrounds. */
  --bg: #1c1c1e; --card: #2c2c2e; --fg: #fff; --muted: #aeaeb2;
  --line: rgba(84, 84, 88, 0.65); --track: rgba(120, 120, 128, 0.36); --fill: rgba(120, 120, 128, 0.24); --hover: rgba(120, 120, 128, 0.36);
  --blue: #0091ff; --green: #30d158; --orange: #ff9230; --red: #ff4245; --yellow: #ffd600;
  /* Small text takes the increased-contrast variants, buttons with white text the light one. */
  --blue-t: #5cb8ff; --green-t: #30d158; --orange-t: #ff9230; --red-t: #ff6165; --yellow-t: #ffd600; --blue-b: #1e6ef4;
  --tint: 18%;
  /* Liquid Glass, regular variant: thin for the toolbar, thick where there is text to read. */
  --glass: rgba(72, 72, 76, 0.5); --glass-thick: rgba(44, 44, 46, 0.82);
  --rim: inset 0 1px 0.5px rgba(255, 255, 255, 0.28), inset 0 -0.5px 0.5px rgba(255, 255, 255, 0.12), inset 0 0 0 0.5px rgba(255, 255, 255, 0.16);
  --lift: 0 1px 2px rgba(0, 0, 0, 0.3), 0 6px 18px rgba(0, 0, 0, 0.35);
  --a1: #6d7cff; --a2: #00d2e0; --a3: #ff375f; --rest: #8e8e93;
}
html.light {
  color-scheme: light;
  --bg: #f2f2f7; --card: #fff; --fg: #000; --muted: #6c6c70;
  --line: rgba(60, 60, 67, 0.2); --track: rgba(120, 120, 128, 0.2); --fill: rgba(120, 120, 128, 0.12); --hover: rgba(120, 120, 128, 0.2);
  --blue: #0088ff; --green: #34c759; --orange: #ff8d28; --red: #ff383c; --yellow: #ffcc00;
  --blue-t: #1e6ef4; --green-t: #008932; --orange-t: #c55300; --red-t: #e9152d; --yellow-t: #a16a00;
  --tint: 12%;
  --glass: rgba(255, 255, 255, 0.5); --glass-thick: rgba(255, 255, 255, 0.8);
  --rim: inset 0 1px 0.5px #fff, inset 0 -0.5px 0.5px rgba(255, 255, 255, 0.8), inset 0 0 0 0.5px rgba(255, 255, 255, 0.7);
  --lift: 0 0 0 0.5px rgba(0, 0, 0, 0.07), 0 1px 2px rgba(0, 0, 0, 0.06), 0 6px 18px rgba(0, 0, 0, 0.12);
  --a1: #6155f5; --a2: #00c3d0; --a3: #ff2d55; --rest: #aeaeb2;
}

* { box-sizing: border-box; }
[hidden] { display: none !important; }
html, body { margin: 0; padding: 0; height: 100%; overflow: hidden; }
body {
  font-family: var(--orca-font-sans, -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", sans-serif);
  font-size: var(--t-b); line-height: 1.45; font-variant-numeric: tabular-nums;
  color: var(--fg); background: var(--bg); -webkit-font-smoothing: antialiased;
}
button, input, select { font: inherit; color: inherit; }
svg { flex: none; }
h2, h3 { margin: 0; font-size: var(--t-b); font-weight: 600; }
h3 { font-size: var(--t-m); }
#app { position: relative; height: 100%; }

/* 顶栏：内容从下面滚过时淡出。标题下面淡得多，保证看得清；按钮那边淡得少，让玻璃透出内容 */
.hd { position: absolute; inset: 0 0 auto; z-index: 10; height: var(--bar); padding: 0 var(--edge); display: flex; align-items: center; gap: 8px; }
.hd::before, .brand::before { content: ""; position: absolute; inset: 0 0 -12px; z-index: -1; pointer-events: none; }
.hd::before { background: linear-gradient(color-mix(in srgb, var(--bg) 70%, transparent), transparent); }
.brand::before {
  right: calc(var(--edge) + 4 * var(--hit) - 12px);
  background: color-mix(in srgb, var(--bg) 84%, transparent); backdrop-filter: blur(14px);
  mask-image: linear-gradient(#000 72%, transparent), linear-gradient(90deg, #000 calc(100% - 28px), transparent); mask-composite: intersect;
}

/* 液态玻璃只给浮在内容上面的控件：右上角按钮组和弹出面板。内容卡片不用；玻璃上的图标用单色 */
.tools {
  flex: none; display: flex; padding: 4px; border-radius: 999px;
  background: var(--glass); box-shadow: var(--rim), var(--lift); backdrop-filter: blur(5px) saturate(180%);
  transition: transform .25s cubic-bezier(.34, 1.56, .64, 1);
}
html.lens .tools { backdrop-filter: blur(2px) url(#lens) saturate(180%); }
.tools:active { transform: scale(1.05); }
.brand { flex: 1; min-width: 0; }
.brand h1 { margin: 0; display: flex; align-items: center; gap: 8px; font-size: var(--t-b); line-height: 1.3; font-weight: 700; white-space: nowrap; }
.when { display: block; padding-inline-start: 16px; font-size: var(--t-s); line-height: 1.3; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.p-dot { flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--green); animation: pulseDot 2.2s infinite; }
.p-dot.warn { background: var(--orange); animation: pulseWarn 1.8s infinite; }
.p-dot.danger { background: var(--red); animation: pulseDanger 1.3s infinite; }
.p-dot.neutral { background: var(--muted); animation: none; }

/* 按钮：只有真正能点的东西才长这样 */
.btn, .tbtn {
  flex: none; min-height: var(--hit); display: inline-flex; align-items: center; justify-content: center; gap: 4px;
  border: 0; border-radius: 8px; background: var(--fill); color: color-mix(in srgb, var(--blue-t) 82%, var(--fg));
  padding: 4px 10px; font-size: var(--t-m); font-weight: 600; line-height: 1.3; white-space: nowrap; cursor: pointer;
  transition: background-color .15s;
}
.btn:hover:not([disabled]) { background: var(--hover); }
.btn.pri { background: var(--blue-b); color: #fff; }
.btn.pri:hover:not([disabled]) { background: color-mix(in srgb, var(--blue-b) 88%, #000); }
.btn.del, .btn.alert { color: color-mix(in srgb, var(--red-t) 70%, var(--fg)); }
.tbtn { width: var(--hit); padding: 0; border-radius: 999px; background: none; color: var(--fg); }
.tbtn:hover:not([disabled]), .tbtn[aria-expanded="true"] { background: var(--fill); }
.btn[disabled], .tbtn[disabled] { opacity: .45; cursor: default; }
button:focus-visible, .log:focus-visible, .wk-col:focus-visible { outline: 2px solid var(--blue); outline-offset: 1px; }
.log:focus-visible { outline-offset: -2px; }
.spin { animation: spin .75s linear infinite; }

/* 滚动区：窄时一列，宽时两列 */
#main { height: 100%; overflow-y: auto; scrollbar-width: thin; padding: calc(var(--bar) + 4px) var(--edge) var(--group); scroll-padding-top: calc(var(--bar) + 12px); }
.wrap { max-width: 1080px; margin: 0 auto; display: flex; flex-direction: column; gap: var(--pad); }
.cols, .col { display: flex; flex-direction: column; gap: var(--group); min-width: 0; }
.now { display: flex; flex-direction: column; gap: var(--pad); }
@media (min-width: 680px) {
  .cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); align-items: start; }
}
.card { border: 1px solid transparent; border-radius: 12px; background: var(--card); }
.sec-hd { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 0 12px; margin-bottom: var(--gap); }
.note { font-size: var(--t-s); color: var(--muted); }
.pill, .err { --s: var(--green); --t: var(--green-t); background: color-mix(in srgb, var(--s) var(--tint), transparent); color: color-mix(in srgb, var(--t) 74%, var(--fg)); }
.pill { flex: none; padding: 1px 8px; border-radius: 999px; font-size: var(--t-s); line-height: 1.5; font-weight: 600; white-space: nowrap; }
.pill.plan, .pill.neutral { background: var(--fill); color: var(--fg); }
.pill.gold { --s: var(--yellow); --t: var(--yellow-t); }
.pill.warn { --s: var(--orange); --t: var(--orange-t); }
.pill.danger, .err { --s: var(--red); --t: var(--red-t); }
.cut { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* 需要处理的事放最上面 */
.err, .tip { display: flex; align-items: center; gap: 12px; padding: 8px var(--pad); border-radius: 12px; font-size: var(--t-m); }
.tip { background: color-mix(in srgb, var(--blue) var(--tint), transparent); }
.err span, .tip span { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.loading { padding: 24px; text-align: center; color: var(--muted); }

/* 当前账号：身份、额度、预计、更新时间是一组 */
.hero { display: flex; align-items: center; gap: 12px; padding: var(--pad); }
.cat-box {
  position: relative; flex: none; width: 48px; height: 48px; border-radius: 12px; overflow: hidden;
  background: linear-gradient(138deg, #3cd3fe 0%, #0088ff 100%);
  display: flex; align-items: center; justify-content: center;
}
.cat-aurora { position: absolute; inset: -28%; background: conic-gradient(from 0deg, transparent 0%, rgba(255,255,255,.35) 18%, transparent 36%, rgba(255,255,255,.18) 58%, transparent 78%); animation: catRingSpin 8s linear infinite; pointer-events: none; }
.cat-svg { position: relative; width: 94%; height: 94%; overflow: visible; }
.hero-info { min-width: 0; flex: 1; }
.hero-name { display: flex; align-items: center; gap: 8px; font-size: var(--t-l); }
.hero-msg { margin-top: 4px; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; font-size: var(--t-m); }
.gauges { display: grid; grid-template-columns: 1fr 1fr; padding: 4px 0 var(--pad); }
.gauge { min-width: 0; padding: 0 8px; display: flex; flex-direction: column; align-items: center; text-align: center; }
.gauge + .gauge { border-inline-start: 1px solid var(--line); }
.ring-wrap { position: relative; width: 5.5rem; height: 5.5rem; }
.ring-svg { display: block; width: 100%; height: 100%; transform: rotate(-90deg); }
.ring-bg, .ring-fg { fill: none; stroke-width: 6.5; }
.ring-bg { stroke: var(--track); }
.ring-fg { stroke: var(--green); stroke-linecap: round; }
.ring-fg.warning { stroke: var(--orange); }
.ring-fg.danger { stroke: var(--red); }
.ring-fg.neutral { stroke: var(--muted); }
.ring-svg.week .ring-fg { stroke-linecap: butt; }
.tick, .tick-edge { stroke: var(--fg); stroke-width: 2.5; stroke-linecap: round; }
.tick-edge { stroke: var(--card); stroke-width: 6; }
.ring-center { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.ring-num { font-size: var(--t-xl); line-height: 1.15; font-weight: 700; letter-spacing: -.02em; }
.ring-num small { font-size: var(--t-s); font-weight: 600; color: var(--muted); }
.ring-lbl, .g-reset { font-size: var(--t-s); color: var(--muted); }
.g-reset { margin-top: 4px; }
.g-time { display: flex; align-items: center; gap: 4px; font-size: var(--t-s); color: var(--muted); }
.g-time i { width: 2px; height: .625rem; border-radius: 1px; background: var(--fg); }
.q-foot { padding: 8px var(--pad); border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 4px; }
.fable { display: flex; align-items: center; gap: 8px; font-size: var(--t-m); }
.fable .s-track { flex: 1; }
.pace { font-size: var(--t-m); font-weight: 600; }
.pace.warn, .note.old { color: var(--orange-t); }

/* 实时速度 */
.spd { --c: var(--muted); padding: var(--pad); display: flex; align-items: center; gap: 12px; }
.spd.ok { --c: var(--green-t); }
.spd.slow { --c: var(--orange-t); border-color: var(--c); }
.spd.stuck, .spd.off { --c: var(--red-t); border-color: var(--c); }
.spd-num { flex: none; min-width: 3.5rem; text-align: center; font-size: var(--t-s); color: var(--muted); }
.spd-num b { display: block; font-size: var(--t-xl); line-height: 1.2; font-weight: 700; color: var(--c); }
.spd-info { flex: 1; min-width: 0; font-size: var(--t-m); overflow-wrap: anywhere; }
.spd-top { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; margin-bottom: 2px; }
.spd-top .pill { --s: var(--c); --t: var(--c); }
.spd-top .btn { margin-inline-start: auto; }
.note.bad { color: var(--orange-t); }

/* 账号 */
.seat-list { display: flex; flex-direction: column; gap: var(--gap); }
.seat { padding: var(--pad); display: flex; flex-direction: column; gap: var(--gap); }
.seat.active { border-color: var(--blue); }
.seat-top { display: flex; align-items: center; gap: 8px; }
.seat-name { font-weight: 600; flex-shrink: 0; max-width: 70%; }
.seat-top .note { margin-inline-start: auto; }
.seat-metrics { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.s-bar-row { display: flex; align-items: baseline; justify-content: space-between; font-size: var(--t-s); color: var(--muted); }
.s-bar-row b { font-size: var(--t-m); font-weight: 600; color: var(--fg); }
.s-track { height: 4px; margin: 2px 0; border-radius: 999px; background: var(--track); overflow: hidden; }
.s-track.week { border-radius: 0; -webkit-mask: linear-gradient(90deg, #000 calc(100% - 2px), transparent 0) 0 0 / calc((100% + 2px) / 7) 100%; mask: linear-gradient(90deg, #000 calc(100% - 2px), transparent 0) 0 0 / calc((100% + 2px) / 7) 100%; }
.s-track.week .s-fill { border-radius: 0; }
.s-fill { height: 100%; border-radius: 999px; background: var(--green); }
.s-fill.warning { background: var(--orange); }
.s-fill.danger { background: var(--red); }
.s-fill.neutral { background: var(--muted); }
.seat-foot { display: flex; flex-wrap: wrap; align-items: center; gap: var(--gap); }
.seat-acts { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: var(--gap); margin-inline-start: auto; }
.seat-state { flex: 0 1 auto; font-size: var(--t-s); color: var(--muted); }
.seat-state.danger { color: var(--red-t); }
.seat-state.success { color: var(--green-t); }
.in-use { flex: none; min-height: var(--hit); display: inline-flex; align-items: center; gap: 4px; font-size: var(--t-m); font-weight: 600; color: var(--blue-t); }

/* 用量：今天、累计和 7 天走势是一组 */
.kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--pad) 8px; padding: var(--pad); }
.kpi { min-width: 0; display: flex; flex-direction: column; }
.kpi b { font-size: var(--t-l); font-weight: 700; }
.wk { padding: var(--pad); border-top: 1px solid var(--line); }
.wk-cols { container-type: inline-size; display: grid; grid-template-columns: repeat(7, 1fr); }
.wk-col { min-width: 0; border-radius: 6px; cursor: default; }
.wk-col:hover { background: var(--fill); }
.wk-plot { min-height: calc(60px + 1rem); display: flex; flex-direction: column; justify-content: flex-end; align-items: center; border-bottom: 1px solid var(--line); }
.wk-val { font-size: var(--t-s); font-weight: 600; }
.wk-bar { width: 20px; display: flex; flex-direction: column; gap: 2px; border-radius: 4px 4px 0 0; overflow: hidden; }
.wk-bar i { flex: 1 1 0; min-height: 1px; }
.wk-day { display: block; text-align: center; font-size: var(--t-s); line-height: 1.7; letter-spacing: -.02em; color: var(--muted); white-space: nowrap; }
@container (max-width: 17rem) { .wk-day .mo { display: none; } }
.wk-day.off { opacity: .55; }
.wk-read { margin-top: 4px; min-height: 2.9em; }
.wk-keys { display: flex; flex-wrap: wrap; gap: 0 12px; min-width: 0; }
.wk-keys span { max-width: 9rem; }
.wk-keys i { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-inline-end: 4px; }
/* 账号颜色固定：靛蓝、青、粉。不用绿橙红（留给状态）；已用 dataviz 校验器确认色盲也能两两分清 */
.a1 { background: var(--a1); } .a2 { background: var(--a2); } .a3 { background: var(--a3); } .rest { background: var(--rest); }

/* 最近请求：一张列表，细节点开才看 */
.logs { overflow: hidden; }
.log { display: grid; grid-template-columns: minmax(0, 1fr) auto 12px; align-items: center; gap: 2px 8px; padding: 8px var(--pad); cursor: pointer; }
.log + .log, .more { border-top: 1px solid var(--line); }
.log:hover, .more:hover { background: var(--fill); }
.log-name { display: flex; align-items: center; gap: 8px; min-width: 0; font-size: var(--t-m); font-weight: 600; }
.log-cost { font-size: var(--t-m); font-weight: 600; text-align: end; }
.log.fail .log-cost { color: var(--red-t); }
.chev { grid-column: 3; grid-row: 1 / 3; color: var(--muted); transition: transform .15s; }
.log.open .chev { transform: rotate(90deg); }
.log-r2 { grid-column: 1 / 3; grid-row: 2; display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.log-detail { display: none; grid-column: 1 / 3; padding-inline-start: 12px; font-size: var(--t-s); color: var(--muted); }
.log.open .log-detail { display: block; }
.more { width: 100%; min-height: 36px; border-width: 1px 0 0; border-style: solid; border-color: var(--line); background: none; font-size: var(--t-m); font-weight: 600; color: var(--blue-t); cursor: pointer; }
.more:focus-visible { outline-offset: -2px; }
.empty { padding: 24px var(--pad); text-align: center; font-size: var(--t-m); color: var(--muted); }

/* 设置和诊断浮层：字多，用厚一点的玻璃 */
.pop {
  position: absolute; top: calc(var(--bar) + 2px); inset-inline: 8px; z-index: 20; max-width: 400px; margin-inline-start: auto;
  max-height: calc(100% - var(--bar) - 10px); overflow-y: auto; scrollbar-width: thin;
  border-radius: 20px; padding: 16px;
  background: var(--glass-thick); box-shadow: var(--rim), var(--lift), 0 16px 40px rgba(0, 0, 0, 0.18); backdrop-filter: blur(24px) saturate(180%);
  transform-origin: calc(100% - 24px) 0; animation: popIn .28s cubic-bezier(.2, 1.2, .4, 1);
}
@keyframes popIn { from { opacity: 0; transform: scale(.9) translateY(-8px); } }
.cfg { display: flex; flex-direction: column; gap: 12px; }
#main .cfg { max-width: 400px; width: 100%; margin: 0 auto; }
.cfg label { display: flex; flex-direction: column; gap: 4px; font-size: var(--t-m); color: var(--muted); }
.cfg input, .cfg select { width: 100%; min-height: 32px; padding: 4px 8px; border-radius: 8px; border: 1px solid var(--line); background: var(--bg); color: var(--fg); font-size: var(--t-b); }
.cfg input:focus, .cfg select:focus { outline: 2px solid var(--blue); outline-offset: -1px; }
.ferr { font-size: var(--t-m); color: color-mix(in srgb, var(--red-t) 74%, var(--fg)); }
.actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; margin-top: 4px; }
.actions .del { margin-inline-end: auto; }
.diag-head { font-size: var(--t-m); color: var(--muted); }
.diag ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 12px; }
.diag li { display: flex; align-items: flex-start; gap: 8px; }
.diag li > b { flex: none; width: 16px; text-align: center; color: var(--muted); }
.diag li.ok > b { color: var(--green-t); }
.diag li.slow > b { color: var(--orange-t); }
.diag li.bad > b { color: var(--red-t); }
.diag li > div { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.diag li strong { font-weight: 600; }
.diag li span { font-size: var(--t-m); color: var(--muted); overflow-wrap: anywhere; }

/* 浣熊的动作和表情 */
.cat-head { transform-origin: 50px 46px; animation: catHeadGroove .82s ease-in-out infinite; }
.cat-eye { transform-box: fill-box; transform-origin: center; animation: catBlink 3.8s ease-in-out infinite; }
.cat-desk { transform-origin: 50px 78px; animation: catDeskTap .23s ease-in-out infinite; }
.cat-paw-l { transform-origin: 39px 73px; animation: catPawL .23s cubic-bezier(.34,1.56,.64,1) infinite; }
.cat-paw-r { transform-origin: 61px 73px; animation: catPawR .23s cubic-bezier(.34,1.56,.64,1) infinite .115s; }
.cat-zzz, .cat-sweat, .cat-eye-closed { opacity: 0; }
.mood-warn .cat-sweat { opacity: 1; animation: sweatDrop 1.2s ease-in-out infinite; }
.mood-sleep .cat-head { animation: catSleep 4s ease-in-out infinite; }
.mood-sleep .cat-paw-l, .mood-sleep .cat-paw-r, .mood-sleep .cat-desk { animation: none; }
.mood-sleep .cat-eye-open { opacity: 0; }
.mood-sleep .cat-eye-closed { opacity: 1; }
.mood-sleep .cat-zzz { opacity: 1; animation: zzzFloat 2.4s ease-in-out infinite; }
@keyframes pulseDot { 0%,100%{box-shadow:0 0 0 0 rgba(52,199,89,.42)} 60%{box-shadow:0 0 0 6px rgba(52,199,89,0)} }
@keyframes pulseWarn { 0%,100%{box-shadow:0 0 0 0 rgba(255,141,40,.45)} 60%{box-shadow:0 0 0 6px rgba(255,141,40,0)} }
@keyframes pulseDanger { 0%,100%{box-shadow:0 0 0 0 rgba(255,56,60,.5)} 60%{box-shadow:0 0 0 7px rgba(255,56,60,0)} }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes catRingSpin { to { transform: rotate(360deg); } }
@keyframes catHeadGroove { 0%,100%{transform:translateY(0) rotate(-3.4deg)} 50%{transform:translateY(-4.2px) rotate(3.4deg)} }
@keyframes catSleep { 0%,100%{transform:translateY(1px) rotate(-2deg)} 50%{transform:translateY(2.2px) rotate(1deg)} }
@keyframes catBlink { 0%,44%,50%,100%{transform:scaleY(1)} 47%{transform:scaleY(.08)} }
@keyframes catDeskTap { 0%,100%{transform:translateY(0) rotate(0deg)} 25%{transform:translateY(1px) rotate(-.9deg)} 75%{transform:translateY(1px) rotate(.9deg)} }
@keyframes catPawL { 0%,100%{transform:translateY(0) rotate(0deg) scale(1)} 34%{transform:translateY(-6px) rotate(-16deg) scale(1.12)} 68%{transform:translateY(2.3px) rotate(7deg) scale(1.07,.87)} }
@keyframes catPawR { 0%,100%{transform:translateY(0) rotate(0deg) scale(1)} 34%{transform:translateY(-6px) rotate(16deg) scale(1.12)} 68%{transform:translateY(2.3px) rotate(-7deg) scale(1.07,.87)} }
@keyframes sweatDrop { 0%,100%{transform:translateY(0);opacity:.95} 70%{transform:translateY(3.5px);opacity:.35} }
@keyframes zzzFloat { 0%{transform:translate(0,2px) scale(.85);opacity:0} 40%{opacity:1} 100%{transform:translate(5px,-6px) scale(1.06);opacity:0} }
/* 系统里关了透明效果或要求高对比度时，玻璃变成实色 */
@media (prefers-reduced-transparency: reduce), (prefers-contrast: more) {
  .tools, html.lens .tools, .pop { background: var(--card); backdrop-filter: none; box-shadow: 0 0 0 1px var(--line), var(--lift); }
  .hd::before, .brand::before { background: var(--bg); backdrop-filter: none; }
}
@media (prefers-reduced-motion: reduce) { *, *::before { animation: none !important; transition: none !important; } }
`
