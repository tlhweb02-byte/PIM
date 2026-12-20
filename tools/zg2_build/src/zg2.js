/* 张歌 · 电商设计作品集 2026（/zg2）的动效脚本，没有第三方库。
   每屏写 --e（进入 0→1）、--p（钉住期间 0→1）、--x（离开 0→1），手机上的店铺首页另写 --m（手机外框穿过屏幕的进度），
   样式用 calc 换算。位置只在布局变化时量一次，滚动时不读布局。 */
(() => {
  const d = document, root = d.documentElement;
  const rmq = matchMedia('(prefers-reduced-motion: reduce)');
  const secs = [...d.querySelectorAll('.sl')].map(el => ({ el, last: {}, ph: el.querySelector('.ph'), lazy: [...el.querySelectorAll('img[loading=lazy]')] }));
  const reveal = new Set(d.querySelectorAll('.rv,.up,.go,.face,.tag,.jobs,.mark'));
  const bar = d.querySelector('.bar i'), toc = d.querySelector('.toc'), veil = d.querySelector('.veil');
  const clamp = v => (v < 0 ? 0 : v > 1 ? 1 : v);
  let vh = 0, rm = false, narrow = false, queued = false, started = false, total = 1, lastY = -1;

  function layout() {
    vh = innerHeight; rm = rmq.matches; narrow = root.clientWidth <= 820;
    root.classList.toggle('rm', rm);
    const win = d.querySelector('.k-versus .win');        // 手机上对照窗口的高度随屏幕变，换算成设计稿 px
    win.closest('.sl').style.setProperty('--mwh', (win.clientHeight / win.clientWidth * 718).toFixed(0));
    const y = scrollY;
    for (const s of secs) {
      const r = s.el.getBoundingClientRect();
      s.t = r.top + y; s.h = r.height;
      if (s.ph) { const q = s.ph.getBoundingClientRect(); s.pt = q.top + y; s.phh = q.height; }
    }
    total = root.scrollHeight - vh;
    lastY = -1; frame();
  }
  function put(s, k, v) {
    v = v.toFixed(4);
    if (s.last[k] !== v) { s.last[k] = v; s.el.style.setProperty(k, v); }
  }
  function frame() {
    queued = false;
    const y = scrollY;
    if (y === lastY) return;
    lastY = y;
    bar.style.transform = `scaleX(${total > 0 ? clamp(y / total) : 0})`;
    let cur = 0;
    secs.forEach((s, i) => { if (s.t <= y + vh * .5) cur = i; });
    for (const [i, s] of secs.entries()) {
      const { t, h } = s;
      const near = y + vh > t - vh * 1.5 && y < t + h + vh;
      // 国内到香港线路慢，等滚到了再下载会看到空手机框：看当前屏时就把后两屏的图取好。
      // 长图切片被窗口裁掉，浏览器自带的懒加载也会等它露出来才下载，所以整屏一起取
      if ((near || (i >= cur && i <= cur + 2)) && s.lazy) { s.lazy.forEach(i => { i.loading = 'eager'; }); s.lazy = null; }
      if (rm) { put(s, '--e', 1); put(s, '--p', 0); put(s, '--x', 0); continue; }
      const span = Math.max(0, h - vh);
      put(s, '--e', clamp((y + vh - t) / Math.min(vh, h)));
      put(s, '--p', s.el.hasAttribute('data-pin') && span > 40 ? clamp((y - t) / span) : 0);
      put(s, '--x', clamp((y - t - span) / vh));
      if (s.ph && narrow) put(s, '--m', clamp((y + vh - s.pt) / (vh + s.phh)));
    }
    if (started) sweep();
  }
  // 进场：元素顶边进入屏幕下方 12% 以内就播放；一屏放得下的版块停稳后整屏都播（否则贴着屏幕底边的内容一直不出现）。
  // 每次滚动都核对还没播的，快速拖动、跳转也不会漏
  function sweep() {
    const full = new Set(secs.filter(s => (s.el.hasAttribute('data-pin') && !(narrow && s.ph) || s.h <= vh * 1.02) && s.t <= scrollY + vh * .3).map(s => s.el));
    for (const el of reveal) {
      const r = el.getBoundingClientRect();
      if (r.top < vh * .88 + (el.matches('.up') ? 60 : 0) || full.has(el.closest('.sl'))) {
        reveal.delete(el);
        if (r.bottom < 0) el.style.transition = 'none';      // 已经滚过去的直接显示
        el.classList.add(el.matches('.mark') ? 'go-mark' : 'on');
        if (el.matches('.num')) count(el);
        else el.querySelectorAll('.num').forEach(count);
      }
    }
  }
  // 业绩数字从 0 滚到目标值，结束时写回原文
  function count(el) {
    if (rm) return;
    const src = el.textContent, m = src.match(/^(\D*)(\d+(?:\.\d+)?)(.*)$/);
    if (!m) return;
    const end = +m[2], dec = (m[2].split('.')[1] || '').length, t0 = performance.now();
    const step = now => {
      const k = clamp((now - t0) / 1500);
      el.textContent = k < 1 ? m[1] + (end * (1 - (1 - k) ** 4)).toFixed(dec) + m[3] : src;
      if (k < 1) requestAnimationFrame(step);
    };
    step(t0);
  }

  // 目录：☰ 打开，点章节用一层底色淡入淡出切过去（跨度常有几万像素，平滑滚动会一闪而过）
  d.addEventListener('click', e => {
    if (e.target.closest('.burger')) {
      const cur = secs.filter(s => s.t <= scrollY + vh * .5).pop();
      toc.querySelectorAll('a').forEach(a => (cur && a.hash === '#' + cur.el.id ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
      toc.showModal();
      return;
    }
    const a = e.target.closest('.toc a');
    if (a) {
      e.preventDefault();
      const s = secs.find(x => '#' + x.el.id === a.hash);
      toc.close(); veil.classList.add('on');
      setTimeout(() => {
        scrollTo(0, Math.ceil(s.t)); history.replaceState(null, '', a.hash);
        requestAnimationFrame(() => requestAnimationFrame(() => veil.classList.remove('on')));
      }, rm ? 0 : 230);
    } else if (e.target === toc) toc.close();
  });

  addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(frame); } }, { passive: true });
  let w0 = 0;
  addEventListener('resize', () => {              // 手机地址栏收起只变高度，不重排，免得画面跳一下
    if (narrow && innerWidth === w0 && Math.abs(innerHeight - vh) < 140) return;
    w0 = innerWidth; requestAnimationFrame(layout);
  });
  rmq.addEventListener?.('change', layout);
  addEventListener('load', layout);
  d.fonts?.ready.then(layout);
  w0 = innerWidth; layout();
  // 首屏等初始状态画出来再播，否则进场过渡会被跳过
  requestAnimationFrame(() => requestAnimationFrame(() => { started = true; sweep(); }));
})();
