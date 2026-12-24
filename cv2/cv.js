// 龙辉作品集第二版（/cv2）：滚动出现、视差、贴纸拖拽、数字滚动、看大图等交互，不依赖第三方库
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const fine = matchMedia("(hover:hover) and (pointer:fine)").matches;
  const lb = $("#lb");
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  // 首屏之外的字体、底图（late.css）和索引版块的图（data-src）：首屏加载完再取；带锚点进来或已经开始滚动就立刻取
  const late = () => { if (late.on) return; late.on = 1; $$("img[data-src]").forEach((i) => { i.src = i.dataset.src; }); const l = document.createElement("link"); l.rel = "stylesheet"; l.href = "/cv2/late.css?v=e659d03a"; document.head.append(l); };
  if (location.hash || scrollY > 0) late();
  else { addEventListener("load", late); ["scroll", "wheel", "touchmove", "keydown", "click"].forEach((ev) => addEventListener(ev, late, { passive: true, once: true, capture: true })); }

  // 进入视口：出现动画
  const io = new IntersectionObserver((es) => es.forEach((e) => {
    if (!e.isIntersecting) return;
    e.target.classList.add("in"); io.unobserve(e.target);
    $$("em[data-count]", e.target).forEach(count);
  }), { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
  // 长图很高，按比例的阈值可能达不到，单独用 0
  const io0 = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io0.unobserve(e.target); } }), { rootMargin: "0px 0px -15% 0px" });
  $$(".rv,.wipe,.clip,.arrow,.sig").forEach((el) => io.observe(el));
  $$(".cols-row").forEach((el) => io0.observe(el));

  // 兜底：快速滑动、跳转、手机卡顿时，上面的通知可能漏掉，内容就一直透明。滚动中和停下后各查一遍，凡是进了屏幕或已滚过的一律显示
  let pending = $$(".rv,.wipe,.clip,.arrow,.sig,.cols-row"), due = 0;
  const sweep = () => {
    due = 0; const line = innerHeight * .86;
    const hit = new Set(pending.filter((el) => { if (el.classList.contains("in")) return true; const r = el.getBoundingClientRect(); return r.width > 0 && r.top < line; }));
    if (!hit.size) return;
    hit.forEach((el) => { if (!el.classList.contains("in")) { el.classList.add("in"); $$("em[data-count]", el).forEach(count); } io.unobserve(el); io0.unobserve(el); });
    pending = pending.filter((el) => !hit.has(el));
  };
  const ask = () => { if (!due && pending.length) due = setTimeout(sweep, 220); };
  ["scroll", "touchend", "scrollend", "resize", "pageshow"].forEach((ev) => addEventListener(ev, ask, { passive: true }));
  document.addEventListener("visibilitychange", ask);

  // 数字从 0 滚到目标值
  function count(el) {
    if (el.done) return; el.done = 1;
    const to = parseFloat(el.dataset.count), dec = (el.dataset.count.split(".")[1] || "").length;
    if (calm || !to) return;
    const t0 = performance.now(), dur = 1500;
    const step = (t) => { const k = clamp((t - t0) / dur, 0, 1); el.textContent = (to * (1 - Math.pow(1 - k, 4))).toFixed(dec); if (k < 1) requestAnimationFrame(step); };
    el.textContent = (0).toFixed(dec); requestAnimationFrame(step);
  }

  // 滚动视差：只更新视口附近的元素
  const items = [];
  const near = new IntersectionObserver((es) => es.forEach((e) => { e.target._near = e.isIntersecting; }), { rootMargin: "30% 0px" });
  $$("[data-drift],[data-zoom],[data-spin],[data-lap],[data-mouse]").forEach((el) => {
    const host = el.closest("section") || el;
    if (!host._w) { host._w = 1; near.observe(host); }
    items.push({ el, host, drift: +el.dataset.drift || 0, zoom: "zoom" in el.dataset, spin: "spin" in el.dataset, lap: "lap" in el.dataset, m: +el.dataset.mouse || 0 });
  });
  let mx = 0, my = 0, cx = 0, cy = 0, W = innerWidth, H = innerHeight;
  addEventListener("resize", () => { W = innerWidth; H = innerHeight; });
  if (fine) addEventListener("pointermove", (e) => { mx = e.clientX / W - .5; my = e.clientY / H - .5; }, { passive: true });

  const bar = $("#bar"), dock = $("#dock"), dockbar = $("#dockbar"), links = $$("a", dock), pill = $(".pillbg", dock);
  const marks = links.map((a) => $(a.hash));
  // 选中底色：停住时就是原来那一整条；移动时换成「左端头 + 中段 + 右端头」三块，只动 transform。
  // 前缘先到、后缘跟上，拉长时高度压扁一点；中途换目标从当前位置接着走
  const bez = (x1, y1, x2, y2) => (t) => {
    const f = (u, a, b) => 3 * (1 - u) * (1 - u) * u * a + 3 * (1 - u) * u * u * b + u * u * u;
    let lo = 0, hi = 1, u = t;
    for (let i = 0; i < 18; i++) { u = (lo + hi) / 2; if (f(u, x1, x2) < t) lo = u; else hi = u; }
    return f(u, y1, y2);
  };
  const glide = bez(.32, .72, 0, 1);
  const pp = ["l", "m", "r"].map((k) => { const e = document.createElement("i"); e.className = "pp " + k; pill.after(e); return e; });
  let pl = 0, pr = 0, pa = null; // 两端当前位置；pa：正在走的这一段
  const rest = (l, r) => { pa = null; pl = l; pr = r; pill.style.left = l + "px"; pill.style.width = r - l + "px"; pill.style.visibility = ""; pp.forEach((e) => e.style.visibility = "hidden"); };
  function pillStep(now) {
    const k = (now - pa.t0) / pa.d, fast = glide(clamp(k / .7, 0, 1)), slow = glide(clamp(k, 0, 1)), fwd = pa.r1 + pa.l1 > pa.r0 + pa.l0;
    pl = pa.l0 + (pa.l1 - pa.l0) * (fwd ? slow : fast); pr = pa.r0 + (pa.r1 - pa.r0) * (fwd ? fast : slow);
    if (k >= 1) return rest(pa.l1, pa.r1);
    const h = pill.offsetHeight, c = h / 2, len = pr - pl;
    const extra = len - (pa.r0 - pa.l0 + (pa.r1 - pa.l1 - pa.r0 + pa.l0) * slow); // 比该有的宽度多出来的部分
    const thin = 1 - .15 * clamp(extra / Math.max(h, .3 * Math.abs(pa.l1 - pa.l0)), 0, 1);
    pp[0].style.transform = `translateX(${pl}px) scaleY(${thin})`;
    pp[1].style.transform = `translateX(${pl + c - .5}px) scale(${Math.max(0, len - 2 * c + 1) / 100},${thin})`;
    pp[2].style.transform = `translateX(${pr - c}px) scaleY(${thin})`;
  }
  function pillTo(a) {
    const l1 = a.offsetLeft, r1 = l1 + a.offsetWidth;
    if (calm || !pill.style.width) return rest(l1, r1);
    const now = performance.now();
    if (pa) pillStep(now); // 从当前帧接管
    const c = pill.offsetHeight / 2;
    pp.forEach((e, i) => { e.style.visibility = "visible"; if (i !== 1) e.style.width = c + "px"; });
    pill.style.visibility = "hidden";
    pa = { l0: pl, r0: pr, l1, r1, t0: now, d: W <= 820 ? 430 : 300 };
    pillStep(now);
  }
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

  let cur = -1, lock = -1; // lock：跳转途中，导航直接停在目标章节
  function frame() {
    if (pa) pillStep(performance.now());
    cx += (mx - cx) * .07; cy += (my - cy) * .07;
    const de = document.documentElement, y = scrollY;
    bar.style.scale = `${clamp(y / (de.scrollHeight - H), 0, 1)} 1`;
    // 当前章节（品牌封面是 sticky，用所在章节的位置判断）
    let n = 0;
    marks.forEach((m, i) => { const r = (m.classList.contains("brand") ? m.parentElement : m).getBoundingClientRect(); if (r.top < H * .45) n = i; });
    if (lock >= 0) n = lock;
    if (n !== cur) {
      cur = n; links.forEach((a, i) => a.classList.toggle("on", i === n));
      const a = links[n]; pillTo(a);
      dock.scrollTo({ left: a.offsetLeft - dock.clientWidth / 2 + a.offsetWidth / 2, behavior: "smooth" });
    }
    if (!calm) {
      const rect = new Map();
      for (const o of items) {
        if (!o.host._near) continue;
        let r = rect.get(o.host); if (!r) rect.set(o.host, r = o.host.getBoundingClientRect());
        const p = clamp((r.top + r.height / 2 - H / 2) / (H / 2 + r.height / 2), -1, 1); // -1 已滚过 … 1 还没到
        const small = W <= 820;
        let tx = 0, ty = 0, s = 1, rx = 0, ry = 0, rz = 0;
        if (o.drift) ty += p * o.drift * Math.min(r.height, H * 1.6) * (small ? .5 : 1);
        if (o.m) { tx += cx * o.m * 2; ty += cy * o.m * 2; }
        if (o.zoom) s = 1.1 - .08 * (1 - Math.abs(p));
        if (o.spin && !o.el.classList.contains("gl")) { rz = -p * 60; ry = cx * 34; rx = -cy * 28; s = 1 - Math.abs(p) * .22; }
        if (o.lap) { const k = small ? 0 : clamp(p, 0, 1); tx = k * 420; s = 1 - k * .12; rx = k * 14; }
        o.el.style.transform = `perspective(1400px) translate3d(${tx.toFixed(1)}px,${ty.toFixed(1)}px,0) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) rotateZ(${rz.toFixed(2)}deg) scale(${s.toFixed(4)})`;
      }
      // 卡通头像看向鼠标
      const memo = $("#memo");
      if (y < H) memo.style.transform = `perspective(700px) rotateY(${cx * 36}deg) rotateX(${-cy * 28}deg) rotateZ(${cx * 8}deg)`;
    }
    acts.forEach(act);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  // 导航跳转：近处平缓滚动；隔得远就盖上章节名再淡出到目标页，中间内容不会一闪而过。
  // 系统开了「减少动态效果」时一律用淡入淡出（只变透明度），也不瞬间跳
  const veil = $("#veil"), wait = (ms) => new Promise((r) => setTimeout(r, ms));
  let trip = 0; // 每次跳转加 1，连续点击时只认最后一次
  let t0trip = 0; // 这次跳转开始的时间
  const stop = () => { trip++; lock = -1; veil.classList.remove("on"); };
  // 用户自己滚动、点遮罩或按 Esc 时立即取消跳转（遮罩从当前透明度淡出），不跟用户抢。
  // 刚点下的 0.15 秒内不认滚轮：触控板的惯性滚动还在发事件，不算用户想取消
  const cancel = () => { if (lock >= 0) stop(); };
  addEventListener("wheel", () => { if (performance.now() - t0trip > 150) cancel(); }, { passive: true });
  addEventListener("touchstart", cancel, { passive: true });
  addEventListener("keydown", (e) => { if (e.key === "Escape") cancel(); });
  veil.addEventListener("click", cancel);
  // 品牌章节往上叠了一个圆角的高度，落点要跳过这一段
  const topOf = (el) => stepTop(el) ?? Math.min(el.getBoundingClientRect().top + scrollY + (el.classList.contains("chapter") ? -parseFloat(getComputedStyle(el).marginTop) : 0), document.documentElement.scrollHeight - H);
  const jump = (y) => scrollTo({ top: y, behavior: "instant" });
  async function travel(t, hash) {
    const el = t.classList.contains("brand") ? t.parentElement : t; // sticky 元素自身的位置不可靠
    const me = ++trip, from = scrollY, dist = topOf(el) - from; t0trip = performance.now();
    history.replaceState(null, "", hash);
    lock = marks.indexOf(t);
    if (!calm && Math.abs(dist) <= H * 1.6 && !veil.classList.contains("on")) {
      // 手机约 0.6～0.7 秒、桌面取三分之二，远一点的稍长
      const t0 = performance.now(), dur = (W <= 820 ? 600 : 400) * (1 + .18 * Math.abs(dist) / H);
      const step = (now) => {
        if (me !== trip) return;
        const k = clamp((now - t0) / dur, 0, 1), e = glide(k);
        jump(from + dist * e);
        if (k < 1) requestAnimationFrame(step); else lock = -1;
      };
      requestAnimationFrame(step); return;
    }
    $("b", veil).textContent = t.dataset.title || "";
    veil.classList.add("on");
    veil.offsetWidth; // 让淡入立即开始
    // 等遮罩真正盖满再跳（卡顿时淡入会变慢，不能只数时间），最多等 4 秒
    await Promise.race([Promise.all(veil.getAnimations().map((x) => x.finished.catch(() => {}))), wait(4000)]);
    if (me !== trip) return;
    await wait(60); if (me !== trip) return;
    jump(topOf(el));
    // 等目标页首图加载好再揭开，最多等 1.2 秒
    const im = $("img", t);
    if (im) { im.loading = "eager"; await Promise.race([im.decode().catch(() => {}), wait(1200)]); }
    await wait(120); if (me !== trip) return;
    jump(topOf(el));
    veil.classList.remove("on");
    await wait(350); if (me === trip) lock = -1;
  }
  document.addEventListener("click", (e) => {
    const a = e.target.closest('a[href^="#"]'); if (!a) return;
    const t = $(a.hash); if (!t) return;
    e.preventDefault(); travel(t, a.hash);
  });
  // 底栏宽过封面页脚左右文字之间的空隙时收紧，免得压住文字
  const fit = () => {
    const [l, r] = $$(".cover .cover-bot span").map((s) => s.getBoundingClientRect());
    const room = r.left - l.right - 24; dockbar.dataset.fit = ""; dockbar.style.left = "";
    if (W > 820) {
      for (let n = 1; n < 4 && dockbar.offsetWidth > room; n++) dockbar.dataset.fit = "f" + n; // 一级比一级窄
      if (dockbar.dataset.fit) dockbar.style.left = (l.right + r.left) / 2 + "px"; // 左右文字不一样长，居中在空隙里
    }
    cur = -1; // 当前章节的底色重新对位
  };
  fit(); addEventListener("resize", fit); document.fonts.addEventListener("loadingdone", fit);

  // 往下滚时收起导航，往上滚时出现
  let last = scrollY, acc = 0;
  if (W <= 820 && scrollY < 60) dockbar.classList.add("hide"); // 手机首屏放不下，滚动后再出现
  addEventListener("scroll", () => {
    const d = scrollY - last; last = scrollY; acc = Math.sign(d) === Math.sign(acc) ? acc + d : d;
    if (W > 820 && (scrollY < 60 || lock >= 0)) { dockbar.classList.remove("hide"); acc = 0; return; } // 桌面：页面顶部和跳转途中一直显示
    if (acc > 80 || scrollY < 60) dockbar.classList.add("hide"); else if (acc < -30) dockbar.classList.remove("hide");
  }, { passive: true });
  // 桌面：鼠标移到窗口底部时也出现
  if (fine) addEventListener("pointermove", (e) => { if (W > 820 && e.clientY > H - 80) { acc = 0; dockbar.classList.remove("hide"); } }, { passive: true });

  // 深色 / 浅色：默认浅色（设计稿原貌），点过按钮才记住；与主站共用 rako_theme，其他标签页同步
  const root = document.documentElement, KEY = "rako_theme", themeBtn = $("#theme");
  const paint = (t) => {
    root.dataset.theme = t; $("meta[name=theme-color]").content = t === "dark" ? "#141a26" : "#f1f5fb";
    themeBtn.title = t === "dark" ? "切换到浅色" : "切换到深色"; themeBtn.setAttribute("aria-label", themeBtn.title);
  };
  paint(root.dataset.theme);
  let swaps = 0;
  themeBtn.addEventListener("click", () => {
    const t = root.dataset.theme === "dark" ? "light" : "dark", me = ++swaps, done = () => { if (me === swaps) root.classList.remove("swap"); };
    try { localStorage.setItem(KEY, t); } catch { /* 隐私模式下不保存 */ }
    root.classList.add("swap");
    if (calm || !document.startViewTransition) { paint(t); requestAnimationFrame(() => requestAnimationFrame(done)); return; }
    const r = themeBtn.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, R = Math.hypot(Math.max(x, W - x), Math.max(y, H - y));
    const v = document.startViewTransition(() => paint(t));
    v.ready.then(() => root.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${R}px at ${x}px ${y}px)`] }, { duration: 650, easing: "cubic-bezier(.4,0,.2,1)", pseudoElement: "::view-transition-new(root)" })).catch(() => {});
    v.finished.then(done, done);
  });
  addEventListener("storage", (e) => { if (e.key === KEY) paint(e.newValue === "dark" ? "dark" : "light"); });
  // 打印一律用浅色
  let before = "";
  addEventListener("beforeprint", () => { before = root.dataset.theme; paint("light"); });
  addEventListener("afterprint", () => { if (before) paint(before); });

  // 「主站」按钮：鼠标移上去展开小面板，点一下直接回主站；触屏第一下展开，面板里有返回链接
  const home = $("#home"), hpop = $("#hpop"); let ht = 0, touch = false;
  const pop = (on) => { clearTimeout(ht); dockbar.classList.toggle("pop", on); home.setAttribute("aria-expanded", on); };
  [home, hpop].forEach((el) => {
    el.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") pop(true); });
    el.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") ht = setTimeout(pop, 220, false); });
    el.addEventListener("focusin", (e) => { if (e.target.matches(":focus-visible")) pop(true); });
    el.addEventListener("focusout", (e) => { if (e.relatedTarget && !home.contains(e.relatedTarget) && !hpop.contains(e.relatedTarget)) pop(false); });
  });
  home.addEventListener("pointerdown", (e) => { touch = e.pointerType !== "mouse"; });
  home.addEventListener("click", (e) => { if (touch) { touch = false; e.preventDefault(); pop(!dockbar.classList.contains("pop")); } });
  document.addEventListener("pointerdown", (e) => { if (!home.contains(e.target) && !hpop.contains(e.target)) pop(false); });
  addEventListener("keydown", (e) => { if (e.key === "Escape") pop(false); });
  addEventListener("scroll", () => { if (dockbar.classList.contains("hide")) pop(false); }, { passive: true });

  // 封面贴纸：可以拖着玩，松手弹回
  $$(".chip").forEach((c) => {
    let sx, sy, on = 0, a;
    c.addEventListener("pointerdown", (e) => { on = 1; sx = e.clientX; sy = e.clientY; c.setPointerCapture(e.pointerId); a && a.cancel(); e.preventDefault(); });
    c.addEventListener("pointermove", (e) => { if (on) c.style.translate = `${e.clientX - sx}px ${e.clientY - sy}px`; });
    const up = () => {
      if (!on) return; on = 0; const from = c.style.translate || "0px 0px"; c.style.translate = "";
      a = c.animate([{ translate: from }, { translate: "0px 0px" }], { duration: 900, easing: "cubic-bezier(.18,1.6,.4,1)" });
    };
    c.addEventListener("pointerup", up); c.addEventListener("pointercancel", up);
  });

  // 卡片跟随鼠标倾斜
  if (fine && !calm) $$(".tilt").forEach((t) => {
    t.addEventListener("pointermove", (e) => {
      const r = t.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      t.style.transform = `perspective(900px) rotateY(${x * 16}deg) rotateX(${-y * 16}deg) scale(1.03)`;
    });
    t.addEventListener("pointerleave", () => { t.animate([{ transform: t.style.transform }, { transform: "none" }], { duration: 500, easing: "ease-out" }); t.style.transform = ""; });
  });
  // 光斑跟随鼠标
  $$("[data-glow]").forEach((g) => g.addEventListener("pointermove", (e) => {
    const r = g.getBoundingClientRect(); g.style.setProperty("--mx", e.clientX - r.left + "px"); g.style.setProperty("--my", e.clientY - r.top + "px");
  }));

  // 主题切换
  // 选中底色是一个共用胶囊（左端头 + 中段 + 右端头，只动 transform），从旧标签滑到新标签，停下后交还给按钮自己的底色；
  // 手风琴用 FLIP：先量旧位置再切换，卡片用 transform 从旧位置缩放到新位置；标题反向缩放不变形，
  // 图片每帧按卡片看得见的宽度定宽再反向缩放（cover 的取景随宽度变，单靠缩放会露空或变形），只重排这一张图。只在点击时切换（用户要求）
  const tabs = $(".tabs"), tbs = $$(".tabs button"), accs = $$(".acc figure");
  let th = Math.max(0, tbs.findIndex((b) => b.getAttribute("aria-selected") === "true"));
  const tcap = (() => {
    if (!tabs) return null;
    const ps = ["r", "m", "l"].map((k) => { const e = document.createElement("i"); e.className = "tcap " + k; e.setAttribute("aria-hidden", "true"); tabs.prepend(e); return e; }).reverse();
    let L = 0, R = 0, T = 0, a = null, raf = 0;
    const step = (now) => {
      const k = (now - a.s) / a.d, fast = glide(clamp(k / .7, 0, 1)), slow = glide(clamp(k, 0, 1)), fwd = a.l1 + a.r1 > a.l0 + a.r0;
      L = a.l0 + (a.l1 - a.l0) * (fwd ? slow : fast); R = a.r0 + (a.r1 - a.r0) * (fwd ? fast : slow); T = a.t0 + (a.t1 - a.t0) * glide(clamp(k / .85, 0, 1));
      if (k >= 1) { ps.forEach((e) => e.style.visibility = ""); a.end(); a = null; return; }
      const h = a.h, c = h / 2, extra = R - L - (a.r0 - a.l0 + (a.r1 - a.l1 - a.r0 + a.l0) * slow);
      const thin = 1 - .15 * clamp(extra / Math.max(h, .3 * Math.abs(a.l1 - a.l0)), 0, 1);
      ps[0].style.transform = `translate(${L}px,${T}px) scaleY(${thin})`;
      ps[1].style.transform = `translate(${L + c - .5}px,${T}px) scale(${Math.max(0, R - L - 2 * c + 1) / 100},${thin})`;
      ps[2].style.transform = `translate(${R - c}px,${T}px) scaleY(${thin})`;
      raf = requestAnimationFrame(step);
    };
    return (from, to, end) => { // from / to：按钮；正在走的话从当前位置接着走
      cancelAnimationFrame(raf);
      const f = a ? { l: L, r: R, t: T } : { l: from.offsetLeft, r: from.offsetLeft + from.offsetWidth, t: from.offsetTop };
      const h = to.offsetHeight;
      a = { l0: f.l, r0: f.r, t0: f.t, l1: to.offsetLeft, r1: to.offsetLeft + to.offsetWidth, t1: to.offsetTop, h, s: performance.now(), d: W <= 820 ? 430 : 300, end };
      ps.forEach((e) => { e.style.visibility = "visible"; e.style.height = h + "px"; if (e !== ps[1]) e.style.width = h / 2 + "px"; });
      step(a.s);
    };
  })();
  let accRaf = 0;
  const flipAcc = (i) => {
    const look = (f, x, s, bw) => { // s：横向缩放，bw：卡片新的布局宽度；圆角按比例修正
      const im = $("img", f).style, rest = s === 1 && !x;
      f.style.transform = rest ? "" : `translateX(${x}px) scaleX(${s})`;
      f.style.borderRadius = rest ? "" : `${f._r / s}px / ${f._r}px`;
      im.width = rest ? "" : bw * s + "px"; im.maxWidth = rest ? "" : "none"; im.marginLeft = rest ? "" : (bw - bw * s) / 2 + "px";
      im.transform = rest ? "" : `scaleX(${1 / s})`;
      $("figcaption", f).style.transform = rest ? "" : `scaleX(${1 / s})`;
    };
    const before = accs.map((f) => f.getBoundingClientRect()); // 当前看到的位置（动画途中也从这一帧接着走）
    cancelAnimationFrame(accRaf);
    accs.forEach((f) => { look(f, 0, 1); f.classList.toggle("on", +f.dataset.th === i); });
    if (calm) return;
    const after = accs.map((f) => f.getBoundingClientRect()), t0 = performance.now(), d = W <= 820 ? 600 : 400;
    accs.forEach((f) => f._r = parseFloat(getComputedStyle(f).borderTopLeftRadius) || 0);
    const step = (now) => {
      const k = clamp((now - t0) / d, 0, 1), e = glide(k);
      accs.forEach((f, j) => {
        const a = before[j], b = after[j];
        if (k >= 1 || !b.width) return look(f, 0, 1);
        look(f, a.left + (b.left - a.left) * e - b.left, (a.width + (b.width - a.width) * e) / b.width, b.width);
      });
      if (k < 1) accRaf = requestAnimationFrame(step);
    };
    step(t0);
  };
  const pick = (i) => {
    if (i === th) return;
    const old = tbs[th]; th = i;
    if (tcap && !calm && old && tbs[i]) { tabs.classList.add("moving"); tcap(old, tbs[i], () => tabs.classList.remove("moving")); }
    tbs.forEach((b, k) => b.setAttribute("aria-selected", k === i));
    if (accs.length) flipAcc(i);
  };
  $$(".tabs button,.acc figure").forEach((b) => b.addEventListener("click", () => pick(+b.dataset.th)));

  // 自动化步骤轮播高亮
  const au = $$(".shotx"); let ai = 0;
  if (au.length) { au[0].classList.add("on"); if (!calm) setInterval(() => { if (document.hidden) return; au[ai].classList.remove("on"); ai = (ai + 1) % au.length; au[ai].classList.add("on"); }, 1400); }

  // 新版会员页：悬停说明，手机画面滚到对应位置；没人操作时随滚动走
  const scr = $$(".scr"), hots = $$(".hot"), newp = $(".newp"); let held = 0;
  const move = (i, k) => { const im = $("img", scr[i]), d = Math.max(0, im.offsetHeight - scr[i].clientHeight); im.style.transform = `translateY(${-d * k}px)`; };
  hots.forEach((h) => ["pointerenter", "focus", "click"].forEach((ev) => h.addEventListener(ev, () => { held = Date.now(); hots.forEach((x) => x.classList.toggle("on", x === h)); move(+h.dataset.hot, +h.dataset.at); })));
  addEventListener("scroll", () => {
    if (!newp || Date.now() - held < 2500) return;
    const r = newp.getBoundingClientRect(); if (r.bottom < 0 || r.top > H) return;
    // 手机上两台样机分开放，各按自己的位置滚
    if (W <= 820) return scr.forEach((s, i) => { const b = s.getBoundingClientRect(); move(i, clamp((H * .55 - b.top) / (b.height + H * .1), 0, 1)); });
    const k = clamp((H * .4 - r.top) / (r.height - H * .5), 0, 1); move(0, k); move(1, k);
  }, { passive: true });

  // 培训卡片：自动滚动，可拖动
  const rail = $("[data-rail]");
  if (rail) {
    let on = 0, sx = 0, sl = 0, moved = 0, hov = 0, pos = 0;
    rail.addEventListener("pointerenter", () => hov = 1); rail.addEventListener("pointerleave", () => hov = 0);
    rail.addEventListener("pointerdown", (e) => { if (e.pointerType !== "mouse") { hov = 1; return; } on = 1; moved = 0; sx = e.clientX; sl = rail.scrollLeft; });
    addEventListener("pointermove", (e) => { if (!on) return; if (Math.abs(e.clientX - sx) > 5) { moved = 1; rail.classList.add("drag"); } rail.scrollLeft = sl - (e.clientX - sx); });
    addEventListener("pointerup", () => { on = 0; rail.classList.remove("drag"); });
    rail.addEventListener("click", (e) => { if (moved) { e.stopPropagation(); e.preventDefault(); moved = 0; } }, true);
    let seen = 0; new IntersectionObserver((es) => seen = es[0].isIntersecting).observe(rail);
    const run = () => { if (seen && !on) { const half = rail.scrollWidth / 2; if (hov || calm) pos = rail.scrollLeft; else { pos += .7; if (pos >= half) pos -= half; rail.scrollLeft = pos; } } requestAnimationFrame(run); };
    requestAnimationFrame(run);
  }

  // 手机横滑区：圆点和「1 / 5」页码（桌面用样式隐藏）
  $$(".cols-row,.olds,.steps,.pil-row,.nk-row,.nkp-row,.ai-four,.ai-fl").forEach((row) => {
    const kids = [...row.children], tip = document.createElement("p");
    tip.className = "swipe"; tip.setAttribute("aria-hidden", "true");
    // 选中的长条是一个共用的胶囊（em），跟着手指 1:1 连续移动，只动 transform；圆点间距 12px，胶囊宽 18px
    tip.innerHTML = `<span>${kids.map(() => "<i></i>").join("")}<em></em></span><b></b>`; row.after(tip);
    const dots = $$("i", tip), cap = $("em", tip), no = $("b", tip), STEP = 12; let at = -1;
    // 每张卡片「停好」时的 scrollLeft（按吸附方式算），滑到头放不下的几张均分最后一段
    const stops = (max) => {
      const rr = row.getBoundingClientRect(), x = row.scrollLeft, pad = parseFloat(getComputedStyle(row).scrollPaddingLeft) || 0;
      const a = kids.map((k, i) => {
        const r = k.getBoundingClientRect(), al = getComputedStyle(k).scrollSnapAlign;
        const v = al.includes("center") ? x + r.left + r.width / 2 - rr.left - rr.width / 2 : al.includes("start") ? x + r.left - rr.left - pad : k.offsetLeft - kids[0].offsetLeft;
        return i ? clamp(v, 0, max) : 0;
      });
      let s = a.findIndex((v, i) => i && v >= max - 2); if (s < 0) return a;
      for (let i = s; i < a.length; i++) a[i] = a[s - 1] + (max - a[s - 1]) * (i - s + 1) / (a.length - s);
      return a;
    };
    // 停下时是第几张（原规则：最近的一张，滑到头算最后一张），页码文字只认这个
    const page = (max, x) => {
      if (max > 0 && x >= max - 2) return kids.length - 1;
      let n = 0, best = 1e9;
      kids.forEach((k, i) => { const d = Math.abs(k.offsetLeft - kids[0].offsetLeft - x); if (d < best) { best = d; n = i; } });
      return n;
    };
    let pNow = 0, raf = 0, rest = 0;
    const draw = (p) => {
      pNow = p; cap.style.transform = p ? `translateX(${(STEP * p).toFixed(2)}px)` : "";
      dots.forEach((d, j) => {
        const o = STEP * clamp(j - p, 0, 1), l = STEP * j + o; // 胶囊右边的圆点让出位置
        d.style.transform = o ? `translateX(${o.toFixed(2)}px)` : "";
        d.style.opacity = l >= STEP * p - .5 && l + 6 <= STEP * p + 18.5 ? "0" : ""; // 被胶囊整个盖住就不画，免得边缘透出
      });
    };
    // 滚动停下后，胶囊归位到这一页（吸附的横滑区本来就停在页上，只差零点几像素）
    const settle = () => {
      const n = page(row.scrollWidth - row.clientWidth, row.scrollLeft), from = pNow, t0 = performance.now();
      if (calm || Math.abs(from - n) < .01) return draw(n);
      const step = (now) => { const k = clamp((now - t0) / 300, 0, 1); draw(from + (n - from) * glide(k)); if (k < 1) raf = requestAnimationFrame(step); };
      raf = requestAnimationFrame(step);
    };
    const sync = () => {
      const max = row.scrollWidth - row.clientWidth, x = row.scrollLeft;
      let p = 0;
      if (max > 2) {
        const a = stops(max);
        for (let i = 0; i < a.length - 1; i++) if (x >= a[i] - .5) p = i + clamp((x - a[i]) / (a[i + 1] - a[i] || 1), 0, 1);
      }
      cancelAnimationFrame(raf); draw(p); clearTimeout(rest); rest = setTimeout(settle, 160);
      const n = page(max, x); if (n === at) return; at = n;
      no.textContent = `${n + 1} / ${kids.length}`;
    };
    row.addEventListener("scroll", sync, { passive: true }); sync();
  });

  // 手机：组件步骤自动往后滚，滚到头回到第一张；手指碰到就停，松手 4 秒后继续
  const steps = $(".steps");
  if (steps && !calm) {
    let seen = false, hold = 0;
    new IntersectionObserver((es) => seen = es[0].isIntersecting, { threshold: .5 }).observe(steps);
    const pause = (ms) => { hold = Date.now() + ms; };
    steps.addEventListener("pointerdown", () => pause(60000));
    ["pointerup", "pointercancel"].forEach((ev) => addEventListener(ev, () => { if (hold > Date.now()) pause(4000); }));
    steps.addEventListener("touchmove", () => pause(60000), { passive: true });
    ["touchend", "touchcancel"].forEach((ev) => steps.addEventListener(ev, () => pause(4000), { passive: true }));
    setInterval(() => {
      const max = steps.scrollWidth - steps.clientWidth;
      if (document.hidden || !seen || max < 8 || Date.now() < hold) return;
      const x = steps.scrollLeft, mid = (k) => clamp(k.offsetLeft - steps.offsetLeft + k.offsetWidth / 2 - steps.clientWidth / 2, 0, max);
      const next = [...steps.children].map(mid).find((v) => v > x + 8);
      steps.scrollTo({ left: x >= max - 8 || next === undefined ? 0 : next, behavior: "smooth" });
    }, 2600);
  }

  // 手机长图：当前卡片里的长图自己往下滚，到底停一下再切到下一张；手指碰到就停
  if (!calm) $$(".pil-row").forEach((row) => {
    const pils = [...row.children], pos = pils.map(() => 0); let seen = false, hold = 0, rest = 0, at = 0, last = 0;
    const home = (k) => clamp(k.offsetLeft - pils[0].offsetLeft, 0, row.scrollWidth - row.clientWidth);
    new IntersectionObserver((es) => { seen = es[0].isIntersecting; if (seen) { last = 0; requestAnimationFrame(run); } }, { threshold: .35 }).observe(row);
    row.addEventListener("touchstart", () => hold = Infinity, { passive: true });
    ["touchend", "touchcancel"].forEach((ev) => row.addEventListener(ev, () => hold = performance.now() + 2500, { passive: true }));
    let busy = false;
    function run(now) {
      if (!seen) { busy = false; return; }
      if (busy && last === now) return; busy = true; // 同一帧只走一次
      const dt = last ? Math.min(50, now - last) : 0; last = now;
      if (W <= 820 && now > hold && !lb.open) {
        let n = 0, best = 1e9; pils.forEach((k, i) => { const d = Math.abs(home(k) - row.scrollLeft); if (d < best) { best = d; n = i; } });
        if (n !== at) { pos[at] = 0; $("img", pils[at]).style.translate = ""; at = n; rest = now + 900; }
        const im = $("img", pils[n]), max = Math.max(0, im.offsetHeight - pils[n].clientHeight);
        if (best < 6 && now > rest) {
          if (pos[n] < max) {
            pos[n] = Math.min(max, pos[n] + dt * Math.max(.07, max / 16000)); // 每秒 70px，特别长的 16 秒滚完
            im.style.translate = `0 ${-pos[n].toFixed(1)}px`;
            if (pos[n] >= max) rest = now + 1200;
          } else { rest = now + 2500; if (pils.length > 1) row.scrollTo({ left: home(pils[(n + 1) % pils.length]), behavior: "smooth" }); }
        }
      }
      requestAnimationFrame(run);
    }
  });

  // 3D 徽标：快滚到时才加载
  $$(".gem").forEach((gem) => {
    const go = new IntersectionObserver((es) => { if (!es[0].isIntersecting) return; go.disconnect(); import("/cv2/ugg3d.js?v=bb344543").then((m) => m.mount(gem, calm)).catch(() => {}); }, { rootMargin: "100% 0px" });
    go.observe(gem);
  });

  // 复制
  const toast = $("#toast"); let tt;
  const say = (s) => { toast.textContent = s; toast.classList.add("on"); clearTimeout(tt); tt = setTimeout(() => toast.classList.remove("on"), 1800); };
  document.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-copy]"); if (!b) return;
    try { await navigator.clipboard.writeText(b.dataset.copy); say("已复制 " + b.dataset.copy); } catch { say(b.dataset.copy); }
  });

  // 看大图：从缩略图放大展开，关闭时缩回当前这张的缩略图（FLIP，只动 transform；背景只变透明度和模糊）。
  // 上一张 / 下一张从对应一侧滑入；中途关闭从当前帧接着缩回；减少动态效果时只淡入淡出 150ms
  const box = $(".lbs", lb), big = $("img", lb), cnt = $(".cnt", lb); let group = [], gi = 0;
  const LBE = "cubic-bezier(.32,.72,0,1)", BG = "rgba(10,12,18,.9)", CLEAR = "rgba(10,12,18,0)";
  const ui = () => $$(".x,.pv,.nx,.cnt", lb).filter((e) => !e.hidden);
  let lbTrip = 0, closing = false, ghost = null; // ghost：飞行途中藏起来的缩略图（免得和大图重影）
  const hideThumb = (im) => { if (ghost) ghost.style.visibility = ""; ghost = im; if (im) im.style.visibility = "hidden"; };
  const halt = () => [lb, big, ...$$(".x,.pv,.nx,.cnt", lb)].forEach((e) => e.getAnimations().forEach((x) => x.cancel()));
  const thumbOf = (i) => { // 这张的缩略图在屏幕上看得见才返回
    const im = group[i] && $("img", group[i]); if (!im) return null;
    const r = im.getBoundingClientRect();
    return r.width > 4 && getComputedStyle(im.parentElement).visibility !== "hidden" && r.bottom > 0 && r.top < H && r.right > 0 && r.left < W ? { im, r } : null;
  };
  const toward = (r0, r1) => { // 把自然位置 r1 的大图盖到缩略图 r0 上（transform-origin 为左上角）
    const long = box.classList.contains("long"), s = long ? r0.width / r1.width : Math.max(r0.width / r1.width, r0.height / r1.height);
    const x = r0.left + r0.width / 2 - (r1.left + r1.width * s / 2), y = long ? r0.top - r1.top : r0.top + r0.height / 2 - (r1.top + r1.height * s / 2);
    return `translate(${x}px,${y}px) scale(${s})`;
  };
  const show = (i, dir = 0) => {
    gi = (i + group.length) % group.length; const im = $("img", group[gi]);
    box.classList.toggle("long", im.naturalHeight / im.naturalWidth > 1.9 || im.height / im.width > 1.9);
    big.src = im.src; big.alt = im.alt; box.scrollTop = 0; big.style.animation = "none"; big.style.transformOrigin = "0 0";
    cnt.textContent = group.length > 1 ? `${gi + 1} / ${group.length}` : "";
    $(".pv", lb).hidden = $(".nx", lb).hidden = group.length < 2;
    if (!dir) return;
    big.getAnimations().forEach((x) => x.cancel()); hideThumb(null); box.style.overflow = "";
    const me = ++lbTrip, go = () => {
      if (me !== lbTrip) return;
      if (calm) big.animate({ opacity: [0, 1] }, { duration: 150 });
      else big.animate([{ transform: `translateX(${dir * (W <= 820 ? 48 : 32)}px)`, opacity: 0 }, { transform: "none", opacity: 1 }], { duration: W <= 820 ? 350 : 240, easing: LBE });
    };
    big.decode().then(go, go);
  };
  async function open(i) {
    const t = calm ? null : thumbOf(i); // 先量缩略图，再打开（打开后页面滚动条消失，位置可能变）
    closing = false; halt(); hideThumb(null);
    lb.showModal(); document.documentElement.style.overflow = "hidden"; show(i);
    const me = ++lbTrip;
    if (calm) { lb.animate({ opacity: [0, 1] }, { duration: 150 }); return; }
    const dur = W <= 820 ? 500 : 340;
    lb.animate([{ backgroundColor: CLEAR, backdropFilter: "blur(0px)" }, { backgroundColor: BG, backdropFilter: "blur(14px)" }], { duration: dur, easing: LBE });
    ui().forEach((e) => e.animate({ opacity: [0, 1] }, { duration: dur * .5, delay: dur * .5, fill: "backwards" }));
    big.style.opacity = "0";
    await Promise.race([big.decode().catch(() => {}), wait(300)]); // 缩略图已经加载过，一般立刻就好
    if (me !== lbTrip) return;
    big.style.opacity = "";
    if (!t || !big.naturalWidth) { big.animate([{ transform: "scale(.92)", opacity: 0 }, { transform: "none", opacity: 1 }], { duration: dur, easing: LBE }); return; }
    box.style.overflow = "hidden"; hideThumb(t.im);
    const fly = big.animate([{ transform: toward(t.r, big.getBoundingClientRect()) }, { transform: "none" }], { duration: dur, easing: LBE });
    fly.onfinish = () => { if (me === lbTrip) { box.style.overflow = ""; hideThumb(null); } };
  }
  function shut() {
    if (!lb.open || closing) return;
    closing = true; const me = ++lbTrip, end = () => { if (me === lbTrip) lb.close(); };
    big.style.opacity = "";
    if (calm) { halt(); lb.animate({ opacity: [1, 0] }, { duration: 150, fill: "forwards" }).onfinish = end; return; }
    const dur = W <= 820 ? 340 : 230; // 收起取展开的三分之二
    // 从当前帧接着走：先记下现在的样子，再停掉进行中的动画
    const cs = getComputedStyle(big), from = { transform: cs.transform, opacity: cs.opacity }, bg = getComputedStyle(lb);
    const back = { backgroundColor: bg.backgroundColor, backdropFilter: bg.backdropFilter };
    const fade = ui().map((e) => [e, getComputedStyle(e).opacity]);
    halt(); box.style.overflow = "hidden";
    lb.animate([back, { backgroundColor: CLEAR, backdropFilter: "blur(0px)" }], { duration: dur, easing: LBE, fill: "forwards" });
    fade.forEach(([e, o]) => e.animate({ opacity: [o, 0] }, { duration: dur * .5, fill: "forwards" }));
    const t = thumbOf(gi);
    const to = t ? { transform: toward(t.r, big.getBoundingClientRect()), opacity: 1 } : { transform: "scale(.96)", opacity: 0 };
    if (t) hideThumb(t.im);
    big.animate([from, to], { duration: dur, easing: LBE, fill: "forwards" }).onfinish = end;
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-lb]"); if (!b) return;
    group = $$(`[data-lb="${b.dataset.lb}"]`).filter((x) => !x.closest('[aria-hidden="true"]'));
    let i = group.indexOf(b); if (i < 0) i = group.findIndex((x) => $("img", x).src === $("img", b).src);
    open(i);
  });
  lb.addEventListener("cancel", (e) => { e.preventDefault(); shut(); }); // Esc 也走缩回动画
  lb.addEventListener("close", () => {
    lbTrip++; closing = false; halt(); hideThumb(null); box.style.overflow = ""; big.style.opacity = "";
    document.documentElement.style.overflow = ""; big.removeAttribute("src");
  });
  lb.addEventListener("click", (e) => { if (e.target === box || e.target.closest(".x")) shut(); else if (e.target.closest(".pv")) show(gi - 1, -1); else if (e.target.closest(".nx")) show(gi + 1, 1); });
  lb.addEventListener("keydown", (e) => { if (group.length < 2 || closing) return; if (e.key === "ArrowLeft") show(gi - 1, -1); if (e.key === "ArrowRight") show(gi + 1, 1); });
})();
