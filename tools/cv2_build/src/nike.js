
  // ---- Nike 章节：跟着滚动推进的场景 ----
  // data-scene：plug 四款插件、flow 工作台六步在 AI 章节；cover 封面刻度；phase 三个阶段；nodes 节点时间轴；show 四台手机；floors 楼层拆解。
  // 电脑端 phase / show / floors 钉在屏幕上（.nk-stage 是 sticky），手机上是普通排版，只有时间轴和手机内滚动还在动
  const acts = $$("[data-scene]").map((el) => {
    const stage = $(".nk-stage", el) || el, set = $$("[data-k]", el);
    return { el, kind: el.dataset.scene, stage, set, n: new Set(set.map((x) => x.dataset.k)).size, i: -1, v: -1, rulers: el.matches(".nk-ruler") ? [el] : $$(".nk-ruler", el), row: $(".nk-row", el), days: $(".nk-days", el), scr: $$(".nks", el) };
  });
  acts.forEach((s) => { near.observe(s.el); s.set.forEach((x) => { const b = x.matches("li") && $("button", x); if (b) b.addEventListener("click", () => seek(s, +x.dataset.k)); }); });
  const point = (s, k) => s.rulers.forEach((r) => r.style.setProperty("--pt", k.toFixed(4)));
  const turn = (s, i) => {
    if (i === s.i) return; s.i = i;
    s.set.forEach((x) => { const k = +x.dataset.k; x.classList.toggle("on", k === i); x.classList.toggle("past", k < i); });
    if (s.kind === "floors") lift(s);
  };
  // 手机里的长页滚到这一层，红框圈住它，旁边的指针对准它的中线
  const lift = (s) => {
    const li = s.set[Math.max(0, s.i)], scr = s.scr[0]; if (!li || !scr || !scr.clientWidth) return;
    const k = scr.clientWidth / 750, y = li.dataset.y * k, h = li.dataset.h * k, sh = scr.clientHeight, all = 4679 * k;
    const ty = clamp(y + h / 2 - sh * .5, 0, all - sh), dev = s.stage.style;
    dev.setProperty("--ty", ty.toFixed(1)); dev.setProperty("--sy", (y - ty).toFixed(1)); dev.setProperty("--sh", h.toFixed(1));
  };
  addEventListener("resize", () => acts.forEach((s) => { if (s.kind === "floors") lift(s); s.v = -1; }));
  // 点目录：滚到这一步的正中
  const stepY = (s, k) => { const sh = s.stage.offsetHeight; return s.el.getBoundingClientRect().top + scrollY - Math.min(0, H - sh) + (s.el.offsetHeight - sh) * (k + .5) / s.n; };
  // 链接指向钉住场景里的某一步（比如 #ai-p2）时，落点按这一步算；其余元素返回 undefined，照常取自身位置
  const stepTop = (el) => { const s = W > 820 && acts.find((x) => x.stage !== x.el && x.stage !== el && x.stage.contains(el)); return s ? stepY(s, +el.dataset.k) : undefined; };
  const seek = (s, k) => {
    if (W <= 820) return;
    const to = stepY(s, k);
    const me = ++trip, from = scrollY, t0 = t0trip = performance.now(); if (calm) return jump(to);
    lock = cur;
    const step = (now) => { if (me !== trip) return; const q = clamp((now - t0) / 520, 0, 1); jump(from + (to - from) * glide(q)); if (q < 1) requestAnimationFrame(step); else lock = -1; };
    requestAnimationFrame(step);
  };
  function act(s) {
    if (!s.el._near) return;
    const small = W <= 820, r = (s.kind === "cover" ? s.el.closest(".chapter") : s.el).getBoundingClientRect();
    if (s.kind === "cover") { const k = clamp(1 - r.top / (H * .9), 0, 1); if (k !== s.v) { s.v = k; point(s, .5 * glide(k)); } return; }
    let t;
    if (s.kind === "nodes") {
      const row = s.row, b = row.getBoundingClientRect();
      if (small) { const max = row.scrollWidth - row.clientWidth; t = max > 2 ? row.scrollLeft / max : 0; }
      else t = clamp((H * .88 - b.top) / (H * .58), 0, 1);
    } else {
      const sh = s.stage.offsetHeight, run = r.height - sh;
      t = !small && run > 10 ? clamp((Math.min(0, H - sh) - r.top) / run, 0, 1) : clamp((H * .7 - r.top) / r.height, 0, 1);
    }
    const e = clamp((H - r.top) / H, 0, 1);
    // 钉住的场景不再往上走，靠近屏幕底边的文字等不到「进入视口」的通知，露出大半时一起显示
    if (!small && !s.shown && s.stage !== s.el && e > .6) { s.shown = 1; $$(".rv,.clip", s.stage).forEach((x) => x.classList.add("in")); }
    if (s.v < 0 || calm) s.v = t; else { s.v += (t - s.v) * .16; if (Math.abs(t - s.v) < .0004) s.v = t; } // 稍微滞后，滚轮一格一格时也是连续的
    if (s.v === s.last && e === s.e && W === s.w) return;
    s.last = s.v; s.e = e; s.w = W; const p = s.v;
    if (s.kind === "plug" || s.kind === "flow") {
      if (!small) { turn(s, Math.min(s.n - 1, Math.floor(p * s.n))); s.set.forEach((x) => { if (x.matches("li")) x.style.setProperty("--q", clamp(p * s.n - x.dataset.k, 0, 1).toFixed(3)); }); }
      if (s.kind === "plug") demo(s, small, e);
    } else if (s.kind === "phase") {
      const i = small ? s.n - 1 : Math.min(s.n - 1, Math.floor(p * s.n)); turn(s, i); point(s, .3 + .2 * p);
      s.set.forEach((x) => { if (x.matches("li")) x.style.setProperty("--q", clamp(p * s.n - x.dataset.k, 0, 1).toFixed(3)); });
    } else if (s.kind === "nodes") {
      // 手机上左右滑卡片时，指针跟着走到对应的那一档；电脑上按滚动从 10.7 走到 10.29
      const mid = (x) => (+x.dataset.a + +x.dataset.b) / 2, q = p * (s.n - 1), a = Math.min(s.n - 2, Math.floor(q));
      const day = small ? mid(s.set[a]) + (mid(s.set[a + 1]) - mid(s.set[a])) * (q - a) : 7.833 + (29.9 - 7.833) * p;
      s.days.style.setProperty("--px", ((day - 7) / 23).toFixed(4));
      const txt = "10." + Math.floor(day), b = $("i b", s.days); if (b.textContent !== txt) b.textContent = txt;
      let i = 0; s.set.forEach((x, k) => { if (day >= +x.dataset.a) i = k; }); turn(s, i);
      s.row.classList.toggle("live", !small && p > 0 && p < 1);
    } else if (s.kind === "show") {
      s.el.style.setProperty("--e", (1 - Math.pow(1 - e, 2)).toFixed(4)); point(s, p);
      s.scr.forEach((c) => { const im = $("img", c); im.style.transform = `translateY(${(-(im.offsetHeight - c.clientHeight) * p).toFixed(1)}px)`; });
    } else if (!small) turn(s, Math.min(s.n - 1, Math.floor(p * s.n)));
  }
