// 液态玻璃：给导航、下拉菜单、弹窗、首页按钮算出折射滤镜（样式在 glass.css）。由 tools/brand_frontend.py 写进入口页。
/*! 折射公式和材质参数移植自 liquid-glass-ui（github.com/zminbo1/liquid-glass-ui）MIT License, Copyright (c) 2026 zminbo1，全文见 assets/glass.LICENSE.txt */
// 没有用它的整页画布：那会盖住表格、上传框、渐变字和首页粒子。这里只算位移贴图，交给浏览器的 backdrop-filter 去弯折背后的画面。
// 只有 Chromium 支持 backdrop-filter 里用 SVG 滤镜；Safari、Firefox 不设 --lg-lens，自动用 glass.css 里的模糊加亮边。
(() => {
  if (window.__rakoGlass) return;
  window.__rakoGlass = true;
  if (!/Chrom(e|ium)\//.test(navigator.userAgent) || !CSS.supports("backdrop-filter", "url(#a)")) return;
  if (matchMedia("(prefers-reduced-transparency: reduce)").matches) return;

  // bevel 斜面宽、th 曲率、depth 折射深度、blur 模糊像素、sat 饱和度、ca 色散；fit（可选）：比这个高度矮的元素，斜面和深度按比例缩小，否则位移超出元素，边上会露出彩线
  const MATERIALS = {
    bar: { bevel: 20, th: 0.95, depth: 26, blur: 3.5, sat: 1.35, ca: 0.12 },
    panel: { bevel: 26, th: 0.85, depth: 34, blur: 10, sat: 1.4, ca: 0.1 },
    btn: { bevel: 18, th: 1, depth: 20, blur: 1.2, sat: 1.3, ca: 0.14 },
    // 妙笔排图介绍页：plug 是照插件 1.5 画的顶栏、底栏，macro 是放大一倍的那张
    plug: { bevel: 14, th: 0.9, depth: 14, blur: 4, sat: 1.6, ca: 0.08 },
    macro: { bevel: 30, th: 1, depth: 34, blur: 5, sat: 1.6, ca: 0.1, fit: 84 },
  };
  // [选择器, 材质, 玻璃画在哪个伪元素上（空为元素自己）]
  const TARGETS = [
    ['[data-testid="stHeader"]', "bar", "::before"],
    ['[data-testid="stTopNavPopoverBody"]', "panel", ""],
    ['[data-testid="stDialog"] > div:has(> [role="dialog"])', "panel", ""],
    ['[class*="st-key-home-sec-"] [data-testid="stPageLink"] a', "btn", ""],
    [".fg-macro .fg-gl", "macro", ""], // 先匹配到哪一条就用哪一条的材质，这条要排在下面那条前面
    [".fg-gl:not(.fg-gl-solid)", "plug", ""],
  ];
  const NS = "http://www.w3.org/2000/svg", MAX = 48; // MAX：缓存的滤镜数量上限
  const cache = new Map(), seen = new WeakMap();
  let defs = null, serial = 0;

  // 位移贴图：红、绿通道是横向、纵向位移。返回 [图片地址, 最大位移像素]
  function lens(w, h, r, m) {
    const canvas = document.createElement("canvas");
    canvas.width = w; canvas.height = h;
    const g = canvas.getContext("2d"), img = g.createImageData(w, h), px = img.data;
    const k0 = m.fit ? Math.min(1, h / m.fit) : 1, depth = m.depth * k0;
    const bevel = Math.max(3, Math.min(m.bevel * k0, r || 6)), ix = w / 2 - r, iy = h / 2 - r;
    const shift = (t) => { // 斜面上 t 处（0 边缘，1 平面）的位移：凸面高度 → 入射角 → 斯涅尔定律
      const u = 1 - t, k = Math.max(1 - u ** 4, 3e-4), slope = (u ** 3 / k ** 0.75) * m.th;
      const a = Math.atan(slope), b = Math.asin(Math.sin(a) / 1.5);
      return Math.min(Math.tan(a - b), 1.35) * (k ** 0.25 * bevel * m.th + depth);
    };
    const table = Array.from({ length: 257 }, (_, i) => shift(i / 256)), top = Math.max(...table);
    for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) {
      const cx = x + 0.5 - w / 2, cy = y + 0.5 - h / 2, qx = Math.abs(cx) - ix, qy = Math.abs(cy) - iy;
      let nx = 0, ny = 0, d; // d：到边缘的距离，里面是负数；n：朝外的法线
      if (qx > 0 && qy > 0) { const l = Math.hypot(qx, qy) || 1; d = l - r; nx = qx / l; ny = qy / l; }
      else if (qx > qy) { d = qx - r; nx = 1; }
      else { d = qy - r; ny = 1; }
      const s = table[Math.round(Math.min(1, Math.max(0, -d / bevel)) * 256)] / top;
      px[i] = Math.round(127.5 - 127.5 * s * nx * Math.sign(cx));
      px[i + 1] = Math.round(127.5 - 127.5 * s * ny * Math.sign(cy));
      px[i + 2] = 128; px[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
    return [canvas.toDataURL(), top];
  }

  function node(name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    parent.append(e);
    return e;
  }

  function filter(w, h, r, name) {
    const key = [w, h, r, name].join();
    if (cache.has(key)) { const id = cache.get(key); cache.delete(key); cache.set(key, id); return id; }
    if (!defs) {
      const svg = node("svg", { width: 0, height: 0, "aria-hidden": "true", style: "position:absolute;pointer-events:none" }, document.body);
      defs = node("defs", {}, svg);
    }
    const m = MATERIALS[name], [href, top] = lens(w, h, r, m), id = "rako-lens-" + ++serial;
    const f = node("filter", { id, x: 0, y: 0, width: w, height: h, filterUnits: "userSpaceOnUse", primitiveUnits: "userSpaceOnUse", "color-interpolation-filters": "sRGB" }, defs);
    node("feImage", { href, x: 0, y: 0, width: w, height: h, preserveAspectRatio: "none", result: "map" }, f);
    node("feGaussianBlur", { in: "SourceGraphic", stdDeviation: m.blur, edgeMode: "duplicate", result: "soft" }, f);
    // 色散：红、绿、蓝折射率略有不同，分别位移后再合起来
    ["1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0", "0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0", "0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0"].forEach((values, i) => {
      node("feDisplacementMap", { in: "soft", in2: "map", scale: (2 * top * (1 + (i - 1) * m.ca)).toFixed(2), xChannelSelector: "R", yChannelSelector: "G", result: "d" + i }, f);
      node("feColorMatrix", { in: "d" + i, type: "matrix", values, result: "c" + i }, f);
    });
    node("feBlend", { in: "c0", in2: "c1", mode: "screen", result: "rg" }, f);
    node("feBlend", { in: "rg", in2: "c2", mode: "screen", result: "rgb" }, f);
    node("feColorMatrix", { in: "rgb", type: "saturate", values: m.sat }, f);
    cache.set(key, id);
    if (cache.size > MAX) { // 拖动窗口会产生很多尺寸，丢掉最久没用的
      const [oldKey, oldId] = cache.entries().next().value;
      cache.delete(oldKey);
      document.getElementById(oldId)?.remove();
    }
    return id;
  }

  function fit(el) {
    const [name, pseudo] = seen.get(el), cs = getComputedStyle(el, pseudo || null);
    const w = Math.round(pseudo ? parseFloat(cs.width) : el.offsetWidth), h = Math.round(pseudo ? parseFloat(cs.height) : el.offsetHeight);
    if (!(w > 8 && h > 8)) return;
    const r = Math.min(parseFloat(cs.borderTopLeftRadius) || 0, w / 2, h / 2);
    const value = `url(#${filter(w, h, Math.round(r * 2) / 2, name)})`;
    if (el.style.getPropertyValue("--lg-lens") !== value) el.style.setProperty("--lg-lens", value);
  }

  const sizes = new ResizeObserver((list) => list.forEach((e) => { if (e.target.isConnected) fit(e.target); }));
  let queued = false;
  function scan() {
    queued = false;
    for (const [selector, name, pseudo] of TARGETS) for (const el of document.querySelectorAll(selector)) {
      if (seen.has(el)) { fit(el); continue; } // 样式比元素晚到时尺寸、圆角会变，每次都核对（算过的尺寸直接取缓存）
      seen.set(el, [name, pseudo]);
      sizes.observe(el, { box: "border-box" }); // 开始观察时会立刻回调一次
    }
  }
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(scan);
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
