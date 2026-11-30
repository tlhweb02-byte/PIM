// 把 Streamlit 自带的英文弹窗、报错框换成中文并去掉 Streamlit 字样（文字写死在它的前端里，没有配置项）。
// 由 tools/brand_frontend.py 写进入口页，所以连接失败时也有效。只改文字节点，不动结构；
// Streamlit 升级后若原文变了，对应文字会恢复英文，不影响使用。
(() => {
  if (window.__pimZhDialog) return;
  window.__pimZhDialog = true;
  const SCOPE = '[role="dialog"], [data-testid="stException"], [data-testid="stConnectionStatus"]';
  const RULES = [
    [/^\s*Page not found\s*$/, "页面未找到"],
    [/You have requested page (\S+), but no corresponding file was found in the app.s pages\/ directory\. Running the app.s main page\./,
      "您访问的页面 $1 不存在，已为您打开首页。"],
    [/The page that you have requested does not seem to exist\. Running the app.s main page\./,
      "您访问的页面不存在，已为您打开首页。"],
    [/^\s*Connection error\s*$/, "连接中断"],
    [/^\s*Connecting\s*$/, "连接中"],
    [/^\s*Bad message format\s*$/, "数据异常，请刷新页面"],
    [/Streamlit server is not responding\. Are you connected to the internet\?/, "网站暂时没有响应，请检查网络后刷新页面。"],
    [/^Cannot connect to Streamlit[\s\S]*$/, "暂时无法连接网站，请稍后刷新页面。"],
    [/^Connection failed with status (\d+)[\s\S]*$/, "连接失败（状态码 $1），请稍后刷新页面。"],
    [/^Unable to connect to Streamlit server$/, "暂时无法连接网站"],
    [/^This app has encountered an error[\s\S]*$/, "页面出错了，请刷新重试；仍有问题请联系管理员。"],
  ];
  const translate = () => {
    document.querySelectorAll(SCOPE).forEach((box) => {
      const walker = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        const hit = RULES.find(([re]) => re.test(node.nodeValue));
        if (hit) node.nodeValue = node.nodeValue.replace(hit[0], hit[1]);
      }
    });
  };
  new MutationObserver(translate).observe(document.documentElement,
    { childList: true, subtree: true, characterData: true });
})();
