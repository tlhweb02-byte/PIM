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
    // 「素材生成」菜单里的页面：导航按钮高亮
    document.documentElement.toggleAttribute("data-create", /^\/(dam|cutout|layers|upscale|compress)\/?$/.test(location.pathname));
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

// 导航「素材生成」：鼠标移上去展开菜单，移开收起，点一下直接进素材生成页。
// 触屏和键盘仍是 Streamlit 自带的点一下展开（菜单里多一项素材生成）。
(() => {
  if (window.__rakoHover) return;
  window.__rakoHover = true;
  const BUTTON = 'header [data-testid="stTopNavSection"]:has([aria-label^="photo_library"])';
  const BODY = '[data-testid="stTopNavPopoverBody"]';
  const button = () => document.querySelector(BUTTON);
  const isOpen = (b) => b.getAttribute("aria-expanded") === "true";
  let timer = 0, hovering = false, opened = false; // opened：菜单是悬停打开的，才由悬停收起
  // 悬停打开的菜单只列各个工具（motion.css 据 data-create-hover 隐藏「素材生成」那一项，点按钮本身就能进）
  const mark = (on) => { opened = on; document.documentElement.toggleAttribute("data-create-hover", on); };
  const close = () => {
    const b = button();
    if (opened && b && isOpen(b)) b.click();
    mark(false);
  };
  const leave = () => {
    if (!hovering) return;
    hovering = false;
    clearTimeout(timer);
    timer = setTimeout(close, 220); // 留一点时间让鼠标从按钮移到菜单
  };
  document.addEventListener("pointerover", (e) => {
    if (e.pointerType !== "mouse" || !e.target.closest) return;
    const b = e.target.closest(BUTTON);
    if (!b && !(opened && e.target.closest(BODY))) return leave();
    clearTimeout(timer);
    if (b && !hovering && !isOpen(b)) { mark(true); b.click(); }
    hovering = true;
  });
  document.documentElement.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") leave(); });
  document.addEventListener("click", (e) => {
    if (!e.isTrusted || e.pointerType !== "mouse" || !e.target.closest || !e.target.closest(BUTTON)) return;
    const link = [...document.querySelectorAll(BODY + " a")].find((a) => a.pathname === "/dam");
    if (!link) return; // 菜单还没展开：保持默认，点一下展开
    e.preventDefault();
    e.stopPropagation();
    link.click();
    mark(false);
    hovering = true; // 鼠标还停在按钮上，移开再移回来才重新展开
  }, true);
})();
