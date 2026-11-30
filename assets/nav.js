// 页面滚动后给 <html> 加 data-scrolled，导航据此从透明过渡到毛玻璃（样式在 motion.css）。
// 由 tools/brand_frontend.py 写进入口页，每次打开网站只安装一次。
(() => {
  if (window.__pimNav) return;
  window.__pimNav = true;
  let queued = false;
  const sync = () => {
    queued = false;
    const main = document.querySelector('[data-testid="stMain"]');
    document.documentElement.toggleAttribute("data-scrolled", !!main && main.scrollTop > 12);
  };
  const queue = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(sync);
  };
  // scroll 不冒泡，用捕获阶段监听正文区
  document.addEventListener("scroll", queue, { capture: true, passive: true });
  // 切换页面时正文可能直接换掉而不触发 scroll
  new MutationObserver(queue).observe(document.documentElement, { childList: true, subtree: true });
})();
