// 把 Streamlit 自带的「Page not found」弹窗换成中文（文字写死在 Streamlit 前端里，没有配置项）。
// 只改弹窗里的文字节点，不动结构；Streamlit 升级后若原文变了，弹窗会恢复显示英文，不影响使用。
(() => {
  if (window.__pimZhDialog) return;
  window.__pimZhDialog = true;
  const RULES = [
    [/^\s*Page not found\s*$/, "页面未找到"],
    [/You have requested page (\S+), but no corresponding file was found in the app.s pages\/ directory\. Running the app.s main page\./,
      "您访问的页面 $1 不存在，已为您打开首页。"],
    [/The page that you have requested does not seem to exist\. Running the app.s main page\./,
      "您访问的页面不存在，已为您打开首页。"],
  ];
  const translate = () => {
    document.querySelectorAll('[role="dialog"]').forEach((box) => {
      const walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        const hit = RULES.find(([re]) => re.test(node.nodeValue));
        if (hit) node.nodeValue = node.nodeValue.replace(hit[0], hit[1]);
      }
    });
  };
  new MutationObserver(translate).observe(document.body, { childList: true, subtree: true });
  translate();
})();
