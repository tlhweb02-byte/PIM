// 首页粒子背景：文案左右交替，粒子跟着滚动横穿屏幕、边飞边换形态，停在文案对面；鼠标视差与排斥。
// WebGL 绘制（不支持时退回 Canvas 2D），无依赖。离开首页时自动销毁。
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
  let INK = [24, 24, 27]; // 粒子颜色，随深色 / 浅色切换

  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const isMobile = matchMedia("(max-width: 768px), (pointer: coarse)").matches;

  const canvas = document.createElement("canvas");
  const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, depth: false });
  const ctx = gl ? null : canvas.getContext("2d");
  // 粒子多而小才细腻（用户要求）；机器吃力时主循环会自动少画一部分
  const N = gl ? (isMobile ? 7000 : 20000) : (isMobile ? 3000 : 10000);
  const physics = !isMobile && !reduceMotion;

  const rand = (a, b) => a + Math.random() * (b - a);
  const smooth = (t) => t * t * (3 - 2 * t);
  const lerp = (a, b, t) => a + (b - a) * t;

  // 打乱每个形态的点，这样只画前 M 个时也是均匀变稀，不会缺一块
  const shuffle = (pts) => {
    for (let i = pts.length - 1; i > 0; i--) {
      const j = (Math.random() * (i + 1)) | 0;
      [pts[i], pts[j]] = [pts[j], pts[i]];
    }
    return pts;
  };

  // ---------- 目标形态：每个形态 N 个 [x, y, z]，范围约 [-1, 1] ----------
  // 在离屏画布上画出图形，按像素采样出 N 个点（45% 取边缘，轮廓更清晰）；返回 [x, y]，x ∈ [-1, 1]
  function sampleMask(W, H, draw) {
    const c = document.createElement("canvas");
    c.width = W; c.height = H;
    const g = c.getContext("2d");
    draw(g);
    const data = g.getImageData(0, 0, W, H).data;
    const on = (x, y) => x >= 0 && y >= 0 && x < W && y < H && data[(y * W + x) * 4 + 3] > 128;
    const inside = (x, y) => on(x + 1, y) && on(x - 1, y) && on(x, y + 1) && on(x, y - 1);
    const all = [], edge = [], raw = [], pts = [];
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (!on(x, y)) continue;
      all.push([x, y]);
      if (!inside(x, y)) edge.push([x, y]);
    }
    if (!all.length) all.push([W / 2, H / 2]);
    // 内部按小格子每格取一个点（位置带抖动），疏密均匀，不会一团一团的；轮廓另加三成
    const want = Math.round(N * (edge.length ? 0.7 : 1)), step = Math.sqrt(all.length / want);
    for (let y = 0; y < H; y += step) for (let x = 0; x < W; x += step) {
      const px = x + Math.random() * step, py = y + Math.random() * step;
      if (on(px | 0, py | 0)) raw.push([px, py]);
    }
    shuffle(raw).length = Math.min(raw.length, want);
    while (raw.length < N) {
      const from = edge.length ? edge : all, [px, py] = from[(Math.random() * from.length) | 0];
      raw.push([px + Math.random(), py + Math.random()]);
    }
    for (const [px, py] of raw) pts.push([(px / W) * 2 - 1, -((py / H) * 2 - 1) * (H / W)]);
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

  function radar() { // 环境检测：雷达盘（三圈刻度 + 十字线 + 扫描扇面 + 回波亮点）；第 4 个值为 1 的是扫描扇面，会一直转
    const pts = [], RING = [0.33, 0.62, 0.92], BLIP = [[0.5, 0.28], [-0.36, 0.55], [-0.6, -0.3], [0.2, -0.7]];
    for (let i = 0; i < N; i++) {
      const u = Math.random();
      let x, y, sw = 0;
      if (u < 0.3) { // 刻度圈：按周长分配
        const R = RING[Math.random() < 0.18 ? 0 : Math.random() < 0.4 ? 1 : 2] + rand(-0.008, 0.008), a = rand(0, Math.PI * 2);
        x = R * Math.cos(a); y = R * Math.sin(a);
      } else if (u < 0.36) { // 外圈短刻度
        const a = ((Math.random() * 72) | 0) / 72 * Math.PI * 2, R = rand(0.94, 1.0);
        x = R * Math.cos(a); y = R * Math.sin(a);
      } else if (u < 0.44) { // 十字线
        const v = rand(-0.92, 0.92), w = rand(-0.005, 0.005);
        [x, y] = Math.random() < 0.5 ? [v, w] : [w, v];
      } else if (u < 0.88) { // 扫描扇面：前沿最密，往后渐稀
        const a = Math.random() < 0.18 ? rand(-0.025, 0) : -1.15 * Math.random() ** 1.7, R = 0.92 * Math.sqrt(Math.random());
        x = R * Math.cos(a); y = R * Math.sin(a); sw = 1;
      } else { // 回波亮点和圆心
        const [bx, by] = u < 0.97 ? BLIP[(Math.random() * BLIP.length) | 0] : [0, 0], k = 0.035 * Math.sqrt(Math.random()), a = rand(0, Math.PI * 2);
        x = bx + k * Math.cos(a); y = by + k * Math.sin(a);
      }
      const r2 = x * x + y * y;
      pts.push([x * 0.95, y * 0.95, -0.12 * r2 + 0.06 + rand(-0.01, 0.01) + (sw ? 0.015 : 0), sw]);
    }
    return pts;
  }

  function puzzle() { // Figma 插件：拼图块（上、右凸起，左、下凹口），前后两面带厚度
    const W = 400, H = 400;
    return sampleMask(W, H, (g) => {
      g.fillRect(100, 100, 200, 200);
      g.beginPath(); g.arc(200, 82, 40, 0, Math.PI * 2); g.arc(318, 200, 40, 0, Math.PI * 2); g.fill();
      g.globalCompositeOperation = "destination-out";
      g.beginPath(); g.arc(100, 200, 34, 0, Math.PI * 2); g.arc(200, 300, 34, 0, Math.PI * 2); g.fill();
    }).map(([x, y]) => {
      const side = Math.random() < 0.78 ? (Math.random() < 0.5 ? 1 : -1) * 0.09 : rand(-0.09, 0.09);
      return [x * 1.15 - 0.05, y * 1.15 + 0.05, side + rand(-0.006, 0.006)];
    });
  }

  function cards() { // 作品集：三张作品卡片扇形叠放，最前一张带图片和文字行
    const W = 300, H = 400;
    const card = (content) => sampleMask(W, H, (g) => {
      g.lineWidth = 12; g.lineJoin = "round";
      g.beginPath(); g.roundRect(16, 16, 268, 368, 28); g.stroke();
      g.lineCap = "round"; content(g);
    });
    const text = (g, y, w) => { g.lineWidth = 10; g.beginPath(); g.moveTo(60, y); g.lineTo(60 + w, y); g.stroke(); };
    const back = card((g) => { text(g, 300, 170); text(g, 332, 110); });
    const mid = card((g) => { g.lineWidth = 9; g.strokeRect(50, 50, 200, 160); text(g, 270, 180); text(g, 304, 120); });
    const front = card((g) => {
      g.lineWidth = 9; g.strokeRect(48, 48, 204, 176);
      g.beginPath(); g.arc(200, 92, 18, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.moveTo(56, 216); g.lineTo(118, 132); g.lineTo(160, 182); g.lineTo(190, 156); g.lineTo(244, 216); g.closePath(); g.fill();
      text(g, 276, 180); text(g, 310, 140); text(g, 344, 90);
    });
    const nb = Math.round(N * 0.24), nm = Math.round(N * 0.28);
    const put = (pts, n, ang, dx, dy, z) => pts.slice(0, n).map(([x, y]) => {
      const c = Math.cos(ang), s = Math.sin(ang);
      x *= 0.56; y *= 0.56;
      return [x * c - y * s + dx, x * s + y * c + dy, z + rand(-0.015, 0.015)];
    });
    return [...put(back, nb, 0.24, -0.3, 0.04, -0.32), ...put(mid, nm, 0.08, -0.04, 0.01, -0.1), ...put(front, N - nb - nm, -0.08, 0.26, -0.03, 0.14)];
  }

  // 顺序与首页章节一致（modules/mod_home.py 的 SECTIONS，按顶部导航排；第二个是网站标题屏的浣熊 Logo）
  const POINTS = [chat(), raccoon(), radar(), photo(), sphere(), ring(), puzzle(), cards(), grid(), glyphs(), bars()].map(shuffle);
  const RADAR = 2, SWEEP = Uint8Array.from(POINTS[RADAR], (pt) => (pt[3] > 0 ? 1 : 0)); // 雷达扫描扇面上的粒子
  const SHAPES = POINTS.map((pts) => Float32Array.from({ length: N * 3 }, (_, k) => pts[(k / 3) | 0][k % 3]));
  const AI_U = Float32Array.from(POINTS[0], (pt) => pt[3]); // 「AI」字形里的粒子在流光中的位置，其余为 -1
  // 单数屏文案在右、粒子在左（与 home.css 的左右交替一致）
  const leftSide = (i) => i % 2 === 1;
  // 每个章节的视角 [绕 X, 绕 Y]：粒子在右时转向左边，在左时转向右边，始终朝着文案
  const VIEWS = [[0.12, -0.28], [0.12, 0.22], [0.62, -0.3], [0.18, 0.35], [0.25, -0.2], [0.15, 0.45], [0.35, -0.5], [0.15, 0.4], [0.5, -0.3], [0.1, 0.3], [0.2, -0.45]];

  // 常驻尘埃：每 11 颗拿 1 颗散在整屏、不参与变形，只随滚动缓缓上移，把前后两屏连成一片
  const isDust = (i) => i % 11 === 5;
  for (let i = 0; i < N; i++) if (isDust(i)) AI_U[i] = -1;

  // 粒子流：从右边气泡里的「AI」飞到左边标题的「AI」，把它从黑色点亮（用户要求）。每颗带几节拖尾，排在普通粒子后面一起画
  const K = reduceMotion ? 0 : isMobile ? 280 : 760, TAIL = 9, STREAM = K * TAIL;
  const aiIdx = []; // 起点只取前 35% 的粒子，自动少画时它们也一定在
  for (let i = 0; i < N * 0.35; i++) if (AI_U[i] >= 0) aiIdx.push(i);
  const U = new Float32Array(N + STREAM); // 大于 1.5 的是粒子流（减 2 为取色位置），始终上色
  U.set(AI_U);
  const flow = Array.from({ length: K }, (_, i) => {
    const src = aiIdx[(Math.random() * aiIdx.length) | 0];
    for (let m = 0; m < TAIL; m++) U[N + i * TAIL + m] = 2 + AI_U[src];
    return { src, t0: -1, on: false, dur: 1, x: 0, y: 0, u: Math.random(), v: Math.random(), bend: 0, wave: rand(0, Math.PI * 2), r: 0 };
  });

  const pos = Float32Array.from(SHAPES[0]), vel = new Float32Array(N * 3);
  const off = new Float32Array(N * 4); // 鼠标排斥：屏幕偏移 x、y 和它们的速度
  const scatter = new Float32Array(N * 3), phase = new Float32Array(N), bulk = new Float32Array(N);
  const lag = new Float32Array(N); // 每颗粒子动身早晚的随机量 0..1
  for (let i = 0; i < N; i++) {
    lag[i] = Math.random();
    const sv = [rand(-1, 1), rand(-1, 1), rand(-1, 1)], k = rand(0.4, 1.0) / (Math.hypot(...sv) || 1);
    sv.forEach((v, m) => { scatter[i * 3 + m] = v * k; });
    phase[i] = rand(0, Math.PI * 2);
    bulk[i] = 0.7 + 0.7 * Math.random() ** 2; // 多数很细，少数略大，有层次
  }

  // ---------- DOM ----------
  canvas.setAttribute("aria-hidden", "true");
  canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:0;pointer-events:none;";
  const host = document.querySelector('[data-testid="stApp"]') || document.body;
  host.prepend(canvas);

  // 右侧章节圆点：所有圆点共用一个选中胶囊（2026-12-04，界面连续性规范的模式 g，用户要求）。
  // 圆点 6px、间距 10px，选中位空出 16px 放 6×22 的胶囊（与原来选中点变高时的静止画面逐像素一致）；
  // 圆点和胶囊都只改 transform，不再给 height 做动画。样式里的点击区在 home.css
  const DOT = 6, STEP = 16, CAP = 22, OPEN = CAP - DOT;
  const dots = document.createElement("nav");
  dots.setAttribute("aria-label", "章节");
  dots.style.cssText = `position:fixed;right:24px;top:50%;width:${DOT}px;transform:translateY(-50%);z-index:5;`;
  const cap = document.createElement("div");
  cap.setAttribute("aria-hidden", "true");
  cap.style.cssText = `position:absolute;left:0;top:0;width:${DOT}px;height:${CAP}px;border-radius:3px;pointer-events:none;z-index:1;transform-origin:50% 0;`;
  host.append(dots);

  // 颜色：粒子本色随主题；气泡里的「AI」流光取 home.css 的 --ai-1…5，与左边标题的「AI」一致
  const AI_PERIOD = 7, ink = (a) => `rgba(${INK},${a})`;
  let aiRgb = null;
  function paint() {
    INK = document.documentElement.dataset.theme === "dark" ? [244, 244, 245] : [24, 24, 27];
    const css = getComputedStyle(document.documentElement);
    const hex = [1, 2, 3, 4, 5].map((k) => css.getPropertyValue(`--ai-${k}`).trim());
    aiRgb = hex.every((h) => /^#[0-9a-f]{6}$/i.test(h)) // 样式还没加载好就先不上色，下一帧再试
      ? hex.map((h) => [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16))) : null;
  }
  paint();
  addEventListener("rako-theme", paint);

  // ---------- WebGL：每个粒子一个圆点，动态数据为 x、y、半径、透明度 ----------
  const live = new Float32Array((N + STREAM) * 4);
  const VERT = `#version 300 es
    in vec4 p; in float u;
    uniform vec2 res; uniform float dpr, aiMix, clock, sweep, colored; uniform vec3 ink; uniform vec3 pal[5];
    out vec4 col; out float px;
    void main() {
      bool fly = u > 1.5; float v = fly ? u - 2.0 : u;
      float m = fly ? colored : u < -0.5 ? 0.0 : aiMix;
      float shine = fly ? 0.0 : max(0.0, 1.0 - abs(v - sweep) / 0.16) * m;
      float k = fract(v + clock) * 5.0; int j = int(k) % 5;
      vec3 c = mix(ink, mix(pal[j], pal[(j + 1) % 5], fract(k)), m);
      float a = min(1.0, p.w * (1.0 + m * (0.7 + 0.6 * shine)));
      px = p.z * 2.0 * dpr * (1.0 + m * (0.1 + 0.4 * shine));
      // 小于 1.6 个物理像素的点改为变淡，避免闪烁
      if (px < 1.6) { a *= px * px / 2.56; px = 1.6; }
      col = vec4(c * a, a);
      gl_Position = vec4(p.x / res.x * 2.0 - 1.0, 1.0 - p.y / res.y * 2.0, 0.0, 1.0);
      gl_PointSize = px + 1.0;
    }`;
  const FRAG = `#version 300 es
    precision mediump float;
    in vec4 col; in float px; out vec4 o;
    void main() {
      float r = length(gl_PointCoord - 0.5) * (px + 1.0);
      o = col * clamp((px + 1.0) * 0.5 - r, 0.0, 1.0);
    }`;
  let loc = null, buf = null;
  function initGl() {
    const prog = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, text); gl.compileShader(sh); gl.attachShader(prog, sh);
    }
    gl.bindAttribLocation(prog, 0, "p"); gl.bindAttribLocation(prog, 1, "u");
    gl.linkProgram(prog); gl.useProgram(prog);
    loc = Object.fromEntries(["res", "dpr", "aiMix", "clock", "sweep", "colored", "ink", "pal"].map((n) => [n, gl.getUniformLocation(prog, n)]));
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, U, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 0, 0);
    buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, live.byteLength, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }
  if (gl) {
    initGl();
    canvas.addEventListener("webglcontextlost", (e) => e.preventDefault());
    canvas.addEventListener("webglcontextrestored", initGl);
  }

  function draw(count, aiMix, clock, sweep) {
    const unit = (rgb) => rgb.map((v) => v / 255);
    if (gl) {
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform2f(loc.res, W, Hh); gl.uniform1f(loc.dpr, DPR);
      gl.uniform1f(loc.aiMix, aiMix); gl.uniform1f(loc.clock, clock); gl.uniform1f(loc.sweep, sweep);
      gl.uniform1f(loc.colored, aiRgb ? 1 : 0);
      gl.uniform3fv(loc.ink, unit(INK));
      gl.uniform3fv(loc.pal, unit((aiRgb || Array(5).fill(INK)).flat()));
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, live, 0, count * 4);
      gl.drawArrays(gl.POINTS, 0, count);
      if (STREAM && streaming) {
        gl.bufferSubData(gl.ARRAY_BUFFER, N * 16, live, N * 4, STREAM * 4);
        gl.drawArrays(gl.POINTS, N, STREAM);
      }
      return;
    }
    // 退回 2D：小方点，「AI」按同样的位置取色
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    ctx.clearRect(0, 0, W, Hh);
    const base = `rgb(${INK})`;
    for (let i = 0; i < (streaming ? N + STREAM : count); i++) {
      if (i === count) i = N;
      if (i >= N + STREAM) break;
      const k = i * 4, fly = i >= N, mix = fly ? (aiRgb ? 1 : 0) : AI_U[i] >= 0 ? aiMix : 0;
      let fill = base, r = live[k + 2], a = live[k + 3];
      if (a <= 0) continue;
      if (mix > 0) {
        const h = (((fly ? U[i] - 2 : U[i]) + clock) % 1) * 5, j = h | 0, n = aiRgb[(j + 1) % 5];
        fill = `rgb(${aiRgb[j % 5].map((v, m) => Math.round(lerp(INK[m], lerp(v, n[m], h - j), mix)))})`;
        a = Math.min(1, a * (1 + 0.7 * mix));
      }
      ctx.globalAlpha = a; ctx.fillStyle = fill;
      ctx.fillRect(live[k] - r, live[k + 1] - r, r * 2, r * 2);
    }
    ctx.globalAlpha = 1;
  }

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

  // ---------- 滚动进度：屏幕中线走到哪两个章节中心之间，0..章节数-1 ----------
  let sections = [], secOff = []; // secOff：各章节中心离屏幕中线的距离（px），窄屏粒子跟着滚动用
  const clamp01 = (v) => Math.min(Math.max(v, 0), 1);
  function progress() {
    sections = [...document.querySelectorAll(SECTION_SELECTOR)];
    if (sections.length < 2) return 0;
    const mid = Hh / 2, last = sections.length - 1;
    const centers = sections.map((s) => { const r = s.getBoundingClientRect(); return r.top + r.height / 2; });
    secOff = centers.map((c) => c - mid);
    // 文案离屏幕中线越远越淡（home.css 的 --home-show）；首屏之上、末屏之下不变淡
    sections.forEach((s, i) => {
      const d = centers[i] - mid, rest = (i === 0 && d >= 0) || (i === last && d <= 0);
      const show = (rest ? 1 : clamp01((0.64 - Math.abs(d) / Hh) / 0.3)).toFixed(3);
      if (s.style.getPropertyValue("--home-show") !== show) s.style.setProperty("--home-show", show);
    });
    // 停在章节附近时形态保持完整，离开中心 18% 后开始过渡
    for (let i = 0; i < last; i++) {
      if (mid < centers[i + 1]) return i + smooth(clamp01(((mid - centers[i]) / (centers[i + 1] - centers[i]) - 0.18) / 0.64));
    }
    return last;
  }

  // 只在值变了时写样式，每帧调用也不抖动
  const put = (el, key, val) => { const memo = el.__pim || (el.__pim = {}); if (memo[key] !== val) { memo[key] = val; el.style[key] = val; } };
  let dotBtns = [], capTop = -1, capBot = -1, capAt = 0;
  // p：连续的滚动进度（0..章节数-1，停在章节附近时是整数）
  function syncDots(p, now) {
    if (dotBtns.length !== sections.length) {
      dotBtns = sections.map((s, i) => {
        const b = document.createElement("button");
        const label = s.querySelector("h1, h2")?.textContent || `第 ${i + 1} 屏`;
        b.setAttribute("aria-label", label); b.title = label;
        b.style.cssText = `position:absolute;left:0;top:0;width:${DOT}px;height:${DOT}px;padding:0;border:0;border-radius:3px;cursor:pointer;`;
        b.onclick = () => s.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
        return b;
      });
      dots.replaceChildren(...dotBtns, cap);
      dots.style.height = `${STEP * dotBtns.length - STEP + CAP}px`;
      capTop = -1;
    }
    if (!dotBtns.length) return;
    // 「减少动态效果」：直接落到最近的一屏，不拉伸、不平移过渡
    p = Math.min(Math.max(reduceMotion ? Math.round(p) : p, 0), dotBtns.length - 1);
    const active = Math.round(p), dim = ink(0.25);
    // 胶囊两端各自追目标：顺着运动方向的一端快（前缘先走）、另一端慢（后缘跟进），途中拉长并变细，最长时宽度约 85%。
    // 只看各端自己往哪走，中途反向也从当前位置接着走，不跳；慢的一端约 0.3 秒追上（手机约 0.43 秒）
    const top = p * STEP, dt = capAt ? Math.min(0.1, (now - capAt) / 1000) : 0;
    capAt = now;
    if (capTop < 0 || reduceMotion) { capTop = top; capBot = top + CAP; }
    else {
      const fast = 1 - Math.exp(-dt * 34), slow = 1 - Math.exp(-dt * (isMobile ? 7 : 10));
      capTop += (top - capTop) * (top < capTop ? fast : slow);
      capBot += (top + CAP - capBot) * (top + CAP > capBot ? fast : slow);
      if (Math.abs(top - capTop) < 0.02) capTop = top;
      if (Math.abs(top + CAP - capBot) < 0.02) capBot = top + CAP;
    }
    const len = Math.max(CAP, capBot - capTop), thin = 1 - 0.15 * clamp01((len - CAP) / OPEN);
    put(cap, "transform", `translateY(${capTop.toFixed(2)}px) scale(${thin.toFixed(3)}, ${(len / CAP).toFixed(4)})`);
    put(cap, "background", `rgb(${INK})`);
    dotBtns.forEach((b, i) => {
      // 选中位空出的 16px 跟着进度连续打开 / 合上，相邻圆点平移让位
      const y = i * STEP + OPEN * clamp01(i - p);
      put(b, "transform", `translateY(${y.toFixed(2)}px)`);
      // 被胶囊整个盖住的圆点不画，免得从胶囊圆角的抗锯齿边上透出来（静止时与原来的单个 6×22 选中点一致）
      put(b, "background", thin > 0.999 && y >= capTop - 0.01 && y + DOT <= capTop + len + 0.01 ? "transparent" : dim);
      if ((b.getAttribute("aria-current") === "true") !== (i === active)) {
        if (i === active) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
      }
    });
  }

  // ---------- 主循环 ----------
  let rotX = VIEWS[0][0], rotY = VIEWS[0][1], seenHome = false, raf = 0;
  let shown = -1, lastFrame = 0; // 粒子实际的进度，带惯性地追上滚动进度
  const started = performance.now();
  // 帧率跟不上就少画一些（最少 35%），画得少时粒子相应放大，疏密观感接近
  let M = N, last = 0, slowSum = 0, slowN = 0;
  function adapt(now) {
    const dt = now - last; last = now;
    if (dt <= 0 || dt > 200 || now - started < 1500) return; // 切到后台、刚打开时的长帧不算
    slowSum += dt;
    if (++slowN < 40) return;
    if (slowSum / slowN > 24) M = Math.max(Math.round(N * 0.35), Math.round(M * 0.75));
    slowSum = slowN = 0;
  }

  // ---------- 左右「AI」联动 ----------
  // 第一屏出现 → 粒子流飞过去，到达的越多左边点得越亮（--ai-charge 0→1，从右往左）→ 点满时闪一下（--ai-pulse）→
  // 之后只留细流；滚到第二屏后归零，回来重播。样式在 home.css
  let streaming = false, charge = 0, pulse = 0, arrived = 0, stage = "idle", stageAt = 0, readyAt = 0, title = null, glyph = null, sent = "";
  function setTitle(el) {
    const val = charge.toFixed(3) + pulse.toFixed(2);
    if (el === title && val === sent) return;
    title = el; sent = val;
    const box = el.closest(SECTION_SELECTOR);
    box.style.setProperty("--ai-charge", charge.toFixed(3));
    box.style.setProperty("--ai-pulse", pulse.toFixed(2));
  }
  function glyphPoints(el, rect) { // 左边「AI」笔画上的落点，按比例 0..1；字号变了重取
    const key = `${rect.width | 0}x${rect.height | 0}`;
    if (glyph?.key === key) return glyph.pts;
    const w = Math.max(8, Math.ceil(rect.width)), h = Math.max(8, Math.ceil(rect.height)), c = document.createElement("canvas"), cs = getComputedStyle(el);
    c.width = w; c.height = h;
    const g = c.getContext("2d"), pts = [];
    g.font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    if ("letterSpacing" in g) g.letterSpacing = cs.letterSpacing;
    const mt = g.measureText("AI");
    g.fillText("AI", parseFloat(cs.paddingLeft) || 0, (h + mt.fontBoundingBoxAscent - mt.fontBoundingBoxDescent) / 2);
    const data = g.getImageData(0, 0, w, h).data;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (data[(y * w + x) * 4 + 3] > 128) pts.push([(x + 0.5) / w, (y + 0.5) / h]);
    if (!pts.length) pts.push([0.5, 0.5]);
    glyph = { key, pts };
    return pts;
  }
  function link(now, p) {
    const el = document.querySelector('.st-key-home-sec-0 h2 [data-heading-text] span');
    streaming = false;
    if (!el) return;
    if (el !== title) { stage = "idle"; charge = pulse = 0; readyAt = 0; } // 刚进首页，或页面重画了标题
    if (reduceMotion) { charge = 1; return setTitle(el); }
    if (p > 0.95 && stage !== "idle") { stage = "idle"; charge = pulse = 0; }
    if (stage === "idle") {
      if (p < 0.1) { if (!readyAt) readyAt = now; } else readyAt = 0;
      if (readyAt && now - readyAt > 900) { // 等气泡聚拢
        stage = "burst"; stageAt = now; arrived = 0;
        for (const q of flow) { q.on = false; q.t0 = now + 1900 * Math.random() ** 1.15; q.hit = false; }
      } else return setTitle(el);
    }
    const alpha = Math.min(1, Math.max(0, 1 - p * 2.2)); // 往下滚时淡出
    const rect = el.getBoundingClientRect();
    streaming = alpha > 0 && p < 0.95;
    if (streaming) {
      const pts = glyphPoints(el, rect);
      for (let i = 0; i < K; i++) {
        const q = flow[i];
        let k = (N + i * TAIL) * 4;
        if (!q.on && now >= q.t0) { // 出发：从右边某颗「AI」粒子的当前位置
          const gp = pts[(Math.random() * pts.length) | 0];
          q.on = true; q.calm = q.hit; q.t0 = now; q.dur = q.calm ? rand(1700, 2600) : rand(1050, 1550);
          q.x = live[q.src * 4]; q.y = live[q.src * 4 + 1]; q.u = gp[0]; q.v = gp[1];
          q.bend = (Math.random() < 0.72 ? 1 : -0.8) * rand(0.45, 1); q.r = rand(0.55, 1.2);
        }
        const e0 = q.on ? (now - q.t0) / q.dur : -1;
        if (e0 >= 1) {
          q.on = false;
          if (!q.hit) { q.hit = true; arrived++; }
          q.t0 = now + rand(1500, 16000); // 点亮之后的细流
        }
        const tx = rect.left + q.u * rect.width, ty = rect.top + q.v * rect.height;
        const dx = tx - q.x, dy = ty - q.y, len = Math.hypot(dx, dy) || 1, nx = -dy / len, ny = dx / len;
        const lift = Math.min(len * 0.34, 250) * q.bend;
        for (let m = 0; m < TAIL; m++, k += 4) {
          const te = e0 - m * 0.0055;
          if (!q.on || e0 >= 1 || te <= 0) { live[k + 3] = 0; live[k] = live[k + 1] = -99; live[k + 2] = 0; continue; }
          const e = te * te * (3 - 2 * te), o = 1 - e, hump = Math.sin(Math.PI * e);
          const wob = Math.sin(e * 9 + q.wave) * 9 * hump;
          const side = lift * (3 * o * o * e + 1.9 * o * e * e) * 0.8 + wob; // 弧线偏离直线的距离
          live[k] = q.x + dx * e + nx * side;
          live[k + 1] = q.y + dy * e + ny * side;
          const tail = 1 - m / TAIL, edge = Math.min(1, te / 0.1) * Math.min(1, (1 - te) / 0.06);
          live[k + 2] = q.r * (0.3 + 0.7 * tail) * (1 + 0.5 * hump) * (isMobile ? 0.6 : 1);
          live[k + 3] = 0.8 * tail * tail * edge * alpha * (q.calm ? 0.6 : 1);
        }
      }
    }
    if (stage === "burst") {
      const goal = Math.min(1, arrived / (K * 0.86));
      charge += (goal - charge) * 0.1;
      // 粒子没飞完就滚走又停在半路，或掉帧严重：最多等 7 秒
      if (charge > 0.985 || now - stageAt > 7000) { charge = 1; pulse = 1; stage = "on"; }
    } else if (pulse > 0) pulse = pulse < 0.01 ? 0 : pulse * 0.955;
    setTitle(el);
  }

  function destroy() {
    cancelAnimationFrame(raf);
    removeEventListener("resize", resize);
    removeEventListener("rako-theme", paint);
    removeEventListener("pointermove", onMove);
    document.removeEventListener("pointerleave", onLeave);
    canvas.remove(); dots.remove();
    gl?.getExtension("WEBGL_lose_context")?.loseContext(); // 马上释放显存
    window.__pimParticles = null;
  }

  function frame(now) {
    // 离开首页（章节不在页面上）就销毁
    const onHome = !!document.querySelector(SECTION_SELECTOR);
    if (onHome) seenHome = true;
    else if (seenHome || now - started > 5000) return destroy();

    adapt(now);
    const time = now / 1000;
    const goal = progress();
    // 追赶速度按时间算，高刷新率屏幕上一样快；「减少动态效果」时不横穿，直接换成最近的形态
    if (reduceMotion) shown = Math.round(goal);
    else if (shown < 0) shown = goal;
    else shown += (goal - shown) * (1 - Math.exp(-Math.min(0.1, (now - lastFrame) / 1000) * 5));
    if (Math.abs(goal - shown) < 0.0005) shown = goal;
    lastFrame = now;
    const p = Math.min(shown, SHAPES.length - 1);
    const a = Math.floor(p), b = Math.min(a + 1, SHAPES.length - 1), q = p - a, t = smooth(q);
    syncDots(goal, now);

    // 视角：章节视角 + 轻微摆动 + 鼠标视差（阻尼跟随）
    const sway = reduceMotion ? 0 : Math.sin(time * 0.25) * 0.12;
    const tx = lerp(VIEWS[a][0], VIEWS[b][0], t) + (physics && mouse.active ? mouse.ny * 0.18 : 0);
    const ty = lerp(VIEWS[a][1], VIEWS[b][1], t) + sway + (physics && mouse.active ? mouse.nx * 0.3 : 0);
    rotX += (tx - rotX) * (reduceMotion ? 1 : 0.05);
    rotY += (ty - rotY) * (reduceMotion ? 1 : 0.05);
    const cX = Math.cos(rotX), sX = Math.sin(rotX), cY = Math.cos(rotY), sY = Math.sin(rotY);

    // 粒子位置：桌面端在文案对面；窄屏（与 home.css 的断点一致）在文案下方居中并变淡
    const narrow = W <= 768;
    const spot = (i) => (narrow ? W * 0.5 : leftSide(i) ? W * 0.3 : W * 0.7);
    // 窄屏两个形态在同一处，没有横穿的路程：改成拉成一股从侧边划一道弧线绕回来（左右交替），和桌面端一样是流过去的
    const swing = narrow ? (a % 2 ? -1 : 1) : 0;
    const cxA = spot(a), cxB = spot(b), dir = narrow ? swing : cxA < cxB ? 1 : cxA > cxB ? -1 : 0;
    // 窄屏文案靠上（home.css），粒子放在下半屏偏上，大小也受高度约束（平板竖屏不溢出）
    const cy = narrow ? Hh * 0.64 : Hh * 0.54;
    // 窄屏：图形跟着手指滚动（按章节实际位置的 0.4 倍视差），不然一滑只有文字在动、粒子像钉在原地（用户反馈）；
    // 过渡时粒子从上一屏的位置流到下一屏的位置，有了上下的路程
    const follow = narrow ? 0.4 : 0;
    const cyA = cy + (secOff[a] || 0) * follow, cyB = cy + (secOff[b] || 0) * follow;
    const scale = narrow ? Math.min(W * 0.38, Hh * 0.24) : Math.min(W * 0.24, Hh * 0.42);
    const fade = narrow ? 0.6 : 1;

    const A = SHAPES[a], B = SHAPES[b], R = 120, R2 = R * R;
    // 雷达扇面绕圆心转（「减少动态效果」时不转）
    const spinA = a === RADAR, spinB = b === RADAR, sa = reduceMotion ? 0 : -time * 1.1, cS = Math.cos(sa), sS = Math.sin(sa);
    // 「AI」流光：只在气泡形态下有颜色，滚动拆解时随之褪成普通粒子
    if (!aiRgb) paint();
    const aiMix = a === 0 && aiRgb ? 1 - t : 0;
    const clock = reduceMotion ? 0 : (time / AI_PERIOD) % 1;
    const sweep = reduceMotion ? -9 : (clock - 0.45) / 0.25 * 1.6 - 0.3; // 每圈扫过一次的高光
    const drift = reduceMotion ? 0 : 0.005, grow = Math.sqrt(N / M), hover = physics && mouse.active;
    const lum = INK[0] > 128 ? 1.3 : 1; // 深色背景上细点显暗，提亮一些

    for (let i = 0, j = 0, k = 0; i < M; i++, j += 3, k += 4) {
      const ph = phase[i];
      if (isDust(i)) { // 尘埃：近的走得快、远的走得慢，移出上边从下边回来
        const z = 0.3 + 0.7 * lag[i], wave = reduceMotion ? 0 : Math.sin(time * 0.22 + ph) * 14 * z;
        const span = Hh + 40, up = reduceMotion ? 0 : p * Hh * 0.45 * z + time * 3 * z;
        live[k] = (scatter[j] + 1) / 2 * W * 1.04 - W * 0.02 + wave - (hover ? mouse.nx * 10 * z : 0);
        live[k + 1] = ((((ph / (Math.PI * 2)) * span - up) % span) + span) % span - 20;
        live[k + 2] = (0.35 + 0.6 * z) * grow;
        live[k + 3] = (0.08 + 0.2 * z) * fade * lum * (reduceMotion ? 1 : 0.7 + 0.3 * Math.sin(time * 1.1 + ph * 3));
        continue;
      }
      // 各自动身：靠近目的地一侧的先走，其余陆续跟上，拉成一股流过去，不是整块平移
      let ti = 0, mid = 0;
      if (q > 0) {
        const wait = 0.55 * lag[i] + 0.45 * clamp01(0.5 - dir * A[j] * 0.5);
        ti = smooth(clamp01((q - wait * 0.42) / 0.58));
        mid = 4 * ti * (1 - ti); // 路程中段最大，两头为 0
      }
      let ax = A[j], ay = A[j + 1], bx = B[j], by = B[j + 1];
      if (SWEEP[i]) {
        if (spinA) { const x0 = ax; ax = x0 * cS - ay * sS; ay = x0 * sS + ay * cS; }
        if (spinB) { const x0 = bx; bx = x0 * cS - by * sS; by = x0 * sS + by * cS; }
      }
      let gx = lerp(ax, bx, ti) + Math.sin(time * 0.7 + ph) * drift;
      let gy = lerp(ay, by, ti) + Math.cos(time * 0.6 + ph) * drift;
      let gz = lerp(A[j + 2], B[j + 2], ti);
      if (mid > 0.001) { // 途中收成一束、绕着前进方向扭转，再加一点飘散
        const turn = mid * (0.5 + bulk[i]) * (dir || 1), c = Math.cos(turn), n = Math.sin(turn), tight = 1 - 0.3 * mid;
        const y0 = gy, z0 = gz + mid * (lag[i] - 0.5) * 0.9;
        gy = (y0 * c - z0 * n) * tight + mid * 0.16 * Math.sin(ti * 6.3 + lag[i] * 2 + time * 0.35);
        gz = (y0 * n + z0 * c) * tight;
        gx += scatter[j] * mid * 0.22; gy += scatter[j + 1] * mid * 0.16; gz += scatter[j + 2] * mid * 0.2;
      }
      const cx = cxA + (cxB - cxA) * ti + swing * mid * W * 0.18; // 窄屏：弧线向一侧鼓出
      const cyi = cyA + (cyB - cyA) * ti;

      if (reduceMotion) { pos[j] = gx; pos[j + 1] = gy; pos[j + 2] = gz; }
      else { // 弹簧阻尼：平滑游向目标
        pos[j] += vel[j] = (vel[j] + (gx - pos[j]) * 0.05) * 0.84;
        pos[j + 1] += vel[j + 1] = (vel[j + 1] + (gy - pos[j + 1]) * 0.05) * 0.84;
        pos[j + 2] += vel[j + 2] = (vel[j + 2] + (gz - pos[j + 2]) * 0.05) * 0.84;
      }

      // 旋转 + 透视投影
      const x = pos[j], y = pos[j + 1], z = pos[j + 2];
      const x1 = x * cY + z * sY, z1 = -x * sY + z * cY;
      const y2 = y * cX - z1 * sX, z2 = y * sX + z1 * cX;
      const f = 3.2 / (3.2 - z2);
      let sx = cx + x1 * scale * f, sy = cyi - y2 * scale * f, near = 0;

      if (physics) { // 鼠标排斥，带弹性回位
        if (hover) {
          const ex = sx + off[k] - mouse.x, ey = sy + off[k + 1] - mouse.y, d2 = ex * ex + ey * ey;
          if (d2 < R2) {
            const d = Math.sqrt(d2) || 1, force = (1 - d / R) * 2.4;
            off[k + 2] += (ex / d) * force; off[k + 3] += (ey / d) * force;
          }
        }
        off[k] += off[k + 2] = (off[k + 2] - off[k] * 0.06) * 0.86;
        off[k + 1] += off[k + 3] = (off[k + 3] - off[k + 1] * 0.06) * 0.86;
        sx += off[k]; sy += off[k + 1];
        if (hover) {
          const mx = sx - mouse.x, my = sy - mouse.y, m2 = mx * mx + my * my;
          if (m2 < R2) near = (1 - Math.sqrt(m2) / R) * 0.3;
        }
      }

      // 景深：前大前亮，后小后暗；呼吸微光
      const depth = Math.min(Math.max((z2 + 1.2) / 2.4, 0), 1);
      const breath = reduceMotion ? 1 : 0.85 + 0.15 * Math.sin(time * 1.4 + ph);
      live[k] = sx; live[k + 1] = sy;
      live[k + 2] = (0.3 + 0.62 * depth) * bulk[i] * f * grow;
      live[k + 3] = Math.min(1, (0.16 + 0.72 * depth) * breath * fade * lum + near);
    }
    link(now, p);
    draw(M, aiMix, clock, sweep);
    raf = requestAnimationFrame(frame);
  }

  window.__pimParticles = { destroy };
  raf = requestAnimationFrame(frame);
})();
