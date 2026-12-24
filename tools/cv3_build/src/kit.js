// Nike 章「NIKE UI Kit」四屏的交互：可以拖动的玻璃、楼层高度、蒙层、分层、说明目录。
// cv.js 在离屏幕还差一屏半时载入（mount）。没有这个文件，页面内容也是完整的：玻璃退回磨砂，尺寸停在 484，说明停在第一条。
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), wait = (t) => new Promise((ok) => setTimeout(ok, t));
let calm = false;  // 系统设了减少动态：不自动演示，不回弹

// 只在有东西在动时逐帧算；step 返回 false 就停下，下次调用再接着走
function loop(step) {
  let id = 0, t0 = 0;
  const tick = (t) => { const dt = clamp((t - t0) / 1000, .001, .05); t0 = t; id = step(dt) ? requestAnimationFrame(tick) : 0; };
  return () => { if (!id) { t0 = performance.now() - 16; id = requestAnimationFrame(tick); } };
}
// 第一次看到时自动演示一遍。同一屏里有几处就排队，一次只动一处
const queue = {};
function demo(el, at, group, run) {
  if (calm) return;
  const io = new IntersectionObserver((es) => { if (!es.some((e) => e.isIntersecting)) return; io.disconnect(); queue[group] = (queue[group] || Promise.resolve()).then(run); }, { threshold: at });
  io.observe(el);
}
const press = (box, k) => { $$("button", box).forEach((b, i) => b.setAttribute("aria-pressed", i === k)); box.style.setProperty("--i", k); };
const swap = (box, k) => $$(".kt-sw>span", box).forEach((s, i) => s.classList.toggle("on", i === k));

/* ---- 玻璃 ---- */
const VS = `#version 300 es
in vec2 p;out vec2 v;uniform float z;void main(){v=p*z;gl_Position=vec4(p,0.,1.);}`;
// 高斯模糊的一个方向，相邻两点合成一次取样
const BLUR = `#version 300 es
precision highp float;uniform sampler2D A;uniform vec2 d;uniform float g;in vec2 v;out vec4 o;
void main(){vec2 u=v*.5+.5;vec3 c=texture(A,u).rgb;float n=1.;
for(float i=1.;i<30.;i+=2.){if(i>3.*g)break;float a=exp(-.5*i*i/(g*g)),b=exp(-.5*(i+1.)*(i+1.)/(g*g)),w=a+b;vec2 k=d*(i+b/w);c+=w*(texture(A,u+k).rgb+texture(A,u-k).rgb);n+=2.*w;}
o=vec4(c/n,1.);}`;
// 长度都以玻璃半径为 1。折射只在外圈 45%：越靠边，取样点越往圆心收；红绿蓝收的幅度差 5%，边上就有一点色散
const GLASS = `#version 300 es
precision highp float;uniform sampler2D A,B;uniform vec2 c,s;uniform mat2 N;uniform float e,k;uniform vec3 w;in vec2 v;out vec4 o;
const vec3 L=vec3(.3,.59,.11);
vec3 at(sampler2D t,float r,float f){vec2 d=vec2(v.x,-v.y)/max(r,1e-4)*s;return vec3(texture(t,c+d*(r-f*.95)).r,texture(t,c+d*(r-f)).g,texture(t,c+d*(r-f*1.05)).b);}
void main(){
vec2 q=N*v;float r=length(q),a=smoothstep(e,-e,r-1.+e),f=.35*pow(clamp((r-.55)/.45,0.,1.),3.5);
vec3 b=at(B,min(r,1.),f),m=at(A,min(r,1.),f);
vec3 x=b*.5625+.41;x+=.2*(.973-dot(x,L));           // 常规，底下亮的时候
vec3 y=b*.5625+.177;y+=.2*(.067-dot(y,L));          // 常规，底下暗的时候
vec3 z=m+.0627;z+=.04*(1.-dot(z,L));                 // 清透
vec3 u=vec3(.4*m.r+.6,.4*m.g+.07,0.);              // 着色：NIKE 橙
vec3 g=mix(y,x,k)*w.x+z*w.y+u*w.z;
float n=q.y/max(r,1e-4),l=smoothstep(.985-e,.994,r);
g+=l*pow(abs(n),1.7)*(n>0.?.34:.22);                 // 上下两道高光
float h=length(N*(v+vec2(0.,.05))),t=.2*exp(-pow(max(h-.92,0.)/.2,2.))*smoothstep(1.5,1.25,length(v));
o=vec4(g*a,a+(1.-a)*t);}`;

// 建好两张模糊过的底图，返回逐帧画玻璃的函数；浏览器不支持就返回 null
function glaze(cv) {
  const gl = cv.getContext("webgl2", { antialias: false, powerPreference: "low-power" }); if (!gl) return null;
  const prog = (fs) => {
    const p = gl.createProgram(), u = {};
    [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, fs]].forEach(([t, s]) => { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); });
    gl.bindAttribLocation(p, 0, "p"); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error("glass: " + gl.getProgramInfoLog(p));
    for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i--;) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); }
    return { p, u };
  };
  const blur = prog(BLUR), glass = prog(GLASS), fb = gl.createFramebuffer(); let A = null, B = null;
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const tex = (w, h, from) => {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    if (from) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, from); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach((k) => gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR)); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach((k) => gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE));
    return t;
  };
  const pass = (from, w, h, g) => {  // 横竖各一遍，结果 w×h
    const mid = tex(w, h), to = tex(w, h); gl.useProgram(blur.p); gl.uniform1f(blur.u.z, 1); gl.uniform1f(blur.u.g, g); gl.uniform1i(blur.u.A, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, w, h);
    [[from, mid, 1 / w, 0], [mid, to, 0, 1 / h]].forEach(([a, b, x, y]) => { gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, b, 0); gl.bindTexture(gl.TEXTURE_2D, a); gl.uniform2f(blur.u.d, x, y); gl.drawArrays(gl.TRIANGLES, 0, 3); });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteTexture(mid); return to;
  };
  return {
    load(src, unit) {  // unit：底图上的几个像素等于设计稿的 1px
      [A, B].forEach((t) => t && gl.deleteTexture(t)); gl.activeTexture(gl.TEXTURE0);
      const w = src.width, h = src.height, raw = tex(w, h, src);
      A = pass(raw, w, h, Math.max(.5, 2.5 * unit)); gl.deleteTexture(raw); B = pass(A, w >> 1, h >> 1, Math.max(.5, 3.5 * unit));
      [A, B].forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); });
    },
    draw(cx, cy, sx, sy, a, b, px, w, ink) {
      const u = glass.u, d = 1 - a * a - b * b; gl.viewport(0, 0, cv.width, cv.height); gl.useProgram(glass.p); gl.uniform1i(u.A, 0); gl.uniform1i(u.B, 1); gl.uniform1f(u.z, 1.5);
      gl.uniform2f(u.c, cx, cy); gl.uniform2f(u.s, sx, sy); gl.uniformMatrix2fv(u.N, false, [(1 - a) / d, -b / d, -b / d, (1 + a) / d]); gl.uniform1f(u.e, px); gl.uniform1f(u.k, ink); gl.uniform3fv(u.w, w);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}

function lens() {
  const stage = $(".kt-stage"), el = $(".kt-lens"), bar = $("input", el), goal = $(".kt-goal"), box = $(".kt-run"), run = $("img", box), top = [$(".kt-name img"), $(".kt-new")], mat = $(".kt-mat"), seg = $(".kt-seg", mat);
  const cv = document.createElement("canvas"), mini = document.createElement("canvas"), w = [0, 1, 0]; let gl = null, grid = null;
  let R = 0, W = 1, H = 1, M = 0, hx = 0, hy = 0, gx = 0, gy = 0;  // 半径、舞台宽高、底图四周多留的边、起点圆心、终点相对起点
  let x = 0, y = 0, vx = 0, vy = 0, tx = 0, ty = 0, K = 130, C = 15, a = 0, b = 0, va = 0, vb = 0, ink = 0, m = 1;  // 位置弹簧、形变弹簧、明暗、材质
  let held = false, touched = false, picked = false, docked = false, path = null;

  function size() {
    const r = R, c = getComputedStyle(goal), was = docked; W = stage.offsetWidth; H = stage.offsetHeight; R = el.offsetWidth / 2; M = R / 2; hx = el.offsetLeft + R; hy = el.offsetTop + R; gx = parseFloat(c.left) + R - hx; gy = parseFloat(c.top) + R - hy;
    const q = r ? R / r : 1; [tx, ty] = was ? [gx, gy] : hold(tx * q, ty * q); x = tx; y = ty; vx = vy = 0;
    const s = Math.min(devicePixelRatio, 1100 / (3 * R)); cv.width = cv.height = Math.round(3 * R * s);
  }
  const hold = (px, py) => [clamp(px, R * .7 - hx, W - R * .7 - hx), clamp(py, R * .6 - hy, H - R * .7 - hy)];
  // 玻璃折射的底图：标题、NEW、跑道图和虚线圈，按页面上的位置画进一张画布
  function paper() {
    const s = Math.min(devicePixelRatio, Math.sqrt(2.1e6 / ((W + 2 * M) * (H + 2 * M)))), p = document.createElement("canvas"), g = p.getContext("2d"); p.width = Math.round((W + 2 * M) * s); p.height = Math.round((H + 2 * M) * s);
    const at = (n) => { let l = 0, t = 0; for (let i = n; i && i !== stage; i = i.offsetParent) { l += i.offsetLeft; t += i.offsetTop; } return [l, t, n.offsetWidth, n.offsetHeight]; };
    g.fillStyle = "#111"; g.fillRect(0, 0, p.width, p.height); g.setTransform(s, 0, 0, s, M * s, M * s); g.imageSmoothingQuality = "high";
    const [l, t, bw, bh] = at(box), k = Math.max(bw / run.naturalWidth, bh / run.naturalHeight), iw = run.naturalWidth * k, ih = run.naturalHeight * k;
    g.save(); g.beginPath(); if (g.roundRect) g.roundRect(l, t, bw, bh, R * .28); else g.rect(l, t, bw, bh); g.clip(); g.drawImage(run, l + (bw - iw) / 2, t + (bh - ih) / 2, iw, ih); g.restore();
    top.forEach((i) => g.drawImage(i, ...at(i)));
    g.strokeStyle = "#fff"; g.lineWidth = R * .02; g.setLineDash([R * .06, R * .0596]); g.beginPath(); g.arc(hx + gx, hy + gy, R * .99, 0, 7); g.stroke();
    // 一张很小的明暗图：「常规」要看底下是亮是暗，决定用浅的还是深的
    mini.width = 64; mini.height = Math.max(1, Math.round(64 * H / W)); const n = mini.getContext("2d", { willReadFrequently: true }); n.imageSmoothingQuality = "high"; n.drawImage(p, M * s, M * s, W * s, H * s, 0, 0, mini.width, mini.height);
    const d = n.getImageData(0, 0, mini.width, mini.height).data; grid = new Float32Array(d.length / 4); for (let i = 0; i < grid.length; i++) grid[i] = (.3 * d[i * 4] + .59 * d[i * 4 + 1] + .11 * d[i * 4 + 2]) / 255;
    if (gl) gl.load(p, s * R / 200);
  }
  function bright() {
    if (!grid) return 0; const u = W / mini.width; let n = 0, t = 0;
    for (let j = 0; j < mini.height; j++) for (let i = 0; i < mini.width; i++) if (((i + .5) * u - hx - x) ** 2 + ((j + .5) * u - hy - y) ** 2 < R * R) { n++; t += grid[j * mini.width + i]; }
    const q = clamp((n ? t / n : 0) / .2 - 1.1, 0, 1); return q * q * (3 - 2 * q);
  }
  function paint() {
    const d = devicePixelRatio, px = Math.round(x * d) / d, py = Math.round(y * d) / d; el.style.transform = `translate(${px}px,${py}px)`;
    if (gl) gl.draw((hx + px + M) / (W + 2 * M), (hy + py + M) / (H + 2 * M), R / (W + 2 * M), R / (H + 2 * M), a, b, 3 / cv.width, w, ink);
    el.classList.toggle("ink", m === 0 && ink > .5);
    const far = Math.hypot(x - gx, y - gy) / R; if (docked ? far > .3 : far < .08) goal.classList.toggle("hit", docked = !docked);
  }
  const go = loop((dt) => {
    if (path) path(dt);
    const lit = bright(), e = calm ? 1 : 1 - Math.exp(-dt * 10);
    if (calm) { x = tx; y = ty; } else for (let n = Math.ceil(dt / .004), h = dt / n; n--;) {
      vx += (K * (tx - x) - C * vx) * h; vy += (K * (ty - y) - C * vy) * h; x += vx * h; y += vy * h;
      const v2 = vx * vx + vy * vy, f = v2 > 1 ? Math.min(.13, Math.sqrt(v2) / (R * 40)) / v2 : 0;  // 顺着移动的方向拉长，停下来晃两下
      va += (170 * (f * (vx * vx - vy * vy) - a) - 11 * va) * h; vb += (170 * (f * 2 * vx * vy - b) - 11 * vb) * h; a += va * h; b += vb * h;
    }
    w.forEach((v, i) => { w[i] = v + ((i === m) - v) * e; }); ink += (lit - ink) * e;
    const on = path || Math.hypot(tx - x, ty - y) > .15 || Math.hypot(vx, vy) > 3 || Math.abs(a) + Math.abs(b) > .0015 || Math.abs(va) + Math.abs(vb) > .02 || 1 - w[m] > .004 || Math.abs(lit - ink) > .01;
    if (!on) { x = tx; y = ty; vx = vy = a = b = va = vb = 0; w.forEach((_, i) => { w[i] = +(i === m); }); ink = lit; }
    paint(); return on;
  });
  const to = (px, py, k = 130, c = 15) => { [tx, ty] = hold(px, py); K = k; C = c; bar.value = Math.round(clamp((tx * gx + ty * gy) / (gx * gx + gy * gy), 0, 1) * 100); go(); };
  const mine = () => { touched = true; path = null; el.classList.add("used"); };
  const pick = (k) => { m = k; press(seg, k); swap(mat, k); el.dataset.m = k; go(); };

  // 拖动。点一下（没有拖开）就在起点和虚线圈之间来回；键盘用左右键
  let ox = 0, oy = 0, sx = 0, sy = 0, moved = false;
  el.addEventListener("pointerdown", (e) => { if (e.button) return; el.setPointerCapture(e.pointerId); held = true; moved = false; path = null; sx = e.clientX; sy = e.clientY; ox = sx - x; oy = sy - y; el.classList.add("drag"); });
  el.addEventListener("pointermove", (e) => { if (!held || (!moved && Math.hypot(e.clientX - sx, e.clientY - sy) < 5)) return; moved = true; mine(); to(e.clientX - ox, e.clientY - oy, 900, 60); });
  const drop = (e) => {
    if (!held) return; held = false; el.classList.remove("drag");
    if (!moved) { if (e.type === "pointerup") { mine(); if (docked) to(0, 0); else to(gx, gy); } }
    else if (Math.hypot(tx - gx, ty - gy) < R * .6) to(gx, gy); else to(tx, ty);
  };
  ["pointerup", "pointercancel"].forEach((t) => el.addEventListener(t, drop));
  bar.addEventListener("input", () => { mine(); const v = bar.value / 100; to(gx * v, gy * v); });
  $$("button", seg).forEach((n, k) => n.addEventListener("click", () => { picked = true; pick(k); }));

  const build = () => { size(); try { paper(); } catch (e) { gl = null; el.classList.remove("gl"); } ink = bright(); paint(); };
  Promise.all([run, ...top].map((i) => { i.loading = "eager"; return i.decode(); })).then(() => {
    try { gl = glaze(cv); } catch (e) { console.warn(e); }
    build(); el.dataset.m = m;
    if (gl) { el.prepend(cv); el.classList.add("gl"); cv.addEventListener("webglcontextlost", () => { gl = null; el.classList.remove("gl"); cv.remove(); }); }
    let last = W + "x" + H, id = 0; const again = () => { clearTimeout(id); id = setTimeout(build, 120); };
    new ResizeObserver(() => { const n = stage.offsetWidth + "x" + stage.offsetHeight; if (n !== last) { last = n; again(); } }).observe(stage);
    run.addEventListener("load", again);  // 转屏时换成另一张跑道图
    // 演示：滑到虚线圈里，再把三种材质换一遍
    demo(box, .5, "hero", async () => {
      await wait(1300); if (touched) return;
      await new Promise((ok) => { let t = 0; K = 500; C = 45; path = (dt) => { t += dt / 1.7; const n = Math.min(1, t), v = (1 - Math.cos(Math.PI * n)) / 2; tx = gx * v; ty = gy * v - Math.sin(Math.PI * n) * R * .3; if (t > 1.3) { path = null; K = 130; C = 15; bar.value = 100; } }; go(); const id = setInterval(() => { if (!path) { clearInterval(id); ok(); } }, 80); });
      for (const k of [0, 2, 1]) { if (touched || picked) return; pick(k); await wait(1500); }
    });
  }).catch(() => {});
}

/* ---- 楼层高度：拖到哪一档附近就停在哪一档 ---- */
function floor() {
  const card = $(".kt-size"), fr = $(".kt-fr", card), grip = $(".kt-grip", card), bar = $("input", grip), num = $(".kt-num", card), [wh, ra] = $$(".kt-ra span", card), plat = $$(".kt-pf button", card), tick = $$(".kt-tk i", card), T = tick.map((i) => +i.textContent);
  let h = 484, v = 0, to = 484, w = 363, vw = 0, tw = 363, k = T.indexOf(484), held = false, touched = false, y0 = 0, h0 = 0;
  const near = (y) => T.reduce((a, t, i) => (Math.abs(t - y) < Math.abs(T[a] - y) ? i : a), 0);
  const show = () => {
    const c = tick[k].classList.contains("c"); $("b", num).textContent = T[k]; num.classList.toggle("c", c); tick.forEach((i, n) => i.classList.toggle("on", n === k));
    wh.textContent = `${tw} × ${T[k]}`; ra.textContent = tick[k].dataset.r; [[363, 2], [375, 3]].forEach(([a, n], i) => { $("b", plat[i]).textContent = `${a * n} × ${T[k] * n}`; });
    bar.value = k; bar.setAttribute("aria-valuetext", `${tw} × ${T[k]}`);
  };
  const go = loop((dt) => {
    const S = held ? 900 : 230, D = held ? 60 : 22;
    if (calm) { h = to; w = tw; } else for (let n = Math.ceil(dt / .004), s = dt / n; n--;) { v += (S * (to - h) - D * v) * s; h += v * s; vw += (230 * (tw - w) - 22 * vw) * s; w += vw * s; }
    const on = Math.abs(to - h) > .1 || Math.abs(v) > 2 || Math.abs(tw - w) > .05 || Math.abs(vw) > 1; if (!on) { h = to; w = tw; v = vw = 0; }
    card.style.setProperty("--h", clamp(h, 20, 645).toFixed(2)); card.style.setProperty("--w", clamp(w, 340, 375).toFixed(2));
    const n = near(h); if (n !== k) { k = n; show(); } return on;
  });
  const set = (y) => { to = y; go(); };
  grip.addEventListener("pointerdown", (e) => { if (e.button) return; grip.setPointerCapture(e.pointerId); held = touched = true; y0 = e.clientY; h0 = to; grip.classList.add("drag"); });
  grip.addEventListener("pointermove", (e) => { if (!held) return; const y = clamp(h0 + (e.clientY - y0) * 645 / fr.offsetHeight, 33, 645), n = T[near(y)]; set(n + (y - n) * .4); });
  ["pointerup", "pointercancel"].forEach((t) => grip.addEventListener(t, () => { if (!held) return; held = false; grip.classList.remove("drag"); set(T[near(to)]); }));
  fr.addEventListener("click", (e) => { if (e.target.closest(".kt-grip")) return; touched = true; set(T[near((e.clientY - fr.getBoundingClientRect().top) * 645 / fr.offsetHeight)]); });
  bar.addEventListener("input", () => { touched = true; set(T[bar.value]); });
  plat.forEach((b, i) => b.addEventListener("click", () => { tw = i ? 375 : 363; card.classList.toggle("jd", !!i); plat.forEach((p, n) => p.setAttribute("aria-pressed", n === i)); show(); go(); }));
  demo(fr, .75, "spec", async () => { await wait(700); for (const y of [240, 645, 363, 484]) { if (touched) return; set(y); await wait(900); } });
}

/* ---- 蒙层三档、玻璃分层的品牌色 ---- */
function picks() {
  const veil = $(".kt-mask"), seg = $(".kt-seg", veil), im = $$(".kt-mk img", veil), lay = $(".kt-lay"), dots = $(".kt-dots", lay);
  const one = (card, box, order, set) => { let touched = false; $$("button", box).forEach((b, k) => b.addEventListener("click", () => { touched = true; set(k); })); demo(card, .6, "spec", async () => { await wait(400); for (const k of order) { if (touched) return; set(k); await wait(1100); } }); };
  one($(".kt-mk"), seg, [0, 1, 2, 1], (k) => { press(seg, k); swap(veil, k); im.forEach((i, n) => i.classList.toggle("on", n === k)); });
  one(lay, dots, [1, 2, 0], (k) => { press(dots, k); lay.style.setProperty("--b", $$("button", dots)[k].style.getPropertyValue("--c")); });
}

/* ---- 说明目录（电脑上）：没人碰时自己往下翻一遍，指着就停，点过不再翻 ---- */
function docs() {
  const list = $(".kt-dl"), li = $$("li", list), wide = matchMedia("(min-width:821px)"); let k = 0, id = 0, aim = 0, seen = false, over = false, done = calm;
  const set = (n) => { k = n; li.forEach((l, i) => { l.classList.toggle("on", i === n); $("button", l).toggleAttribute("aria-current", i === n); }); };
  const run = () => {
    clearTimeout(id); const on = seen && !over && !done && wide.matches && !document.hidden; list.classList.toggle("kt-auto", on);
    if (on) id = setTimeout(() => { done = k === li.length - 1; set(done ? 0 : k + 1); run(); }, 4200);  // 和 kit.css 里进度线的时长一致
  };
  li.forEach((l, i) => {
    const b = $("button", l); b.addEventListener("click", () => { done = true; set(i); run(); }); b.addEventListener("focus", () => { if (b.matches(":focus-visible")) { done = true; set(i); run(); } });
    b.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") aim = setTimeout(() => set(i), 90); }); b.addEventListener("pointerleave", () => clearTimeout(aim));
  });
  list.addEventListener("pointerenter", () => { over = true; run(); }); list.addEventListener("pointerleave", () => { over = false; run(); });
  document.addEventListener("visibilitychange", run); wide.addEventListener("change", run);
  new IntersectionObserver((es) => { seen = es[es.length - 1].isIntersecting; run(); }, { threshold: .5 }).observe($(".kt-dg"));
}

export function mount(quiet) { calm = quiet; [lens, floor, picks, docs].forEach((f) => { try { f(); } catch (e) { console.warn("kit:", e); } }); }
