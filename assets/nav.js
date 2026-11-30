// 入口页全站脚本：深色 / 浅色开关、导航毛玻璃。由 tools/brand_frontend.py 写进 <head>，早于 Streamlit 前端执行。

// 深色 / 浅色：接管「系统是否深色」的判断，Streamlit 的 System 主题会实时跟着换，不用刷新页面。
// 默认浅色；选择存在 localStorage，同一浏览器的其他标签页同步。
(() => {
  if (window.__rakoTheme) return;
  const KEY = "rako_theme", root = document.documentElement, real = window.matchMedia.bind(window);
  const read = () => { try { return localStorage.getItem(KEY) === "dark" ? "dark" : "light"; } catch (e) { return "light"; } };
  let theme = read();
  root.dataset.theme = theme;

  const fakes = {};
  function fake(mode) {
    if (fakes[mode]) return fakes[mode];
    const target = new EventTarget();
    Object.defineProperties(target, {
      matches: { get: () => theme === mode },
      media: { value: `(prefers-color-scheme: ${mode})` },
      onchange: { value: null, writable: true },
    });
    target.addListener = (fn) => target.addEventListener("change", fn);
    target.removeListener = (fn) => target.removeEventListener("change", fn);
    return (fakes[mode] = target);
  }
  window.matchMedia = (query) => {
    const hit = /^\s*\(\s*prefers-color-scheme\s*:\s*(dark|light)\s*\)\s*$/.exec(query);
    return hit ? fake(hit[1]) : real(query);
  };

  function apply(next) {
    theme = next;
    root.dataset.theme = next;
    Object.entries(fakes).forEach(([mode, t]) => {
      const e = new Event("change");
      Object.assign(e, { matches: theme === mode, media: t.media });
      t.dispatchEvent(e);
      if (typeof t.onchange === "function") t.onchange(e);
    });
    window.dispatchEvent(new Event("rako-theme")); // 首页粒子据此换色
    label();
  }
  function set(next) {
    try { localStorage.setItem(KEY, next); } catch (e) { /* 隐私模式下不保存 */ }
    // 支持的浏览器里整页淡变；留一点时间让 Streamlit 换完颜色
    if (document.startViewTransition && !real("(prefers-reduced-motion: reduce)").matches) {
      document.startViewTransition(() => { apply(next); return new Promise((r) => setTimeout(r, 80)); });
    } else apply(next);
  }
  addEventListener("storage", (e) => { if (e.key === KEY && read() !== theme) apply(read()); });

  const button = document.createElement("button");
  button.type = "button";
  button.className = "rako-theme";
  button.innerHTML = '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z"/></svg>'
    + '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/></svg>';
  button.addEventListener("click", () => set(theme === "dark" ? "light" : "dark"));
  function label() {
    button.title = theme === "dark" ? "切换到浅色" : "切换到深色";
    button.setAttribute("aria-label", button.title);
  }
  label();
  const mount = () => document.body.append(button);
  if (document.body) mount(); else document.addEventListener("DOMContentLoaded", mount);
  window.__rakoTheme = true;
})();

// 页面滚动后给 <html> 加 data-scrolled，导航据此从透明过渡到毛玻璃（样式在 motion.css）。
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
