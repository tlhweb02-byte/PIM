/* 张歌 · 电商视觉设计作品集（/zg）的动效脚本：没有第三方库。
   每屏写三个变量给样式用：--e 进入（屏幕顶边从窗口底部升到顶部，0→1）、
   --p 钉住期间的进度（0→1）、--x 离开（0→1）。只在数值变化时才写，滚动时不做布局读取。 */
(() => {
  const d = document, root = d.documentElement;
  const rmq = matchMedia('(prefers-reduced-motion: reduce)');
  const secs = [...d.querySelectorAll('.sl')];
  const bar = d.querySelector('.bar i');
  const last = secs.map(() => ['', '', '']);
  let vh = 0, geo = [], rm = false, queued = false, started = false;
  const clamp = v => (v < 0 ? 0 : v > 1 ? 1 : v);

  function layout() {
    const w = root.clientWidth;
    vh = innerHeight;
    rm = rmq.matches;
    const narrow = w < 820;
    root.classList.toggle('narrow', narrow);
    root.classList.toggle('rm', rm);
    root.style.setProperty('--k', narrow ? w / 1920 : Math.min(w / 1920, vh / 1200));
    geo = secs.map(s => {
      const r = s.getBoundingClientRect();
      return [r.top + scrollY, r.height];
    });
    frame();
  }

  function put(i, k, v) {
    const s = v.toFixed(4);
    if (last[i][k] !== s) {
      last[i][k] = s;
      secs[i].style.setProperty(['--e', '--p', '--x'][k], s);
    }
  }

  function frame() {
    queued = false;
    const y = scrollY, max = root.scrollHeight - vh;
    if (bar) bar.style.transform = `scaleX(${max > 0 ? clamp(y / max) : 0})`;
    secs.forEach((s, i) => {
      const [t, h] = geo[i];
      // 进场：屏幕露出 22% 以上就播放（兜底：快速拖动、跳转时也会补上，不只靠 IntersectionObserver）
      if (started && !s.classList.contains('in') && y + vh * 0.78 > t && y < t + h) {
        s.classList.add('in');
        count(s);
      }
      if (rm) { put(i, 0, 1); put(i, 1, 0); put(i, 2, 0); return; }
      if (y + vh < t - vh || y > t + h + vh) return;   // 离得远的屏不用算
      const span = h - vh;
      put(i, 0, clamp((y + vh - t) / vh));
      put(i, 1, span > 40 ? clamp((y - t) / span) : clamp((y + vh - t) / (h + vh)));
      put(i, 2, clamp((y - t - Math.max(span, 0)) / vh));
    });
  }

  // 指标数字从 0 滚到目标值（“1 亿+”“3212 万+”）
  function count(s) {
    s.querySelectorAll('.num').forEach(p => {
      const tw = d.createTreeWalker(p, NodeFilter.SHOW_TEXT);
      for (let n; (n = tw.nextNode());) {
        const m = n.textContent.match(/^(.*?)(\d+(?:\.\d+)?)(\s*[万亿]\+.*)$/s);
        if (!m) continue;
        const end = parseFloat(m[2]), dec = (m[2].split('.')[1] || '').length;
        if (rm) return;
        const t0 = performance.now(), dur = 1400;
        const step = now => {
          const k = clamp((now - t0) / dur), e = 1 - Math.pow(1 - k, 4);
          n.textContent = m[1] + (end * e).toFixed(dec) + m[3];
          if (k < 1) requestAnimationFrame(step);
        };
        n.textContent = m[1] + (0).toFixed(dec) + m[3];
        requestAnimationFrame(step);
      }
    });
  }

  const ask = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  addEventListener('scroll', ask, { passive: true });
  addEventListener('resize', () => requestAnimationFrame(layout));
  rmq.addEventListener?.('change', layout);
  addEventListener('load', layout);
  layout();
  // 首屏等画出初始状态后再播，否则进场过渡会被跳过
  requestAnimationFrame(() => requestAnimationFrame(() => { started = true; frame(); }));
})();
