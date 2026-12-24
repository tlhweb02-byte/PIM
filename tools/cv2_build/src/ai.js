
  // ---- AI 提效章节 ----
  // 插件的示意动画：电脑端轮到这一款、画面露出一半以上时播放，切走就复位；手机上滚到跟前播放一次
  function demo(s, small, e) {
    s.set.forEach((x) => {
      const d = $(".ai-demo", x); if (!d) return;
      if (!small) return d.classList.toggle("run", +x.dataset.k === s.i && e > .5);
      if (!d.classList.contains("run") && d.getBoundingClientRect().top < H * .74) d.classList.add("run");
    });
  }
  // 表格换一行，商品卡跟着换：自动轮换，点一下就停在这一行
  $$(".m2").forEach((d) => {
    const rows = $$(".tb button", d), cards = $$(".gd figure", d); let at = 0, hold = 0;
    const go = (i) => { at = i; [rows, cards].forEach((g) => g.forEach((x, k) => x.classList.toggle("on", k === i))); rows.forEach((x, k) => x.setAttribute("aria-pressed", k === i)); };
    rows.forEach((r, i) => r.addEventListener("click", () => { hold = Date.now() + 8000; go(i); }));
    go(0);
    if (!calm) setInterval(() => { const r = d.getBoundingClientRect(); if (!document.hidden && d.classList.contains("run") && Date.now() > hold && r.top < H && r.bottom > 0) go((at + 1) % rows.length); }, 2400);
  });
  // 返工前后对比：拖着看，键盘方向键也能用；第一次看到时自己左右走一遍，手一碰就停
  $$(".cmp").forEach((c) => {
    const bar = $("input", c); let drag = 0, own = 0;
    const set = (v) => { v = clamp(v, 0, 100); bar.value = v; c.style.setProperty("--x", v.toFixed(2) + "%"); };
    const at = (e) => { const r = c.getBoundingClientRect(); set((e.clientX - r.left) / r.width * 100); };
    c.addEventListener("pointerdown", (e) => { own = drag = 1; c.setPointerCapture(e.pointerId); if (e.pointerType === "mouse") at(e); });
    c.addEventListener("pointermove", (e) => { if (drag) at(e); });
    ["pointerup", "pointercancel"].forEach((ev) => c.addEventListener(ev, (e) => { if (drag && ev === "pointerup") at(e); drag = 0; }));
    bar.addEventListener("input", () => { own = 1; set(+bar.value); });
    if (calm) return;
    const seen = new IntersectionObserver((es) => {
      if (!es[0].isIntersecting) return; seen.disconnect();
      const path = [50, 16, 84, 50], t0 = performance.now() + 700, d = 1100;
      const step = (now) => { if (own) return; const k = (now - t0) / d, i = Math.floor(k); if (k < 0) return requestAnimationFrame(step); if (i > 2) return set(50); const q = k - i; set(path[i] + (path[i + 1] - path[i]) * (q * q * (3 - 2 * q))); requestAnimationFrame(step); };
      requestAnimationFrame(step);
    }, { threshold: .6 });
    seen.observe(c);
  });
