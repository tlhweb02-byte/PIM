// 入口页全站脚本：深色 / 浅色开关、导航毛玻璃。由 tools/brand_frontend.py 写进 <head>，早于 Streamlit 前端执行。

// 深色 / 浅色：接管「系统是否深色」的判断，Streamlit 的 System 主题会实时跟着换，不用刷新页面。
// 默认深色（用户要求），不跟随系统；点过开关的人按自己的选择，存在 localStorage，同一浏览器的其他标签页同步。
(() => {
  if (window.__rakoTheme) return;
  const KEY = "rako_theme", root = document.documentElement, real = window.matchMedia.bind(window);
  const read = () => { try { return localStorage.getItem(KEY) === "light" ? "light" : "dark"; } catch (e) { return "dark"; } };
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
    // 滚动条宽度：导航在滚动区外面，要让出它才能与正文对齐（layout.css）
    const sbw = (main ? main.offsetWidth - main.clientWidth : 0) + "px";
    if (document.documentElement.style.getPropertyValue("--sbw") !== sbw) document.documentElement.style.setProperty("--sbw", sbw);
    // 菜单里的页面：对应的导航按钮高亮
    document.documentElement.toggleAttribute("data-create", /^\/(expand|dam|cutout|layers|upscale|compress)\/?$/.test(location.pathname));
    document.documentElement.toggleAttribute("data-check", /^\/(ai|claude|gpt|split)\/?$/i.test(location.pathname));
    document.documentElement.toggleAttribute("data-figma", /^\/figma(-product|-table|-slice)?\/?$/.test(location.pathname));
  };
  const queue = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(sync);
  };
  addEventListener("resize", queue);
  // scroll 不冒泡，用捕获阶段监听正文区
  document.addEventListener("scroll", queue, { capture: true, passive: true });
  // 切换页面时正文可能直接换掉而不触发 scroll
  new MutationObserver(queue).observe(document.documentElement, { childList: true, subtree: true });
})();

// 导航「AI 服务」「浣客生图」「Figma 插件」：鼠标移上去展开菜单，移开收起；AI 服务点一下进 /ai，浣客生图点一下进素材生成页。
// 触屏和键盘仍是 Streamlit 自带的点一下展开（菜单里多一项 AI 服务 / 素材生成）。
(() => {
  if (window.__rakoHover) return;
  window.__rakoHover = true;
  const ICONS = ["auto_awesome", "photo_library", "extension"]; // 用按钮上的图标认菜单，与 app.py 里的分组名一致
  const HOME = { auto_awesome: "/ai", photo_library: "/dam" }; // 点菜单按钮本身进的页面（悬停菜单里隐藏这一项）
  const BODY = '[data-testid="stTopNavPopoverBody"]';
  const selector = (icon) => `header [data-testid="stTopNavSection"]:has([aria-label^="${icon} "])`;
  const button = (icon) => document.querySelector(selector(icon));
  const isOpen = (b) => b.getAttribute("aria-expanded") === "true";
  const iconAt = (target) => ICONS.find((icon) => target.closest(selector(icon))) || "";
  let timer = 0, over = "", opened = ""; // over：鼠标所在的菜单；opened：悬停打开的菜单，才由悬停收起
  // 悬停打开的菜单只列子项（motion.css 据 data-create-hover / data-ai-hover 隐藏「素材生成」「AI 服务」那一项，点按钮本身就能进）
  const mark = (icon) => {
    opened = icon;
    document.documentElement.toggleAttribute("data-create-hover", icon === "photo_library");
    document.documentElement.toggleAttribute("data-ai-hover", icon === "auto_awesome");
  };
  const close = () => {
    const b = opened && button(opened);
    if (b && isOpen(b)) b.click();
    mark("");
  };
  const leave = () => {
    if (!over) return;
    over = "";
    clearTimeout(timer);
    timer = setTimeout(close, 220); // 留一点时间让鼠标从按钮移到菜单
  };
  document.addEventListener("pointerover", (e) => {
    if (e.pointerType !== "mouse" || !e.target.closest) return;
    const icon = iconAt(e.target);
    if (!icon && !(opened && e.target.closest(BODY))) return leave();
    clearTimeout(timer);
    if (!icon) { over = opened; return; }
    if (icon === over) return;
    over = icon;
    if (opened && opened !== icon) close(); // 从一个菜单移到另一个
    const b = button(icon);
    if (!isOpen(b)) { mark(icon); b.click(); }
  });
  document.documentElement.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") leave(); });
  document.addEventListener("click", (e) => {
    if (!e.isTrusted || e.pointerType !== "mouse" || !e.target.closest) return;
    const icon = iconAt(e.target);
    if (!icon || icon !== opened) return; // 不是悬停打开的：保持默认，点一下展开 / 收起
    e.preventDefault();
    e.stopPropagation(); // 悬停已经展开，别让这一下又收起
    const link = HOME[icon] && [...document.querySelectorAll(BODY + " a")].find((a) => a.pathname === HOME[icon]);
    if (!link) return;
    link.click();
    mark("");
  }, true);
})();
