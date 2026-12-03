// 智能扩图：在预览上直接拖动扩展边界（modules/baozun_expand/stage.py 加载）
// 拖虚线框的边 / 角 → 改对应方向的扩展比例；拖原图 → 在画布里挪位置（画布大小不变）。
// 拖动过程中缩放比例固定，松手后才重新适配并把结果发回 Python（setTriggerValue）。
const SIDES = ["top", "bottom", "left", "right"];
const HANDLES = ["n", "s", "w", "e", "nw", "ne", "sw", "se"];
const round2 = (v) => Math.round(v * 100) / 100;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

function build(parent) {
  const root = document.createElement("div");
  root.className = "xs";
  root.innerHTML =
    '<div class="ws"><div class="cv"></div><img class="im" alt="原图" draggable="false">' +
    SIDES.map((s) => `<span class="lb lb-${s}"></span>`).join("") +
    HANDLES.map((h) => `<button type="button" class="hd hd-${h}" data-h="${h}" aria-label="拖动调整扩展范围"></button>`).join("") +
    '<span class="sz"></span></div>' +
    '<div class="tip">拖动虚线框的边或角调整扩展范围，拖动图片调整位置；按住 Shift 两侧对称，双击边角归零</div>';
  parent.appendChild(root);
  const q = (s) => root.querySelector(s);
  const st = { root, ws: q(".ws"), cv: q(".cv"), im: q(".im"), sz: q(".sz"), drag: null, pending: null };
  st.lb = Object.fromEntries(SIDES.map((s) => [s, q(".lb-" + s)]));
  st.hd = Object.fromEntries(HANDLES.map((h) => [h, q(".hd-" + h)]));

  const start = (kind, ev) => {
    if (ev.button !== undefined && ev.button !== 0) return;
    ev.preventDefault();
    ev.currentTarget.setPointerCapture(ev.pointerId);
    st.drag = { kind, x: ev.clientX, y: ev.clientY, e0: { ...st.e }, ix: st.ix, iy: st.iy, moved: false };
    root.classList.add("dragging");
  };
  HANDLES.forEach((h) => {
    const el = st.hd[h];
    el.addEventListener("pointerdown", (ev) => start(h, ev));
    el.addEventListener("dblclick", () => {
      if (h.includes("n")) st.e.top = 0;
      if (h.includes("s")) st.e.bottom = 0;
      if (h.includes("w")) st.e.left = 0;
      if (h.includes("e")) st.e.right = 0;
      commit(st);
    });
    el.addEventListener("keydown", (ev) => keyNudge(st, h, ev));
  });
  st.im.addEventListener("pointerdown", (ev) => start("move", ev));

  const move = (ev) => {
    const d = st.drag;
    if (!d) return;
    const { ow, oh } = st.data;
    const s = st.s, mx = st.data.max;
    const dx = ev.clientX - d.x, dy = ev.clientY - d.y;
    if (Math.abs(dx) + Math.abs(dy) > 2) d.moved = true;
    const e = { ...d.e0 };
    if (d.kind === "move") {
      // 原图在画布里挪动：左右之和、上下之和不变
      const H = d.e0.left + d.e0.right, V = d.e0.top + d.e0.bottom;
      let l = clamp(d.e0.left + dx / (ow * s), 0, H);
      let t = clamp(d.e0.top + dy / (oh * s), 0, V);
      if (Math.abs(l - H / 2) * ow * s < 6) l = H / 2;  // 靠近居中时吸附
      if (Math.abs(t - V / 2) * oh * s < 6) t = V / 2;
      if (l * ow * s < 8) l = 0; else if ((H - l) * ow * s < 8) l = H;  // 靠近画布边时贴边
      if (t * oh * s < 8) t = 0; else if ((V - t) * oh * s < 8) t = V;
      e.left = l; e.right = H - l; e.top = t; e.bottom = V - t;
      st.ix = d.ix + (l - d.e0.left) * ow * s;
      st.iy = d.iy + (t - d.e0.top) * oh * s;
    } else {
      const k = d.kind;
      const sym = ev.shiftKey;
      if (k.includes("e")) e.right = round2(clamp(d.e0.right + dx / (ow * s), 0, mx.right));
      if (k.includes("w")) e.left = round2(clamp(d.e0.left - dx / (ow * s), 0, mx.left));
      if (k.includes("n")) e.top = round2(clamp(d.e0.top - dy / (oh * s), 0, mx.top));
      if (k.includes("s")) e.bottom = round2(clamp(d.e0.bottom + dy / (oh * s), 0, mx.bottom));
      if (sym && k.includes("e")) e.left = Math.min(e.right, mx.left);
      if (sym && k.includes("w")) e.right = Math.min(e.left, mx.right);
      if (sym && k.includes("n")) e.bottom = Math.min(e.top, mx.bottom);
      if (sym && k.includes("s")) e.top = Math.min(e.bottom, mx.top);
      st.ix = d.ix; st.iy = d.iy;  // 拖边时原图在屏幕上不动
    }
    st.e = e;
    draw(st);
  };
  const end = () => {
    const d = st.drag;
    if (!d) return;
    st.drag = null;
    root.classList.remove("dragging");
    if (d.moved) commit(st);
    else { layout(st); draw(st); }
  };
  root.addEventListener("pointermove", move);
  root.addEventListener("pointerup", end);
  root.addEventListener("pointercancel", end);

  st.ro = new ResizeObserver(() => { if (!st.drag) { layout(st); draw(st); } });
  st.ro.observe(st.ws);
  return st;
}

function keyNudge(st, h, ev) {
  const step = ev.shiftKey ? 0.05 : 0.01;
  const map = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[ev.key];
  if (!map) return;
  ev.preventDefault();
  const mx = st.data.max, e = st.e, [dx, dy] = map;
  if (h.includes("e") && dx) e.right = round2(clamp(e.right + dx * step, 0, mx.right));
  if (h.includes("w") && dx) e.left = round2(clamp(e.left - dx * step, 0, mx.left));
  if (h.includes("n") && dy) e.top = round2(clamp(e.top - dy * step, 0, mx.top));
  if (h.includes("s") && dy) e.bottom = round2(clamp(e.bottom + dy * step, 0, mx.bottom));
  clearTimeout(st.keyTimer);
  layout(st); draw(st);
  st.keyTimer = setTimeout(() => commit(st), 400);
}

function commit(st) {
  const v = Object.fromEntries(SIDES.map((s) => [s, Math.round(st.e[s] * 100)]));
  st.e = Object.fromEntries(SIDES.map((s) => [s, v[s] / 100]));
  v.id = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  st.pending = v.id;  // Python 回执（data.ack）到之前，旧数据不要把拖好的框弹回去
  layout(st); draw(st);
  st.send("edges", v);
}

function layout(st) {
  // 适配：画布占工作区约 78%，四周留出继续往外拖的空间
  const { ow, oh } = st.data, e = st.e;
  const w = st.ws.clientWidth || 600;
  const H = Math.round(clamp(w * 0.78, 260, 480));
  st.ws.style.height = H + "px";
  const cw = ow * (1 + e.left + e.right), ch = oh * (1 + e.top + e.bottom);
  st.s = Math.min((w * 0.78) / cw, (H * 0.78) / ch);
  const cx = (w - cw * st.s) / 2, cy = (H - ch * st.s) / 2;
  st.ix = cx + e.left * ow * st.s;
  st.iy = cy + e.top * oh * st.s;
}

const px = (v) => Math.round(v) + "px";

function draw(st) {
  const { ow, oh } = st.data, e = st.e, s = st.s;
  const iw = ow * s, ih = oh * s;
  const cx = st.ix - e.left * iw, cy = st.iy - e.top * ih;
  const cw = iw * (1 + e.left + e.right), ch = ih * (1 + e.top + e.bottom);
  Object.assign(st.cv.style, { left: px(cx), top: px(cy), width: px(cw), height: px(ch) });
  Object.assign(st.im.style, { left: px(st.ix), top: px(st.iy), width: px(iw), height: px(ih) });
  const pos = {
    n: [cx + cw / 2, cy], s: [cx + cw / 2, cy + ch], w: [cx, cy + ch / 2], e: [cx + cw, cy + ch / 2],
    nw: [cx, cy], ne: [cx + cw, cy], sw: [cx, cy + ch], se: [cx + cw, cy + ch],
  };
  HANDLES.forEach((h) => { st.hd[h].style.left = px(pos[h][0]); st.hd[h].style.top = px(pos[h][1]); });
  // 各边比例标在扩展区域中间，区域太窄就不显示
  const area = {
    top: [cx + cw / 2, cy + (e.top * ih) / 2, e.top * ih],
    bottom: [cx + cw / 2, st.iy + ih + (e.bottom * ih) / 2, e.bottom * ih],
    left: [cx + (e.left * iw) / 2, cy + ch / 2, e.left * iw],
    right: [st.ix + iw + (e.right * iw) / 2, cy + ch / 2, e.right * iw],
  };
  SIDES.forEach((side) => {
    const [x, y, room] = area[side], el = st.lb[side];
    el.textContent = Math.round(e[side] * 100) + "%";
    el.style.left = px(x); el.style.top = px(y);
    el.hidden = room < 26 || e[side] <= 0;
  });
  const W = ow + Math.round(ow * e.left) + Math.round(ow * e.right);
  const Hh = oh + Math.round(oh * e.top) + Math.round(oh * e.bottom);
  st.sz.textContent = `${W} × ${Hh}`;
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  if (!data) return;
  let st = parentElement.__xs;
  if (!st) st = parentElement.__xs = build(parentElement);
  st.send = setTriggerValue;
  st.data = data;
  if (st.im.getAttribute("src") !== data.src) st.im.src = data.src;
  if (st.drag) return;
  if (st.pending && data.ack !== st.pending) return;  // Python 还没处理到刚发出的结果
  st.pending = null;
  st.e = { ...data.edges };
  layout(st);
  draw(st);
}
