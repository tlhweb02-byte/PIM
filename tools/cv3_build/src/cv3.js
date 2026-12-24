
  // ---- 第三版：五列页面 ----
  // 五列页面比卡片宽。电脑端跟着页面滚动从左走到右；页面停着时可以自己横向滑，再滚动时从当前位置接着走
  const pans = $$("[data-pan]").map((el) => ({ el, t: -1, v: 0 }));
  pans.forEach((p) => near.observe(p.el));
  function pan(p) {
    if (calm || W <= 820 || !p.el._near) return;
    const r = p.el.getBoundingClientRect(), max = p.el.scrollWidth - p.el.clientWidth, t = clamp((H * .82 - r.top) / (H * .78), 0, 1);
    if (max < 4 || (t === p.t && p.idle)) return;
    if (p.idle) p.v = p.el.scrollLeft / max;
    p.t = t; p.v += (t - p.v) * .12; p.idle = Math.abs(t - p.v) < .001; if (p.idle) p.v = t;
    p.el.scrollLeft = max * p.v;
  }
  // 从下往上展开的图在展开前是裁掉的，浏览器觉得看不见，等动画开始才去取，网速慢时就对着空框播。版块离屏幕还有一屏半时先取好（和浏览器自带懒加载的距离差不多）
  const soon = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { soon.unobserve(e.target); $$("img[loading=lazy]", e.target).forEach((i) => { i.loading = "eager"; }); } }), { rootMargin: "150% 0px" });
  $$(".g-sec,.nk-guide,.nk-nodes,.nk-floors,.data,.ai-plug,.bye").forEach((el) => soon.observe(el));
  // 手机：新版会员页横滑说明时，上面对应的那台样机滚到那一段
  $$(".hots").forEach((row) => row.addEventListener("scroll", () => {
    if (W > 820) return;
    const k = [...row.children], x = row.scrollLeft, max = row.scrollWidth - row.clientWidth, d = (b) => Math.abs(b.offsetLeft - k[0].offsetLeft - x);
    const h = max > 0 && x >= max - 2 ? k[k.length - 1] : k.reduce((a, b) => (d(b) < d(a) ? b : a));
    held = Date.now(); if (h.classList.contains("on")) return;
    hots.forEach((b) => b.classList.toggle("on", b === h)); move(+h.dataset.hot, +h.dataset.at);
  }, { passive: true }));
