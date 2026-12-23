// 首页加载动画（用户要求，2026-12-23）：打开首页时，小浣熊在屏幕中间敲键盘，把「rako.im」循环敲出来；
// 内容准备好后缩到左上角、变成黑白 Logo，页面同时淡入。由 tools/brand_frontend.py 写进 <head>，assets/splash.html 调用 start / leave。
// 只在整页打开首页时播；其他页面、站内切换、系统设了减少动态效果时不播。
// 真正的 Logo 一直在原处，播放时只是透明；动画层不接收点击，出任何意外都会撤掉并显示原 Logo。
(() => {
  if (window.__rakoIntro) return;
  const root = document.documentElement, HOME = /^\/(home\/?)?$/;
  const WORD = "__LOGO_WIDE__"; // 写进入口页时换成 logo-wide.svg 的 data URI：加载时页面里还没有 Logo 图片
  const off = { start() {}, leave: (show) => show() };
  window.__rakoIntro = off;
  if (!HOME.test(location.pathname) || !Element.prototype.animate || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const css = document.createElement("style");
  css.textContent = `html[data-logo-intro] [data-testid="stHeaderLogo"] { opacity: 0; }
    .rako-intro { position: fixed; z-index: 999992; pointer-events: none; transform-origin: 0 0; }
    .rako-intro > * { position: absolute; left: 0; top: 0; width: 100%; height: 100%; overflow: visible; }
    html[data-theme="dark"] .rako-intro > img { filter: invert(1) hue-rotate(180deg); }
    .rako-intro .lid { transform-box: fill-box; transform-origin: 50% 0; transform: scaleY(0); }
    .rako-intro .tile { transform-box: fill-box; transform-origin: 50% 50%; }`;
  document.head.append(css);
  root.setAttribute("data-logo-intro", "");
  const POP = 520, WAIT = 620, KEY = 170, HOLD = 1200, BACK = 60, REST = 260, SHIFT = 46; // 出场、开始敲、每个字、敲完停留、每个字退格、重来前停顿（毫秒）；敲字时字往右让的距离
  let box = null, done = false, born = 0, loops = [], n = 0, edge, at = null;
  const $ = (s) => box.querySelector(s), $$ = (s) => [...box.querySelectorAll(s)];
  const run = (el, frames, delay, duration, easing = "ease", more) => el.animate(frames, { delay, duration, easing, fill: "both", ...more });
  const clip = (i) => `inset(-20% ${(100 - ((i === n ? 960 : edge(i)) - 32) / 9.28).toFixed(2)}% -20% ${(((340 - 32) / 928) * 100).toFixed(2)}%)`;
  const caretAt = (i) => `translateX(${(edge(i) + SHIFT + 8).toFixed(1)}px)`;
  const SEATED = "translate(42px,-29.7px) scale(.3026)"; // 头缩进蓝底里
  const slid = `translateX(${(SHIFT / 9.28).toFixed(3)}%)`;

  function finish() {
    if (done) return;
    done = true;
    root.removeAttribute("data-logo-intro");
    removeEventListener("rako-theme", finish);
    removeEventListener("resize", center);
    // 等原 Logo 画出来再撤动画层，交接时不闪
    requestAnimationFrame(() => requestAnimationFrame(() => { if (box) box.remove(); css.remove(); }));
  }

  // 坐标沿用 logo-wide.svg 的 viewBox（32 54 928 212），这样收尾时与原 Logo 重合。整幅画面（蓝底 + 字）约 974×330，摆在窗口正中
  function center() {
    if (done || !box) return;
    if (at) return finish(); // 正在缩回去时窗口变了：直接换成原 Logo
    const u = Math.min(400, innerWidth * 0.72) / 974;
    Object.assign(box.style, { left: innerWidth / 2 - 487 * u + "px", top: innerHeight / 2 - 106 * u + "px", width: 928 * u + "px", height: 212 * u + "px" });
  }

  function start() {
    box = document.createElement("div");
    box.className = "rako-intro";
    box.setAttribute("role", "status");
    box.setAttribute("aria-label", "正在加载");
    box.innerHTML = `<svg viewBox="32 54 928 212" fill="none">
      <defs><linearGradient id="rakoTile" x1="72" y1="-5" x2="322" y2="325" gradientUnits="userSpaceOnUse"><stop stop-color="#3cd3fe"/><stop offset="1" stop-color="#0088ff"/></linearGradient></defs>
      <text x="348" y="216" visibility="hidden" font-family="'Inter', 'Plus Jakarta Sans', 'SF Pro Display', 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif" font-size="168" letter-spacing="-4"><tspan font-weight="800">rako</tspan><tspan font-weight="500">.im</tspan></text>
      <g class="pop">
        <rect class="tile" x="32" y="-5" width="330" height="330" rx="82" fill="url(#rakoTile)"/>
        <g class="head"><g class="nod">
          <path class="face" fill="#fff" d="M512 290C470 290 425 298 390 308C335 262 270 215 200 212C170 215 158 235 155 255C142 325 165 395 200 450C175 490 150 540 138 597C200 700 300 775 400 805C440 825 480 832 512 832C544 832 584 825 624 805C724 775 824 700 886 597C874 540 849 490 824 450C859 395 882 325 869 255C866 235 854 215 824 212C754 215 689 262 634 308C599 298 554 290 512 290Z"/>
          <g class="ink" fill="currentColor"><path fill-rule="evenodd" d="M383.8 323.6C318.6 346.5 259.7 389.2 221.7 447.3C188.2 389.2 162.9 318.9 178.8 252.0C181.2 246.3 184.4 240.9 189.5 237.3C193 234.5 197.3 233.3 201.5 232.1C271.2 234.9 333.1 279 383.8 323.6ZM640.2 323.6C690.9 279 752.8 234.9 822.5 232.1C826.7 233.3 831 234.5 834.5 237.3C839.6 240.9 842.8 246.3 845.2 252.0C861.1 318.9 835.8 389.2 802.3 447.3C764.3 389.2 705.4 346.5 640.2 323.6ZM477.1 599.9C420.4 618.2 348.1 664.2 361.8 733.0C364 741 366.5 749.1 371.2 756.0C375 763.6 382.5 770.4 386.4 776.9C294.9 744.6 215.6 679.1 164.6 597.0C220.4 512.2 362.7 399.5 454.2 495.0C464.2 510.1 470.3 527.4 473.8 545.0C477.3 563 479.3 581.7 477.1 599.9ZM356.5 515.0C382.9 513.3 416.3 528.1 419.9 557.0C420.5 571.2 406.2 580 393.5 581.0C367.1 582.6 335.2 567.1 330.5 539.0C329.8 524.8 343.9 516.2 356.5 515.0ZM546.9 599.9C544.7 581.7 546.7 563 550.2 545.0C553.7 527.4 559.8 510.1 569.8 495.0C661.3 399.5 803.6 512.2 859.4 597.0C808.4 679.1 729.1 744.6 637.6 776.9C641.5 770.4 649 763.6 652.8 756.0C657.5 749.1 660 741 662.2 733.0C675.9 664.2 603.6 618.2 546.9 599.9ZM667.5 515.0C680.1 516.2 694.2 524.8 693.5 539.0C688.8 567.1 656.9 582.6 630.5 581.0C617.8 580 603.5 571.2 604.1 557.0C607.7 528.1 641.1 513.3 667.5 515.0ZM510.5 695.0C532.3 696.7 559.7 696.1 573.7 716.0C575.4 719.5 575.6 723.3 576.5 727.0C571.1 756.3 547 784.4 517.5 791.0C499.1 793.2 481.8 782.6 470.5 769.0C459.5 757.4 449.1 743.4 447.5 727.0C450.9 697.3 487.8 697.2 510.5 695.0Z"/>
            <g class="lids" stroke="currentColor" stroke-width="6"><path class="lid" d="M356.5 515.0C382.9 513.3 416.3 528.1 419.9 557.0C420.5 571.2 406.2 580 393.5 581.0C367.1 582.6 335.2 567.1 330.5 539.0C329.8 524.8 343.9 516.2 356.5 515.0Z"/><path class="lid" d="M667.5 515.0C680.1 516.2 694.2 524.8 693.5 539.0C688.8 567.1 656.9 582.6 630.5 581.0C617.8 580 603.5 571.2 604.1 557.0C607.7 528.1 641.1 513.3 667.5 515.0Z"/></g></g>
        </g></g>
        <g class="kit">
          <g transform="translate(3 -36) scale(3.88)"><path d="M20 85h60l-6-15H26Z" fill="#33435a" stroke="#1c2838" stroke-width="1.6" stroke-linejoin="round"/><path d="M31 75h38M29 79.5h42" stroke="#7fd8ff" stroke-width="1.5" stroke-dasharray="4 2.5" stroke-linecap="round"/></g>
          <ellipse class="paw" cx="154" cy="247" rx="23" ry="17" fill="#000" stroke="#fff" stroke-width="6.2"/><ellipse class="paw" cx="240" cy="247" rx="23" ry="17" fill="#000" stroke="#fff" stroke-width="6.2"/>
        </g>
      </g>
      <rect class="caret" x="0" y="84" width="11" height="146" rx="5.5" fill="#0a84ff"/>
    </svg><img alt="">`;
    $("img").src = WORD;
    document.body.append(box);
    center();
    addEventListener("resize", center);
    const text = $("text");
    n = text.getNumberOfChars();
    const ends = [...Array(n)].map((_, i) => text.getEndPositionOfChar(i).x);
    edge = (i) => (i ? ends[i - 1] : 340); // 敲出 i 个字后的右边界
    born = performance.now();
    $(".pop").style.transformOrigin = "197px 160px";
    $(".nod").style.transformOrigin = "512px 560px";
    run($(".pop"), [{ transform: "scale(.4)", opacity: 0 }, { opacity: 1, offset: 0.4 }, { transform: "none", opacity: 1 }], 0, POP, "cubic-bezier(.34,1.56,.64,1)");
    run($(".caret"), [{ opacity: 0 }, { opacity: 1 }], 420, 120);
    $("img").style.transform = slid;
    $(".head").style.transform = SEATED;
    $(".ink").style.color = "#000"; // 深色下脸上的黑斑也是黑的，缩回时才变白

    // 一轮：逐字敲出来 → 停留、眨眼 → 退格 → 重来
    const total = n * KEY + HOLD + n * BACK + REST, word = [], caret = [], paws = [[{ transform: "none", offset: 0 }], [{ transform: "none", offset: 0 }]];
    const step = (i, t) => {
      word.push({ clipPath: clip(i), offset: t / total, easing: "steps(1, end)" });
      caret.push({ transform: caretAt(i), offset: t / total, easing: "steps(1, end)" });
    };
    step(0, 0);
    for (let i = 1; i <= n; i++) {
      step(i, i * KEY - KEY * 0.6);
      const hit = (i - 1) * KEY, paw = paws[i % 2];
      paw.push({ transform: "none", offset: hit / total }, { transform: "translateY(-24px)", offset: (hit + 50) / total }, { transform: "translateY(3px)", offset: (hit + 110) / total }, { transform: "none", offset: (hit + 150) / total });
    }
    for (let i = n - 1; i >= 0; i--) step(i, n * KEY + HOLD + (n - i) * BACK);
    step(0, total);
    const loop = (el, frames, more) => loops.push(run(el, frames, WAIT, total, "linear", { iterations: Infinity, ...more }));
    loop($("img"), word);
    loop($(".caret"), caret, { composite: "add" });
    $$(".paw").forEach((el, i) => loop(el, [...paws[i], { transform: "none", offset: 1 }]));
    const blink = (n * KEY + HOLD * 0.45) / total, shut = 120 / total;
    for (const lid of $$(".lid")) {
      loop(lid, [{ transform: "scaleY(0)", visibility: "hidden", offset: 0 }, { transform: "scaleY(0)", visibility: "visible", offset: blink }, { transform: "scaleY(1.05)", offset: blink + shut }, { transform: "scaleY(0)", visibility: "visible", offset: blink + shut * 2 }, { transform: "scaleY(0)", visibility: "hidden", offset: blink + shut * 2 + 0.001 }, { transform: "scaleY(0)", visibility: "hidden", offset: 1 }]);
    }
    loops.push($(".nod").animate([{ transform: "rotate(-3deg)" }, { transform: "translateY(-22px) rotate(3deg)" }], { duration: 340, iterations: Infinity, direction: "alternate", easing: "ease-in-out" }));
  }

  // 现在敲到第几个字
  function typed() {
    const t = performance.now() - born - WAIT, total = n * KEY + HOLD + n * BACK + REST;
    if (t < 0) return 0;
    const x = t % total;
    if (x < n * KEY + HOLD) return Math.min(n, Math.floor((x + KEY * 0.6) / KEY));
    return Math.max(0, n - Math.floor((x - n * KEY - HOLD) / BACK));
  }

  // 页面准备好了：把剩下的字快速敲完，再缩到左上角。show()：放出页面内容
  function leave(show) {
    if (done || !box) { show(); return finish(); }
    addEventListener("rako-theme", finish); // 播放中切换深浅：直接换成原 Logo
    const from = typed(), QUICK = 45, left = (n - from) * QUICK, nod = getComputedStyle($(".nod")).transform;
    loops.forEach((a) => a.cancel());
    const word = [], caret = [];
    for (let i = from; i <= n; i++) {
      const offset = left ? (i - from) / (n - from) : 0;
      word.push({ clipPath: clip(i), offset, easing: "steps(1, end)" });
      caret.push({ transform: caretAt(i), offset, easing: "steps(1, end)" });
    }
    if (!left) { word.push({ ...word[0], offset: 1 }); caret.push({ ...caret[0], offset: 1 }); }
    run($("img"), word, 0, left || 1, "linear");
    run($(".caret"), caret, 0, left || 1, "linear", { composite: "add" });
    $(".nod").animate([{ transform: nod }, { transform: "none" }], { duration: 220, easing: "ease-out" });

    // 等 Logo 停稳（样式加载完它还会挪一次位置）；--edge 来自 layout.css，没有它说明布局还没生效。最多等 1 秒
    const asked = performance.now();
    let last = "", still = 0;
    (function wait() {
      if (done) return show();
      const logo = document.querySelector('[data-testid="stHeaderLogo"]'), r = logo && logo.complete && logo.getBoundingClientRect(), spent = performance.now() - asked;
      const key = r && r.width && getComputedStyle(root).getPropertyValue("--edge") ? [r.left, r.top, r.width].join() : "";
      still = key && key === last ? still + 1 : 0;
      last = key;
      if (spent < 1000 && (still < 6 || spent < left + 80)) return requestAnimationFrame(wait);
      show();
      if (!key || !HOME.test(location.pathname)) return finish(); // 没有 Logo 可去（出错页等）
      try { dock(r); } catch (e) { finish(); }
    })();
  }

  // 跳回页头（用户嫌匀速缩回太呆板）：下蹲蓄力 → 先往上窜再往左扑，字被拖在后面 → 落地压扁、字撞上来弹一下 → 眨眼
  function dock(r) {
    at = r;
    const b = box.getBoundingClientRect(), ink = root.dataset.theme === "dark" ? "#fff" : "#000", T = 1250, UP = 0.15, FLIP = 0.4, LAND = 0.62; // UP 起跳、FLIP 翻身、LAND 落地（占全程的比例）
    const dx = r.left - b.left, dy = r.top - b.top, k = r.width / b.width, IO = "cubic-bezier(.45,0,.55,1)", OUT = "cubic-bezier(.2,.7,.3,1)";
    const go = (el, frames, more) => {
      const a = run(el, frames, 0, T, "linear", more);
      a.persist(); // 几段位移叠在同一个元素上，不加这句播完会被浏览器清掉前几段，最后一两帧闪回屏幕中间
      return a;
    };
    box.setAttribute("aria-hidden", "true");
    run($(".caret"), [{ opacity: 1 }, { opacity: 0 }], 0, 120);
    // 键盘被蹬掉，蓝底在起跳后留在身后散开
    run($(".kit"), [{ transform: "none", opacity: 1 }, { transform: "translateY(12px)", opacity: 1, offset: 0.4 }, { transform: "translateY(120px) rotate(8deg)", opacity: 0 }], 0, 420, "ease-in");
    run($(".tile"), [{ transform: "none", opacity: 1 }, { transform: "scale(1.06,.94)", opacity: 1, offset: 0.42 }, { transform: "scale(.5)", opacity: 0 }], 0, 440, "ease-in-out");
    // 半空翻个身，最窄的一瞬间换成黑白 Logo 的颜色；慢慢过渡的话，深色下中途会糊成一团灰
    run($(".face"), [{ opacity: 1 }, { opacity: 0 }], T * FLIP, 1);
    run($(".ink"), [{ color: "#000" }, { color: ink }], T * FLIP, 1);
    // 横竖分开走，路线才是弧线：竖向先到，横向后到并冲过头一点再弹回
    go(box, [{ transform: "translateY(0)", easing: IO }, { transform: "translateY(14px)", offset: UP, easing: "cubic-bezier(.15,.6,.3,1)" }, { transform: `translateY(${dy.toFixed(2)}px)`, offset: LAND }, { transform: `translateY(${dy.toFixed(2)}px)` }]);
    go(box, [{ transform: "translateX(0)", easing: IO }, { transform: "translateX(10px)", offset: UP, easing: "cubic-bezier(.55,0,.5,1)" }, { transform: `translateX(${(dx - 5).toFixed(2)}px)`, offset: LAND, easing: OUT }, { transform: `translateX(${(dx + 2).toFixed(2)}px)`, offset: 0.76, easing: IO }, { transform: `translateX(${dx.toFixed(2)}px)`, offset: 0.9 }, { transform: `translateX(${dx.toFixed(2)}px)` }], { composite: "add" });
    go(box, [{ transform: "scale(1)", easing: IO }, { transform: "scale(1.03)", offset: UP, easing: "cubic-bezier(.4,0,.3,1)" }, { transform: `scale(${k.toFixed(5)})`, offset: LAND }, { transform: `scale(${k.toFixed(5)})` }], { composite: "add" }).finished.then(finish, finish);
    // 小浣熊：下蹲压扁 → 拉长、侧身 → 落地压扁 → 弹两下站稳
    go($(".head"), [{ transform: SEATED, offset: 0 }, { transform: SEATED, offset: UP, easing: IO }, { transform: "translate(-18.9px,-23.1px) scale(.358)", offset: LAND }, { transform: "translate(-18.9px,-23.1px) scale(.358)" }]);
    $(".nod").style.transformOrigin = "512px 805px";
    go($(".nod"), [
      { transform: "rotate(0deg) scale(1,1)", easing: IO },
      { transform: "rotate(4deg) scale(1.1,.84)", offset: UP, easing: OUT },
      { transform: "rotate(-16deg) scale(.92,1.12)", offset: 0.32, easing: "ease-in" },
      { transform: "rotate(-14deg) scale(.03,1.12)", offset: FLIP, easing: "ease-out" },
      { transform: "rotate(-13deg) scale(.95,1.1)", offset: 0.48, easing: IO },
      { transform: "rotate(-10deg) scale(.96,1.06)", offset: 0.54, easing: IO },
      { transform: "rotate(5deg) scale(1.12,.82)", offset: 0.66, easing: OUT },
      { transform: "rotate(-4deg) scale(.95,1.07)", offset: 0.77, easing: IO },
      { transform: "rotate(1.5deg) scale(1.02,.98)", offset: 0.87, easing: IO },
      { transform: "rotate(0deg) scale(1,1)", offset: 0.95 },
      { transform: "rotate(0deg) scale(1,1)" }]);
    // 字：慢半拍跟上，斜着被拖走，落地时撞上来再弹开
    const word = (x, skew, offset, easing) => ({ transform: `translateX(${x}%) skewX(${skew}deg)`, offset, easing });
    go($("img"), [word(SHIFT / 9.28, 0, 0, IO), word(SHIFT / 9.28 - 1, 3, UP, OUT), word(12, -14, 0.4, IO), word(9, -9, 0.58, "cubic-bezier(.5,0,.8,.6)"), word(-2.2, 7, 0.69, OUT), word(1.6, -3, 0.8, IO), word(0, 0, 0.92, "linear"), word(0, 0, 1, "linear")]);
    for (const lid of $$(".lid")) run(lid, [{ transform: "scaleY(0)", visibility: "visible" }, { transform: "scaleY(1.05)", offset: 0.5 }, { transform: "scaleY(0)", visibility: "visible" }], T * 0.76, 200, "ease-in-out", { fill: "none" });
    setTimeout(finish, T + 2000); // 保底：动画被浏览器挂起也不会一直盖着
  }

  const safe = (fn) => (show) => { try { fn(show); } catch (e) { if (show) show(); finish(); } };
  window.__rakoIntro = { start: safe(start), leave: safe(leave) };
})();
