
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
  // 换章：下一章的封面先是一张小卡片，跟着滚动长到满屏。以封面上边为原点缩放，章节的位置不变，底栏跳转不受影响
  const doors = $$(".chapter.from").map((ch) => ({ ch, el: $(".brand", ch), t: -1 }));
  function door(d) {
    if (calm) return;
    const t = clamp((d.ch.getBoundingClientRect().top / H - .1) / .9, 0, 1); if (t === d.t) return;
    d.t = t; d.el.style.scale = t ? 1 - t * (W > 820 ? .3 : .16) : ""; d.el.style.clipPath = t ? `inset(0 round ${(Math.min(1, t * 4) * (W > 820 ? 44 : 30)).toFixed(1)}px)` : "";
  }
  // 从下往上展开的图在展开前是裁掉的，浏览器自带的懒加载觉得看不见，等动画开始才去取，网速慢时就对着空框播。这几类版块往下还有三屏时先取好；同一批里标题字（几 KB 的 svg）排在大图前面
  const soon = new IntersectionObserver((es) => { const els = es.filter((e) => e.isIntersecting).map((e) => e.target); els.forEach((el) => soon.unobserve(el)); [".svg", "."].forEach((x) => els.forEach((el) => $$(`img[loading=lazy][src*="${x}"]`, el).forEach((i) => { i.loading = "eager"; }))); }, { rootMargin: "150% 0px 300%" });
  $$(".g-sec,.nk-guide,.nk-nodes,.nk-floors,.kt-hero,.data,.ai-plug,.bye").forEach((el) => soon.observe(el));
  // NIKE UI Kit 四屏的交互（可拖动的玻璃、尺寸档位、蒙层、分层、说明目录）单独放一个文件，还差一屏半时才取
  const kit = new IntersectionObserver((es) => { if (!es.some((e) => e.isIntersecting)) return; kit.disconnect(); import("/cv3/kit.js").then((m) => m.mount(calm)).catch(() => {}); }, { rootMargin: "150% 0px" });
  $$(".kt").forEach((el) => kit.observe(el));
  // 从底栏跳转时，浏览器自带的懒加载会顺带取上一章末尾的几十张图（离屏幕好几屏的也取）。把目标那一章的优先级调高，不用排在它们后面（在 travel 里调用）
  const first = (el) => $$("img[loading=lazy]").forEach((i) => { i.fetchPriority = el.contains(i) ? "high" : "auto"; });
  // 从底栏直接跳到某一章时，封面的标志和大图要等跳到了才去取，网速慢时展开动画对着空框播完，标志才冒出来。首屏取完、浏览器空闲了就先取好（五章封面和结尾页的标题，合计不到 1 MB）。标志和标题字只有几十 KB，排在封面大图前面，不然要一起排队。各版块的标题字（15 个 svg，压缩后不到 70 KB）跟在后面一起取好
  const covers = () => (window.requestIdleCallback || setTimeout)(() => [".blogo[loading=lazy],.bye img[loading=lazy]", ".brand img[loading=lazy]", '.art img[loading=lazy][src*=".svg"]'].forEach((s, k) => $$(s).forEach((i) => { if (!k) i.fetchPriority = "high"; i.loading = "eager"; })));
  if (document.readyState === "complete") covers(); else addEventListener("load", covers);
  // 横滑的卡片：旧一点的手机浏览器自带的懒加载不管横向，排在屏幕外的图要滑到了才去取，会先看到空白（新版 Edge、Chrome 自己会提前取）。一排快到屏幕时先取好当前和后一张，往后滑时接着取（在圆点页码那段里登记）
  const ahead = new IntersectionObserver((es) => es.forEach(({ isIntersecting, target: row }) => {
    if (!isIntersecting) return;
    ahead.unobserve(row);
    const next = new IntersectionObserver((e2) => e2.forEach((e) => { if (e.isIntersecting) { next.unobserve(e.target); e.target.loading = "eager"; } }), { root: row, rootMargin: "0px 100%" });
    $$("img[loading=lazy]", row).forEach((i) => next.observe(i));
  }), { rootMargin: "100% 0px" });
  // 长图在页面上只显示一两百像素宽，用的是小图（原图记在 data-full）。点开时先把小图铺满，原图取好再原地换上：长图的显示宽度是固定的，换图不会跳动；
  // 楼层图（data-w 是原图的宽）一开始就按原图的大小摆，不然小图先按自己的大小显示，换上原图时会突然变大
  const sharp = (im, big) => { big.style.width = im.dataset.w ? `min(${im.dataset.w}px, 100%, (100dvh - 120px) * ${im.naturalWidth / im.naturalHeight})` : ""; if (!im.dataset.full) return; const f = new Image(); f.src = im.dataset.full; f.decode().then(() => { if (big.src === im.src) big.src = f.src; }, () => {}); };
  // 手机：新版会员页横滑说明时，上面对应的那台样机滚到那一段
  $$(".hots").forEach((row) => row.addEventListener("scroll", () => {
    if (W > 820) return;
    const k = [...row.children], x = row.scrollLeft, max = row.scrollWidth - row.clientWidth, d = (b) => Math.abs(b.offsetLeft - k[0].offsetLeft - x);
    const h = max > 0 && x >= max - 2 ? k[k.length - 1] : k.reduce((a, b) => (d(b) < d(a) ? b : a));
    held = Date.now(); if (h.classList.contains("on")) return;
    hots.forEach((b) => b.classList.toggle("on", b === h)); move(+h.dataset.hot, +h.dataset.at);
  }, { passive: true }));
