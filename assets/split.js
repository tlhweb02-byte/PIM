// 分流测试页：浏览器逐个访问网站，读取对方看到的出口 IP。不请求本站后端。
// 由 modules/netcheck.py 与 netlib.js 拼在一起；远程内容一律用 textContent 写入。
(() => {
  const root = document.getElementById(CFG.root);
  if (!root || root.dataset.ready) return;
  root.dataset.ready = "1";

  // 响应头里带访客 IP 的站点（404 也能读到头）
  const header = (url, name) => async () => {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 8000);
    try {
      const r = await fetch(url, { signal: ctl.signal, cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer" });
      return r.headers.get(name);
    } finally { clearTimeout(timer); }
  };
  const firstIp = (s) => (String(s).match(IP_RE) || [])[0];
  const cf = (host) => async () => (await trace(host)).ip;
  const site = (host, name, key) => [name || logoKey(host), cf(host), key || logoKey(host)];
  const GROUPS = [
    ["国内", [
      ["IPIP", async () => (await json("https://myip.ipip.net/json")).data.ip, "ipip.net"],
      ["网易", header("https://necaptcha.nosdn.127.net/ip", "cdn-user-ip"), "netease"],
      ["字节跳动", header("https://perfops.byte-test.com/500b-bench.jpg", "x-request-ip"), "bytedance"],
      ["爱奇艺", async () => firstIp((await json("https://data.video.iqiyi.com/v.f4v")).t), "iqiyi"],
      site("www.cloudflare-cn.com", "Cloudflare 中国", "cloudflare.com"), site("www.qualcomm.cn", "高通中国", "qualcomm"), site("www.visa.cn", "Visa 中国", "visa"),
    ]],
    ["AI", ["claude.ai", "www.anthropic.com", "chatgpt.com", "openai.com", "sora.com", "grok.com", "x.ai", "www.perplexity.ai", "www.midjourney.com", "mistral.ai", "poe.com", "openrouter.ai", "character.ai"].map((h) => site(h))],
    ["社交", [site("gateway.discord.gg", "Discord", "discord.com"), ...["x.com", "medium.com", "signal.org", "www.linkedin.com", "www.pixiv.net", "www.patreon.com"].map((h) => site(h))]],
    ["加密货币", ["www.coinbase.com", "www.okx.com", "crypto.com"].map((h) => site(h))],
    ["办公与工具", [...["zoom.us", "wise.com", "www.notion.so", "www.shopify.com", "www.producthunt.com", "www.canva.com", "www.deepl.com", "www.udemy.com"].map((h) => site(h)),
      ["Amazon AWS", async () => firstIp(await get("https://checkip.amazonaws.com/")), "aws"]]],
    ["开发与静态资源", [...["www.cloudflare.com", "unpkg.com", "nodejs.org", "gitlab.com", "stackoverflow.com", "kali.download"].map((h) => site(h)),
      site("cdnjs.cloudflare.com", "cdnjs", "cdnjs"), site("registry.npmjs.org", "npm", "npmjs.org")]],
    ["流媒体", [site("www.crunchyroll.com")]],
  ];

  let hide = store.get(HIDE_KEY) !== "0", runId = 0;
  const show = (s) => (hide ? mask(s) : String(s));
  const list = [];

  const btnAgain = button("重新检测", () => run(), "cl-btn main");
  const btnHide = button("", () => { hide = !hide; store.set(HIDE_KEY, hide ? "1" : "0"); paint(); });
  const btnCopy = button("复制结果", async () => flash(btnCopy, await copyText(report()) ? "已复制" : "复制失败"));
  const alertBox = el("p", "cl-alert"), sum = el("div", "cl-sum");
  alertBox.setAttribute("role", "status");
  root.append(add(el("div", "cl-bar"), btnAgain, btnHide, btnCopy), alertBox, sum);
  GROUPS.forEach(([group, sites]) => {
    const card = add(el("section", "cl-card"), el("h4", "", group));
    sites.forEach(([name, fn, key]) => {
      const r = { group, name, fn, cells: [0, 1, 2, 3].map(() => el("span")) };
      list.push(r);
      card.append(add(el("div", "cl-site"), add(el("span"), logo(key), name), ...r.cells));
    });
    root.append(card);
  });
  const help = el("a", "cl-help", "分流不对？看看远程配置服务 →");
  help.href = "/ai";
  help.target = "_self";
  root.append(help);

  const kind = (r) => (r.state !== "ok" ? "" : !r.info ? "未知" : r.info.cc === "CN" ? "国内" : "国际");
  const place = (i) => (i ? [placeName(i.cc, i.country), i.city].filter(Boolean).join(" ") : "");
  const isp = (i) => (i && i.isp) || "";
  function sumText(i) {
    const n = el("span");
    put(n, [place(i), isp(i)].filter(Boolean).join(" · "));
    return n;
  }
  function paint() {
    btnHide.textContent = hide ? "显示 IP" : "隐藏 IP";
    btnHide.setAttribute("aria-pressed", String(hide));
    list.forEach((r) => {
      const [ip, loc, op, st] = r.cells, ok = r.state === "ok";
      ip.textContent = ok ? show(r.ip) : r.state === "bad" ? "—" : "…";
      put(loc, ok ? place(r.info) : "");
      op.textContent = ok ? isp(r.info) : "";
      st.textContent = ok ? kind(r) : r.state === "bad" ? "连不上" : "检测中";
      st.className = r.state === "bad" ? "bad" : !ok ? "wait" : kind(r) === "国内" ? "ok" : "";
    });
    const by = new Map();
    list.filter((r) => r.state === "ok").forEach((r) => by.set(r.ip, [...(by.get(r.ip) || []), r]));
    sum.replaceChildren(...[...by].sort((a, b) => b[1].length - a[1].length).map(([ip, rs]) =>
      add(el("div"), el("span", "", `${kind(rs[0])} · ${rs.length} 个网站`), el("b", "", show(ip)), sumText(rs[0].info))));
    sum.hidden = !by.size;
    judge();
  }
  function judge() {
    const done = list.filter((r) => r.state === "ok" || r.state === "bad").length, finished = done === list.length;
    btnAgain.disabled = btnCopy.disabled = !finished;
    let cls = "", text = `正在检测，已完成 ${done} / ${list.length}`;
    if (finished) {
      const home = list.filter((r) => r.group === "国内" && r.state === "ok"), ai = list.filter((r) => r.group === "AI");
      const names = (rs) => rs.map((r) => r.name).join("、");
      const aiCn = ai.filter((r) => kind(r) === "国内"), aiBad = ai.filter((r) => r.state === "bad");
      const homeCn = home.filter((r) => kind(r) === "国内"), homeOut = home.filter((r) => kind(r) === "国际");
      const aiIps = new Set(ai.filter((r) => r.state === "ok").map((r) => r.ip));
      if (aiCn.length) { cls = "bad"; text = `这些 AI 网站走了国内直连，需要加代理规则：${names(aiCn)}`; }
      else if (!home.length) { cls = "warn"; text = "国内网站都没有结果，无法核对分流。"; }
      else if (!homeCn.length && homeOut.length) { cls = "warn"; text = "国内网站也从境外出口访问：可能开了全局代理（改用规则模式再测），或你本来就在境外。"; }
      else if (homeOut.length) { cls = "warn"; text = `这些国内网站没有直连：${names(homeOut)}`; }
      else if (!homeCn.length) { cls = "warn"; text = "没有查到出口归属，无法核对分流，请稍后再测。"; }
      else if (aiBad.length) { cls = "warn"; text = `国内网站直连正常，但这些 AI 网站连不上：${names(aiBad)}`; }
      else { cls = "ok"; text = "分流正常：国内网站直连，AI 网站走境外出口。"; }
      if (cls !== "bad" && aiIps.size > 1) text += ` AI 网站共用了 ${aiIps.size} 个出口 IP，建议固定到同一个节点。`;
    }
    alertBox.className = "cl-alert " + cls;
    alertBox.textContent = text;
  }
  function report() {
    const out = ["分流测试 · Rako 工作台", new Date().toLocaleString("zh-CN", { hour12: false }), alertBox.textContent];
    GROUPS.forEach(([g]) => {
      out.push("", `【${g}】`);
      list.filter((r) => r.group === g).forEach((r) => out.push(`${r.name}：${r.state === "ok" ? [show(r.ip), noFlag(place(r.info)), kind(r)].filter(Boolean).join(" ") : "连不上"}`));
    });
    return out.concat("", "https://rako.im/split").join("\n");
  }

  async function run() {
    const id = ++runId, alive = () => id === runId && root.isConnected;
    Object.keys(ipCache).forEach((k) => delete ipCache[k]);
    list.forEach((r) => { r.state = "wait"; r.ip = ""; r.info = null; });
    paint();
    const queue = [...list];
    const worker = async () => {
      while (queue.length && alive()) {
        const r = queue.shift();
        const ip = await safe(r.fn());
        const info = ip ? await lookup(ip) : null;
        if (!alive()) return;
        Object.assign(r, ip ? { ip, info, state: "ok" } : { state: "bad" });
        paint();
      }
    };
    // 同时最多 6 个，避免一次建立太多连接
    await Promise.all(Array.from({ length: 6 }, worker));
  }
  run();
})();
