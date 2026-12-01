// 首页粒子背景：浣熊 Logo 点阵随滚动拆解重组，鼠标视差与排斥。
// 纯 Canvas 2D，无依赖。离开首页时自动销毁。
(() => {
  if (window.__pimParticles) return;

  // 与 assets/logo.svg 的路径一致（evenodd：眼睛镂空）
  const LOGO_PATHS = [
    "M 383.8 323.6 C 318.6 346.5 259.7 389.2 221.7 447.3 C 188.2 389.2 162.9 318.9 178.8 252.0 C 181.2 246.3 184.4 240.9 189.5 237.3 C 193.0 234.5 197.3 233.3 201.5 232.1 C 271.2 234.9 333.1 279.0 383.8 323.6 Z",
    "M 640.2 323.6 C 690.9 279.0 752.8 234.9 822.5 232.1 C 826.7 233.3 831.0 234.5 834.5 237.3 C 839.6 240.9 842.8 246.3 845.2 252.0 C 861.1 318.9 835.8 389.2 802.3 447.3 C 764.3 389.2 705.4 346.5 640.2 323.6 Z",
    "M 477.1 599.9 C 420.4 618.2 348.1 664.2 361.8 733.0 C 364.0 741.0 366.5 749.1 371.2 756.0 C 375.0 763.6 382.5 770.4 386.4 776.9 C 294.9 744.6 215.6 679.1 164.6 597.0 C 220.4 512.2 362.7 399.5 454.2 495.0 C 464.2 510.1 470.3 527.4 473.8 545.0 C 477.3 563.0 479.3 581.7 477.1 599.9 Z M 356.5 515.0 C 382.9 513.3 416.3 528.1 419.9 557.0 C 420.5 571.2 406.2 580.0 393.5 581.0 C 367.1 582.6 335.2 567.1 330.5 539.0 C 329.8 524.8 343.9 516.2 356.5 515.0 Z",
    "M 546.9 599.9 C 544.7 581.7 546.7 563.0 550.2 545.0 C 553.7 527.4 559.8 510.1 569.8 495.0 C 661.3 399.5 803.6 512.2 859.4 597.0 C 808.4 679.1 729.1 744.6 637.6 776.9 C 641.5 770.4 649.0 763.6 652.8 756.0 C 657.5 749.1 660.0 741.0 662.2 733.0 C 675.9 664.2 603.6 618.2 546.9 599.9 Z M 667.5 515.0 C 680.1 516.2 694.2 524.8 693.5 539.0 C 688.8 567.1 656.9 582.6 630.5 581.0 C 617.8 580.0 603.5 571.2 604.1 557.0 C 607.7 528.1 641.1 513.3 667.5 515.0 Z",
    "M 510.5 695.0 C 532.3 696.7 559.7 696.1 573.7 716.0 C 575.4 719.5 575.6 723.3 576.5 727.0 C 571.1 756.3 547.0 784.4 517.5 791.0 C 499.1 793.2 481.8 782.6 470.5 769.0 C 459.5 757.4 449.1 743.4 447.5 727.0 C 450.9 697.3 487.8 697.2 510.5 695.0 Z",
  ];
  const SECTION_SELECTOR = '[class*="st-key-home-sec-"]';
  let INK = "24, 24, 27"; // 粒子颜色，随深色 / 浅色切换

  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const isMobile = matchMedia("(max-width: 768px), (pointer: coarse)").matches;
  const N = isMobile ? 900 : 2600;
  const physics = !isMobile && !reduceMotion;

  const rand = (a, b) => a + Math.random() * (b - a);
  const smooth = (t) => t * t * (3 - 2 * t);
  const lerp = (a, b, t) => a + (b - a) * t;

  // ---------- 目标形态：每个形态 N 个 [x, y, z]，范围约 [-1, 1] ----------
  // 在离屏画布上画出图形，按像素采样出 N 个点（45% 取边缘，轮廓更清晰）；返回 [x, y]，x ∈ [-1, 1]
  function sampleMask(W, H, draw) {
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const g = c.getContext("2d");
    draw(g);
    const data = g.getImageData(0, 0, W, H).data;
    const on = (x, y) => x >= 0 && y >= 0 && x < W && y < H && data[(y * W + x) * 4 + 3] > 128;
    const fill = [], edge = [];
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (!on(x, y)) continue;
      (on(x + 1, y) && on(x - 1, y) && on(x, y + 1) && on(x, y - 1) ? fill : edge).push([x, y]);
    }
    if (!fill.length && !edge.length) edge.push([W / 2, H / 2]);
    const pts = [];
    for (let i = 0; i < N; i++) {
      const src = (Math.random() < 0.45 && edge.length) || !fill.length ? edge : fill;
      const [px, py] = src[(Math.random() * src.length) | 0];
      pts.push([(px / W) * 2 - 1, -((py / H) * 2 - 1) * (H / W)]);
    }
    return pts;
  }

  function raccoon() { // 网站标题屏（第二屏）：浣熊 Logo
    const W = 480, H = Math.round(W * 568 / 704);
    return sampleMask(W, H, (g) => {
      g.scale(W / 704, H / 568);
      g.translate(-160, -228);
      for (const d of LOGO_PATHS) g.fill(new Path2D(d), "evenodd");
    }).map(([x, y]) =>
      // 沿 x 方向弯出弧度 + 少量厚度，形成立体感
      [x * 0.82, y * 0.82, 0.3 * Math.cos(x * 1.4) - 0.2 + rand(-0.04, 0.04)]);
  }

  function chat() { // AI 服务：对话气泡（描边）+ “AI” 字样 + 右上角星光
    const W = 460, H = 360;
    return sampleMask(W, H, (g) => {
      g.lineWidth = 13;
      g.lineJoin = "round";
      const l = 30, t = 70, r = 390, b = 290, k = 46;
      g.beginPath();
      g.moveTo(l + k, t);
      g.arcTo(r, t, r, b, k); g.arcTo(r, b, l, b, k);
      g.lineTo(170, b); g.lineTo(105, 342); g.lineTo(105, b);
      g.arcTo(l, b, l, t, k); g.arcTo(l, t, r, t, k);
      g.closePath(); g.stroke();
      g.font = 'bold 150px "Helvetica Neue", Helvetica, Arial, sans-serif';
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillText("AI", (l + r) / 2, (t + b) / 2 + 8);
      // 星光先挖空周围的描边，再画四角星
      const star = (x, y, R) => {
        g.beginPath(); g.moveTo(x, y - R);
        g.quadraticCurveTo(x, y, x + R, y); g.quadraticCurveTo(x, y, x, y + R);
        g.quadraticCurveTo(x, y, x - R, y); g.quadraticCurveTo(x, y, x, y - R);
        g.closePath(); g.fill();
      };
      g.globalCompositeOperation = "destination-out";
      g.beginPath(); g.arc(388, 72, 62, 0, Math.PI * 2); g.fill();
      g.globalCompositeOperation = "source-over";
      star(388, 72, 58);
    }).map(([x, y]) => {
      // 气泡内部只有「AI」两个字，落在这个范围里的粒子做流光；第 4 个值是它在流光里的位置（约 0..1，略带倾斜），其余为 -1
      const ai = Math.abs(x + 0.087) < 0.64 && Math.abs(y) < 0.38;
      return [x * 0.95, y * 0.95, rand(-0.06, 0.06), ai ? (x + 0.6 - y * 0.25) / 1.05 : -1];
    });
  }

  function grid() { // 表格转化：表格框线（横线 + 竖线），按线长分配粒子
    const rows = 9, cols = 6, nh = Math.round(N * 0.7), pts = [];
    for (let i = 0; i < N; i++) {
      if (i < nh) pts.push([rand(-0.9, 0.9), ((i % rows) / (rows - 1)) * 1.1 - 0.55, rand(-0.01, 0.01)]);
      else pts.push([(((i - nh) % cols) / (cols - 1)) * 1.8 - 0.9, rand(-0.55, 0.55), rand(-0.01, 0.01)]);
    }
    return pts;
  }

  function sphere() { // 图片压缩：致密球体
    const pts = [], ga = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < N; i++) {
      const y = 1 - (i / (N - 1)) * 2, r = Math.sqrt(1 - y * y), th = ga * i, R = rand(0.52, 0.6);
      pts.push([Math.cos(th) * r * R, y * R, Math.sin(th) * r * R]);
    }
    return pts;
  }

  function ring() { // 智能扩图：向外扩开的圆环
    const pts = [];
    for (let i = 0; i < N; i++) {
      const a = rand(0, Math.PI * 2), b = rand(0, Math.PI * 2);
      const R = i % 3 === 0 ? rand(0.95, 1.15) : 0.8, r = 0.07;
      pts.push([(R + r * Math.cos(b)) * Math.cos(a), (R + r * Math.cos(b)) * Math.sin(a), r * Math.sin(b)]);
    }
    return pts;
  }

  function photo() { // 素材生成：图片图标（相框 + 太阳 + 山峦）
    const W = 400, H = 300;
    return sampleMask(W, H, (g) => {
      g.lineWidth = 14;
      g.lineJoin = "round";
      g.strokeRect(24, 24, W - 48, H - 48);
      g.beginPath(); g.arc(288, 98, 30, 0, Math.PI * 2); g.fill();
      g.beginPath();
      g.moveTo(40, H - 40); g.lineTo(150, 120); g.lineTo(225, 205);
      g.lineTo(265, 165); g.lineTo(W - 40, H - 40); g.closePath(); g.fill();
    }).map(([x, y]) => [x * 0.9, y * 0.9, rand(-0.05, 0.05)]);
  }

  function glyphs() { // 品牌字体：“Aa”字形
    const W = 480, H = 260;
    return sampleMask(W, H, (g) => {
      g.font = 'bold 210px "Helvetica Neue", Helvetica, Arial, sans-serif';
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillText("Aa", W / 2, H / 2 + 8);
    }).map(([x, y]) => [x * 0.95, y * 0.95, rand(-0.07, 0.07)]);
  }

  function bars() { // 数据统计：柱状图
    const H = [0.45, 0.8, 0.6, 1.1, 0.9], pts = [];
    for (let i = 0; i < N; i++) {
      const k = i % H.length, x0 = -0.8 + k * 0.4;
      pts.push([x0 + rand(-0.12, 0.12), -0.6 + rand(0, H[k] * 1.2), rand(-0.12, 0.12)]);
    }
    return pts;
  }

  // 顺序与首页章节一致（modules/mod_home.py 的 SECTIONS，第二个是网站标题屏的浣熊 Logo）
  const SHAPES = [chat(), raccoon(), grid(), sphere(), ring(), photo(), glyphs(), bars()];
  // 每个章节的视角 [绕 X, 绕 Y]
  const VIEWS = [[0.12, -0.28], [0.12, -0.2], [0.5, 0.3], [0.25, 0.0], [0.15, 0.45], [0.18, 0.35], [0.1, -0.3], [0.2, -0.45]];

  const P = Array.from({ length: N }, (_, i) => {
    const s = SHAPES[0][i];
    const sv = [rand(-1, 1), rand(-1, 1), rand(-1, 1)];
    const len = Math.hypot(...sv) || 1;
    return {
      x: s[0], y: s[1], z: s[2], vx: 0, vy: 0, vz: 0,
      dx: 0, dy: 0, ddx: 0, ddy: 0, // 鼠标排斥的屏幕偏移
      scatter: sv.map((v) => (v / len) * rand(0.4, 1.0)),
      phase: rand(0, Math.PI * 2),
      size: rand(0.6, 1.4),
    };
  });

  // ---------- DOM ----------
  const canvas = document.createElement("canvas");
  canvas.setAttribute("aria-hidden", "true");
  canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:0;pointer-events:none;";
  const host = document.querySelector('[data-testid="stApp"]') || document.body;
  host.prepend(canvas);
  const ctx = canvas.getContext("2d");

  const dots = document.createElement("nav");
  dots.setAttribute("aria-label", "章节");
  dots.style.cssText = "position:fixed;right:24px;top:50%;transform:translateY(-50%);z-index:5;display:flex;flex-direction:column;gap:10px;";
  host.append(dots);

  const sprite = document.createElement("canvas"); // 带光晕的粒子贴图
  sprite.width = sprite.height = 64;
  const sg = sprite.getContext("2d");
  function paintSprite() {
    INK = document.documentElement.dataset.theme === "dark" ? "244, 244, 245" : "24, 24, 27";
    const grad = sg.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, `rgba(${INK},1)`);
    grad.addColorStop(0.22, `rgba(${INK},0.9)`);
    grad.addColorStop(0.45, `rgba(${INK},0.18)`);
    grad.addColorStop(1, `rgba(${INK},0)`);
    sg.clearRect(0, 0, 64, 64);
    sg.fillStyle = grad;
    sg.fillRect(0, 0, 64, 64);
  }
  // 气泡里「AI」的流光贴图：颜色直接取 home.css 的 --ai-1…5，与左边标题的「AI」一致
  const AI_STEPS = 48, AI_PERIOD = 7;
  let aiSprites = [];
  function paintAi() {
    const css = getComputedStyle(document.documentElement);
    const hex = [1, 2, 3, 4, 5].map((k) => css.getPropertyValue(`--ai-${k}`).trim());
    if (hex.some((h) => !/^#[0-9a-f]{6}$/i.test(h))) { aiSprites = []; return; } // 样式还没加载好，下一帧再试
    const rgb = hex.map((h) => [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16)));
    aiSprites = Array.from({ length: AI_STEPS }, (_, k) => {
      const u = (k / AI_STEPS) * rgb.length, j = Math.floor(u), c0 = rgb[j], c1 = rgb[(j + 1) % rgb.length];
      const c = c0.map((v, m) => Math.round(lerp(v, c1[m], u - j))).join(",");
      const cv = document.createElement("canvas");
      cv.width = cv.height = 64;
      const g = cv.getContext("2d"), grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      grad.addColorStop(0, `rgba(${c},1)`);
      grad.addColorStop(0.28, `rgba(${c},0.95)`);
      grad.addColorStop(0.5, `rgba(${c},0.22)`);
      grad.addColorStop(1, `rgba(${c},0)`);
      g.fillStyle = grad;
      g.fillRect(0, 0, 64, 64);
      return cv;
    });
  }
  const repaint = () => { paintSprite(); paintAi(); };
  repaint();
  addEventListener("rako-theme", repaint);

  let W = 0, Hh = 0, DPR = 1;
  function resize() {
    DPR = Math.min(window.devicePixelRatio || 1, 2);
    W = innerWidth; Hh = innerHeight;
    canvas.width = W * DPR; canvas.height = Hh * DPR;
  }
  resize();
  addEventListener("resize", resize);

  const mouse = { x: 0, y: 0, nx: 0, ny: 0, active: false };
  const onMove = (e) => {
    mouse.x = e.clientX; mouse.y = e.clientY;
    mouse.nx = (e.clientX / W) * 2 - 1; mouse.ny = (e.clientY / Hh) * 2 - 1;
    mouse.active = true;
  };
  const onLeave = () => { mouse.active = false; };
  if (physics) {
    addEventListener("pointermove", onMove);
    document.addEventListener("pointerleave", onLeave);
  }

  // ---------- 滚动进度：根据各章节相对视口位置计算 0..章节数-1 ----------
  let sections = [];
  function progress() {
    sections = [...document.querySelectorAll(SECTION_SELECTOR)];
    if (sections.length < 2) return 0;
    // 章节停留时形态保持完整，只在离开章节的后半段过渡到下一个形态
    const line = Hh * 0.35, tops = sections.map((s) => s.getBoundingClientRect().top);
    for (let i = 0; i < tops.length - 1; i++) {
      if (line < tops[i + 1]) {
        const f = (line - tops[i]) / (tops[i + 1] - tops[i]);
        return i + Math.min(Math.max((f - 0.45) / 0.5, 0), 1);
      }
    }
    return tops.length - 1;
  }

  function syncDots(active) {
    if (dots.children.length !== sections.length) {
      dots.replaceChildren(...sections.map((s, i) => {
        const b = document.createElement("button");
        const label = s.querySelector("h1, h2")?.textContent || `第 ${i + 1} 屏`;
        b.setAttribute("aria-label", label); b.title = label;
        b.style.cssText = "width:6px;height:6px;padding:0;border:0;border-radius:3px;cursor:pointer;transition:all .5s cubic-bezier(.16,1,.3,1);";
        b.onclick = () => s.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth" });
        return b;
      }));
    }
    [...dots.children].forEach((b, i) => {
      const on = i === active;
      b.style.height = on ? "22px" : "6px";
      b.style.background = on ? `rgb(${INK})` : `rgba(${INK},0.25)`;
    });
  }

  // ---------- 主循环 ----------
  let rotX = VIEWS[0][0], rotY = VIEWS[0][1], seenHome = false, raf = 0;
  const started = performance.now();

  function destroy() {
    cancelAnimationFrame(raf);
    removeEventListener("resize", resize);
    removeEventListener("rako-theme", repaint);
    removeEventListener("pointermove", onMove);
    document.removeEventListener("pointerleave", onLeave);
    canvas.remove(); dots.remove();
    window.__pimParticles = null;
  }

  function frame(now) {
    // 离开首页（章节不在页面上）就销毁
    const onHome = !!document.querySelector(SECTION_SELECTOR);
    if (onHome) seenHome = true;
    else if (seenHome || now - started > 5000) return destroy();

    const time = now / 1000;
    const p = progress();
    const a = Math.floor(p), b = Math.min(a + 1, SHAPES.length - 1), t = smooth(p - a);
    const burst = Math.sin(Math.PI * t) * 0.7; // 过渡中段拆解
    syncDots(Math.round(p));

    // 视角：章节视角 + 轻微摆动 + 鼠标视差（阻尼跟随）
    const sway = reduceMotion ? 0 : Math.sin(time * 0.25) * 0.12;
    const tx = lerp(VIEWS[a][0], VIEWS[b][0], t) + (physics && mouse.active ? mouse.ny * 0.18 : 0);
    const ty = lerp(VIEWS[a][1], VIEWS[b][1], t) + sway + (physics && mouse.active ? mouse.nx * 0.3 : 0);
    rotX += (tx - rotX) * (reduceMotion ? 1 : 0.05);
    rotY += (ty - rotY) * (reduceMotion ? 1 : 0.05);
    const cX = Math.cos(rotX), sX = Math.sin(rotX), cY = Math.cos(rotY), sY = Math.sin(rotY);

    // 画布位置：桌面端在右侧视觉重心，移动端居中偏下并变淡
    const cx = isMobile ? W * 0.5 : W * 0.7;
    const cy = isMobile ? Hh * 0.8 : Hh * 0.54;
    const scale = isMobile ? W * 0.38 : Math.min(W * 0.24, Hh * 0.42);
    const fade = isMobile ? 0.6 : 1;

    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    ctx.clearRect(0, 0, W, Hh);
    const A = SHAPES[a], B = SHAPES[b], R = 120;
    // 「AI」流光：只在气泡形态下有颜色，滚动拆解时随之褪成普通粒子
    if (!aiSprites.length) paintAi();
    const aiMix = a === 0 && aiSprites.length ? 1 - t : 0;
    const aiClock = reduceMotion ? 0 : (time / AI_PERIOD) % 1;
    const sweep = reduceMotion ? -9 : (aiClock - 0.45) / 0.25 * 1.6 - 0.3; // 每圈扫过一次的高光

    for (let i = 0; i < N; i++) {
      const q = P[i];
      const drift = reduceMotion ? 0 : 0.012;
      const gx = lerp(A[i][0], B[i][0], t) + q.scatter[0] * burst + Math.sin(time * 0.7 + q.phase) * drift;
      const gy = lerp(A[i][1], B[i][1], t) + q.scatter[1] * burst + Math.cos(time * 0.6 + q.phase) * drift;
      const gz = lerp(A[i][2], B[i][2], t) + q.scatter[2] * burst;

      if (reduceMotion) { q.x = gx; q.y = gy; q.z = gz; }
      else { // 弹簧阻尼：平滑游向目标
        q.vx = (q.vx + (gx - q.x) * 0.05) * 0.84; q.x += q.vx;
        q.vy = (q.vy + (gy - q.y) * 0.05) * 0.84; q.y += q.vy;
        q.vz = (q.vz + (gz - q.z) * 0.05) * 0.84; q.z += q.vz;
      }

      // 旋转 + 透视投影
      const x1 = q.x * cY + q.z * sY, z1 = -q.x * sY + q.z * cY;
      const y2 = q.y * cX - z1 * sX, z2 = q.y * sX + z1 * cX;
      const f = 3.2 / (3.2 - z2);
      let sx = cx + x1 * scale * f, sy = cy - y2 * scale * f;

      if (physics) { // 鼠标排斥，带弹性回位
        if (mouse.active) {
          const ex = sx + q.dx - mouse.x, ey = sy + q.dy - mouse.y, d2 = ex * ex + ey * ey;
          if (d2 < R * R) {
            const d = Math.sqrt(d2) || 1, force = (1 - d / R) * 2.4;
            q.ddx += (ex / d) * force; q.ddy += (ey / d) * force;
          }
        }
        q.ddx = (q.ddx - q.dx * 0.06) * 0.86; q.dx += q.ddx;
        q.ddy = (q.ddy - q.dy * 0.06) * 0.86; q.dy += q.ddy;
        sx += q.dx; sy += q.dy;
      }

      // 景深：前大前亮，后小后暗；呼吸微光
      const depth = Math.min(Math.max((z2 + 1.2) / 2.4, 0), 1);
      const breath = reduceMotion ? 1 : 0.8 + 0.2 * Math.sin(time * 1.4 + q.phase);
      const near = physics && mouse.active ? Math.max(0, 1 - Math.hypot(sx - mouse.x, sy - mouse.y) / R) * 0.4 : 0;
      ctx.globalAlpha = Math.min(1, (0.12 + 0.6 * depth) * breath * fade + near);
      const s = (1.4 + 4.2 * depth) * q.size * f;
      const u = SHAPES[0][i][3], mix = u >= 0 ? aiMix : 0;
      if (!mix) { ctx.drawImage(sprite, sx - s, sy - s, s * 2, s * 2); continue; }
      const base = ctx.globalAlpha, shine = Math.max(0, 1 - Math.abs(u - sweep) / 0.16) * mix;
      if (mix < 1) { ctx.globalAlpha = base * (1 - mix); ctx.drawImage(sprite, sx - s, sy - s, s * 2, s * 2); }
      const k = Math.floor((((u + aiClock) % 1 + 1) % 1) * AI_STEPS), cs = s * (1.25 + 0.55 * shine);
      ctx.globalAlpha = Math.min(1, base * (2 + 0.8 * shine)) * mix;
      ctx.drawImage(aiSprites[k], sx - cs, sy - cs, cs * 2, cs * 2);
    }
    ctx.globalAlpha = 1;
    raf = requestAnimationFrame(frame);
  }

  window.__pimParticles = { destroy };
  raf = requestAnimationFrame(frame);
})();
