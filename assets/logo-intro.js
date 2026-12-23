// 首页 Logo 开场：小浣熊敲键盘把「rako.im」一个字母一个字母敲出来，再缩回原位变成黑白 Logo（用户要求，2026-12-23）。
// 由 tools/brand_frontend.py 写进 <head>。每次打开首页播一次（约 3.6 秒）；其他页面、站内切换、系统设了减少动态效果时不播。
// 真正的 Logo 一直在原处、照常能点，播放时只是透明；动画层盖在上面不接收点击，出任何意外都会撤掉并显示原 Logo。
(() => {
  if (window.__rakoIntro) return;
  window.__rakoIntro = true;
  const root = document.documentElement, HOME = /^\/(home\/?)?$/;
  if (!HOME.test(location.pathname) || !Element.prototype.animate || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const css = document.createElement("style");
  css.textContent = `html[data-logo-intro] [data-testid="stHeaderLogo"] { opacity: 0; }
    .rako-intro { position: fixed; z-index: 999992; pointer-events: none; transform-origin: 0 0; }
    .rako-intro > * { position: absolute; left: 0; top: 0; width: 100%; height: 100%; overflow: visible; }
    html[data-theme="dark"] .rako-intro > img { filter: invert(1) hue-rotate(180deg); }
    .rako-intro .lid { transform-box: fill-box; transform-origin: 50% 0; }
    .rako-intro .tile { transform-box: fill-box; transform-origin: 50% 50%; }`;
  document.head.append(css);
  root.setAttribute("data-logo-intro", "");
  let box = null, logo = null, done = false;
  function finish() {
    if (done) return;
    done = true;
    root.removeAttribute("data-logo-intro");
    removeEventListener("rako-theme", finish);
    // 等原 Logo 画出来再撤动画层，交接时不闪
    requestAnimationFrame(() => requestAnimationFrame(() => { if (box) box.remove(); css.remove(); }));
  }
  addEventListener("rako-theme", finish); // 播放中切换深浅：直接换成原 Logo
  // Streamlit 连上服务器后 Logo 才出现，样式加载完还会挪一次位置：等它停稳再开始
  const born = performance.now();
  const room = (at) => Math.min(innerWidth, ...[...document.querySelectorAll('header :is([data-testid="stTopNavLink"], [data-testid="stTopNavSection"], [data-testid="stExpandSidebarButton"])')]
    .map((e) => e.getBoundingClientRect()).filter((r) => r.width && r.left > at.left).map((r) => r.left)) - at.left - 16; // Logo 右边到导航的空位
  let last = "", still = 0;
  (function wait() {
    if (done) return;
    if (!HOME.test(location.pathname) || performance.now() - born > 40000) return finish();
    logo = document.querySelector('[data-testid="stHeaderLogo"]');
    const r = logo && logo.complete && logo.getBoundingClientRect(), late = performance.now() - born > 20000;
    // --edge 来自 layout.css：没有它说明布局还没生效，导航还挤在 Logo 旁边
    const ready = r && r.width && (late || getComputedStyle(root).getPropertyValue("--edge")), key = ready ? [r.left, r.top, r.width, room(r)].join() : "";
    still = key && key === last && !document.hidden ? still + 1 : 0;
    last = key;
    if (still < 15 || root.dataset.splash === "on") return requestAnimationFrame(wait); // 首页还藏着时（splash.html）只量位置，不单独先播
    try { play(); } catch (e) { finish(); }
  })();

  function play() {
    // 坐标沿用 logo-wide.svg 的 viewBox（32 54 928 212），这样收尾时与原 Logo 逐像素重合
    const dark = root.dataset.theme === "dark", ink = dark ? "#fff" : "#000";
    box = document.createElement("div");
    box.className = "rako-intro";
    box.setAttribute("aria-hidden", "true");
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
    const $ = (s) => box.querySelector(s), $$ = (s) => [...box.querySelectorAll(s)], word = $("img"), svg = $("svg");
    word.src = logo.src; // 字用原 Logo 图片裁切显示，字体与原来完全一样
    document.body.append(box);

    // 播放时整体放大，右边放不下（导航挨得近）就少放大一些
    const at = logo.getBoundingClientRect(), u = at.width / 928;
    const S = Math.max(1, Math.min(1.7, room(at) / (1010 * u)));
    const down = Math.max((at.height - at.height * S) / 2, 8 - at.top + 59 * u * S); // 顶边离窗口至少 8px
    const place = () => {
      if (done) return;
      const r = logo.isConnected ? logo.getBoundingClientRect() : null;
      if (!r || !r.width || !HOME.test(location.pathname)) return finish();
      Object.assign(box.style, { left: r.left + "px", top: r.top + "px", width: r.width + "px", height: r.height + "px" });
      requestAnimationFrame(place);
    };
    place();

    const text = $("text"), n = text.getNumberOfChars(), SHIFT = 46;
    const edge = (i) => (i ? text.getEndPositionOfChar(i - 1).x : 340); // 敲出 i 个字后的右边界
    const TYPE = 750, KEY = 170, OUT = TYPE + n * KEY + 380, MOVE = 850, END = OUT + MOVE;
    const SPRING = "cubic-bezier(.34,1.56,.64,1)", GLIDE = "cubic-bezier(.65,0,.15,1)";
    const run = (el, frames, delay, duration, easing = "ease", more) => el.animate(frames, { delay, duration, easing, fill: "both", ...more });

    // 出场
    $(".pop").style.transformOrigin = "197px 160px";
    run($(".pop"), [{ transform: "scale(.4)", opacity: 0 }, { opacity: 1, offset: 0.4 }, { transform: "none", opacity: 1 }], 0, 520, SPRING);
    // 敲字：每个字一下，左右爪轮流
    const jump = (i) => [{ transform: "none" }, { transform: "translateY(-24px)", offset: 0.45 }, { transform: "translateY(3px)", offset: 0.8 }, { transform: "none" }];
    const clip = (i) => `inset(-20% ${(100 - ((i === n ? 960 : edge(i)) - 32) / 9.28).toFixed(2)}% -20% ${(((340 - 32) / 928) * 100).toFixed(2)}%)`;
    const total = n * KEY, step = [], caret = [];
    for (let i = 0; i <= n; i++) {
      step.push({ clipPath: clip(i), offset: i / n, easing: "steps(1, end)" });
      caret.push({ transform: `translateX(${(edge(i) + SHIFT + 8).toFixed(1)}px)`, offset: i / n, easing: "steps(1, end)" });
      if (i < n) $$(".paw")[i % 2].animate(jump(), { delay: TYPE + i * KEY - 20, duration: KEY + 60, easing: "ease-out" });
    }
    run(word, step, TYPE + KEY * 0.4, total, "linear");
    run($(".caret"), caret, TYPE + KEY * 0.4, total, "linear", { composite: "add" });
    run($(".caret"), [{ opacity: 0 }, { opacity: 1 }], 420, 120);
    $(".caret").animate([{ opacity: 1 }, { opacity: 0 }], { delay: OUT - 60, duration: 160, fill: "forwards" });
    // 点头、眨眼
    $(".nod").style.transformOrigin = "512px 560px";
    $(".nod").animate([{ transform: "rotate(-3deg)" }, { transform: "translateY(-22px) rotate(3deg)" }], { duration: 340, iterations: Math.ceil((OUT - 100) / 680) * 2, direction: "alternate", easing: "ease-in-out" });
    for (const lid of $$(".lid")) {
      run(lid, [{ transform: "scaleY(0)", visibility: "hidden" }, { transform: "scaleY(0)", visibility: "visible", offset: 0.01 }, { transform: "scaleY(1.05)", offset: 0.5 }, { transform: "scaleY(0)", visibility: "visible", offset: 0.99 }, { transform: "scaleY(0)", visibility: "hidden" }], OUT - 330, 240, "ease-in-out");
    }
    // 收尾：键盘和蓝底退场，脸的白底淡掉，整体缩回 Logo 原来的位置
    run($(".kit"), [{ transform: "none", opacity: 1 }, { transform: "translateY(70px)", opacity: 0 }], OUT, 320, "cubic-bezier(.5,0,.9,.4)");
    run($(".tile"), [{ transform: "none", opacity: 1 }, { transform: "scale(.72)", opacity: 0 }], OUT + 80, 480, "ease-in-out");
    run($(".face"), [{ opacity: 1 }, { opacity: 0 }], OUT + 200, 420, "ease-in-out");
    run($(".ink"), [{ color: "#000" }, { color: ink }], OUT + 200, 420, "ease-in-out");
    run($(".head"), [{ transform: "translate(42px,-29.7px) scale(.3026)" }, { transform: "translate(-18.9px,-23.1px) scale(.358)" }], OUT, MOVE, GLIDE);
    run(word, [{ transform: `translateX(${(SHIFT / 9.28).toFixed(3)}%)` }, { transform: "none" }], OUT, MOVE, GLIDE);
    run(box, [{ transform: `translateY(${down.toFixed(2)}px) scale(${S.toFixed(4)})` }, { transform: "none" }], OUT, MOVE, GLIDE).finished.then(finish, finish);
    setTimeout(finish, END + 3000); // 保底：动画被浏览器挂起也不会一直盖着
  }
})();
