// Claude 检测页：全部在访客浏览器内检测，不请求本站后端。
// 远程接口返回的内容一律用 textContent 写入，不拼 HTML。
(() => {
  const root = document.getElementById("cl-root");
  if (!root || root.dataset.ready) return;
  root.dataset.ready = "1";

  const HIST_KEY = "rako_claude_hist", HIDE_KEY = "rako_claude_hide";
  // 明确不在 Claude 支持范围内的地区（只列确定的；其余请看官方名单）
  const BLOCKED = ["CN", "HK", "MO", "RU", "BY", "KP", "IR", "SY", "CU"];
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* 隐私模式下忽略 */ } },
  };
  let hide = store.get(HIDE_KEY) !== "0", runId = 0, data = {};

  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };
  const add = (parent, ...kids) => { parent.append(...kids); return parent; };
  const button = (text, fn, cls = "cl-btn") => {
    const b = el("button", cls, text);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  };

  // ---------- 页面骨架 ----------
  const STEPS = [["ip", "出口 IP"], ["split", "分流"], ["risk", "IP 风险"], ["leak", "泄露"], ["net", "连通性"], ["dev", "设备环境"]];
  const CARDS = [
    ["三个出口", [["dom", "国内网站"], ["cf", "Cloudflare"], ["claude", "Claude"], ["splitTxt", "判断"]]],
    ["出口 IP 属性", [["country", "国家 / 地区"], ["city", "城市"], ["type", "类型"], ["asn", "ASN"], ["isp", "运营商"], ["region", "Claude 支持地区"]]],
    ["IP 风险", [["vpn", "VPN"], ["proxy", "代理"], ["tor", "Tor"], ["dc", "机房 IP"], ["mobile", "移动网络"], ["riskScore", "风险分（0 最低）"]]],
    ["泄露", [["rtc", "WebRTC"], ["rtcIp", "WebRTC 公网 IP"], ["dns", "DNS"], ["dnsIp", "DNS 出口"]]],
    ["连通性", [["n0", "claude.ai"], ["n1", "api.anthropic.com"], ["n2", "www.anthropic.com"], ["status", "官方状态"]]],
    ["连接信息", [["colo", "接入节点"], ["warp", "WARP"], ["gateway", "Zero Trust 网关"], ["http", "HTTP 协议"], ["tls", "TLS"]]],
    ["设备环境", [["tz", "时区"], ["lang", "语言"], ["ua", "系统 / 浏览器"], ["cookie", "Cookie"], ["gpu", "WebGL 渲染器"], ["canvas", "Canvas 指纹"], ["webgl", "WebGL 指纹"]]],
  ];
  const LABELS = {};
  const rows = {}, steps = {};

  const btnAgain = button("重新检测", () => run(), "cl-btn main");
  const btnHide = button("", () => {
    hide = !hide;
    store.set(HIDE_KEY, hide ? "1" : "0");
    paintAll();
  });
  const btnCopy = button("复制报告", async () => flash(btnCopy, await copyText(report()) ? "已复制" : "复制失败"));
  const btnTxt = button("下载 TXT", () => download(new Blob([report()], { type: "text/plain;charset=utf-8" }), "txt"));
  const btnPng = button("下载图片", () => reportPng());
  const exportBtns = [btnCopy, btnTxt, btnPng];
  root.append(add(el("div", "cl-bar"), btnAgain, btnHide, ...exportBtns));

  const ipText = el("div", "cl-ip", "检测中"), where = el("small", "", " "), score = el("b", "", "—"), bar = el("i");
  const verdict = el("p", "cl-verdict", "");
  verdict.setAttribute("role", "status");
  root.append(add(el("div", "cl-top"),
    add(el("div"), el("small", "", "访问 Claude 的出口 IP"), ipText, where),
    add(el("div", "cl-score"), el("small", "", "可信分"), score),
    add(el("div", "cl-track"), bar), verdict));

  const stepBox = el("div", "cl-steps");
  STEPS.forEach(([k, name], i) => {
    steps[k] = { name, state: "wait", node: el("span", "wait", "检测中") };
    stepBox.append(add(el("div"), el("i", "", String(i + 1).padStart(2, "0")), document.createTextNode(name), steps[k].node));
  });
  root.append(stepBox);

  const grid = el("div", "cl-grid");
  CARDS.forEach(([title, items]) => {
    const dl = el("dl");
    items.forEach(([k, label]) => {
      LABELS[k] = label;
      rows[k] = { node: el("dd", "wait", "…"), text: "…", cls: "wait" };
      dl.append(add(el("div", "cl-row"), el("dt", "", label), rows[k].node));
    });
    grid.append(add(el("section", "cl-card"), el("h4", "", title), dl));
  });
  const histList = el("dl");
  const histHead = add(el("h4"), el("span", "", "出口记录"), button("清除", () => { store.set(HIST_KEY, "[]"); paintHist(); }, "cl-link"));
  grid.append(add(el("section", "cl-card"), histHead, histList));
  root.append(grid);

  const help = el("a", "cl-help", "有项目不正常？看看远程配置服务 →");
  help.href = "/ai";
  help.target = "_self";
  root.append(help);

  // ---------- 显示 ----------
  const IP_RE = /(?:\d{1,3}\.){3}\d{1,3}|(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}/gi;
  const mask = (s) => String(s).replace(IP_RE, (ip) => {
    const sep = ip.includes(":") ? ":" : ".";
    return ip.split(sep).slice(0, 2).join(sep) + sep + "*" + sep + "*";
  });
  const show = (s) => (hide ? mask(s) : String(s));
  function set(k, text, cls = "", isIp = false) {
    rows[k].text = text; rows[k].cls = cls; rows[k].isIp = isIp;
    rows[k].node.textContent = isIp ? show(text) : text;
    rows[k].node.className = cls;
  }
  const STATE = { ok: "正常", warn: "注意", bad: "异常", wait: "检测中" };
  function step(k, state, text) {
    steps[k].state = state;
    steps[k].node.className = state;
    steps[k].node.textContent = text || STATE[state];
    paintVerdict();
  }
  function paintVerdict() {
    const list = Object.values(steps), done = list.filter((s) => s.state !== "wait");
    bar.style.width = (done.length / list.length) * 100 + "%";
    const by = (st) => list.filter((s) => s.state === st).map((s) => s.name).join("、");
    const finished = done.length === list.length;
    exportBtns.forEach((b) => { b.disabled = !finished; });
    btnAgain.disabled = !finished;
    if (!finished) { verdict.className = "cl-verdict"; verdict.textContent = `正在检测，已完成 ${done.length} / ${list.length}`; return; }
    const bad = by("bad"), warn = by("warn");
    verdict.className = "cl-verdict " + (bad ? "bad" : warn ? "warn" : "ok");
    verdict.textContent = bad ? `需要处理：${bad}` : warn ? `基本可用，留意：${warn}` : "全部正常";
  }
  function paintAll() {
    btnHide.textContent = hide ? "显示 IP" : "隐藏 IP";
    btnHide.setAttribute("aria-pressed", String(hide));
    Object.values(rows).forEach((r) => { r.node.textContent = r.isIp ? show(r.text) : r.text; });
    if (data.ip) ipText.textContent = show(data.ip);
    paintHist();
  }
  const readHist = () => { try { const v = JSON.parse(store.get(HIST_KEY) || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } };
  function paintHist() {
    const list = readHist();
    histList.replaceChildren(...(list.length ? list.map((h) => add(el("div", "cl-row"),
      el("dt", "", new Date(h.t).toLocaleString("zh-CN", { hour12: false })),
      el("dd", "", `${show(h.ip)} ${h.loc || ""}`)))
      : [add(el("div", "cl-row"), el("dt", "", "还没有记录"))]));
  }
  function saveHist(ip, loc) {
    const list = readHist().filter((h) => h && h.ip !== ip);
    list.unshift({ t: Date.now(), ip, loc });
    store.set(HIST_KEY, JSON.stringify(list.slice(0, 10)));
    paintHist();
  }

  // ---------- 请求 ----------
  async function get(url, ms = 8000) {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), ms);
    try {
      const r = await fetch(url, { signal: ctl.signal, cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer" });
      if (!r.ok) throw new Error("HTTP " + r.status);
      return await r.text();
    } finally { clearTimeout(timer); }
  }
  const json = async (url, ms) => JSON.parse(await get(url, ms));
  const safe = (p) => p.catch(() => null);
  async function trace(host) {
    const out = {};
    (await get(`https://${host}/cdn-cgi/trace`)).split("\n").forEach((l) => { const i = l.indexOf("="); if (i > 0) out[l.slice(0, i)] = l.slice(i + 1); });
    if (!out.ip) throw new Error("没有 IP");
    return out;
  }
  async function domestic() {
    const d = (await json("https://myip.ipip.net/json")).data;
    const loc = d.location || [];
    const special = ["香港", "澳门", "台湾"].some((n) => (loc[1] || "").includes(n));
    return { ip: d.ip, cn: loc[0] === "中国" && !special, text: loc.filter(Boolean).join(" ") };
  }
  const ipCache = {};
  // 风险和归属信息：优先 ipquery.io（带风险），失败时用 ipwho.is（只有归属）
  function lookup(ip) {
    return ipCache[ip] || (ipCache[ip] = (async () => {
      const q = await safe(json(`https://api.ipquery.io/${encodeURIComponent(ip)}?format=json`));
      if (q && q.location) return { cc: q.location.country_code, country: q.location.country, city: [q.location.state, q.location.city].filter(Boolean).join(" "), tz: q.location.timezone, asn: q.isp && q.isp.asn, isp: q.isp && (q.isp.isp || q.isp.org), risk: q.risk };
      const w = await safe(json(`https://ipwho.is/${encodeURIComponent(ip)}`));
      if (w && w.success) return { cc: w.country_code, country: w.country, city: [w.region, w.city].filter(Boolean).join(" "), tz: w.timezone && w.timezone.id, asn: w.connection && "AS" + w.connection.asn, isp: w.connection && w.connection.isp, risk: null };
      delete ipCache[ip];
      return null;
    })());
  }
  const countryName = (cc, fallback) => { try { return new Intl.DisplayNames(["zh-CN"], { type: "region" }).of(cc); } catch (e) { return fallback || cc || "未知"; } };

  // ---------- 各项检测 ----------
  function checkSplit(c, f, d) {
    set("cf", f ? `${f.ip} ${countryName(f.loc)}` : "获取失败", f ? "" : "warn", true);
    set("dom", d ? `${d.ip} ${d.text}` : "获取失败", d ? "" : "warn", true);
    if (!c) { set("claude", "无法连接", "bad"); set("splitTxt", "连不上 Claude，无法判断", "bad"); return step("split", "bad"); }
    set("claude", `${c.ip} ${countryName(c.loc)}`, "", true);
    if (c.loc === "CN") { set("splitTxt", "Claude 没有走代理", "bad"); return step("split", "bad", "未走代理"); }
    if (!d) { set("splitTxt", "国内出口获取失败，无法判断", "warn"); return step("split", "warn"); }
    if (d.cn) { set("splitTxt", "国内直连，Claude 走代理，分流生效", "ok"); return step("split", "ok"); }
    set("splitTxt", d.ip === c.ip ? "国内网站和 Claude 走同一出口，可能是全局代理，或你本来就在境外" : "国内网站也从境外出口访问，可能未直连", "warn");
    step("split", "warn", "未分流");
  }

  function checkIp(c, info) {
    if (!c) {
      ["country", "city", "type", "asn", "isp", "region"].forEach((k) => set(k, "—", "wait"));
      ipText.textContent = "连不上 Claude";
      where.textContent = "请检查代理或规则";
      return step("ip", "bad", "无法连接");
    }
    const cc = (info && info.cc) || c.loc, blocked = BLOCKED.includes(c.loc);
    data.ip = c.ip;
    ipText.textContent = show(c.ip);
    where.textContent = [countryName(cc), info && info.city].filter(Boolean).join(" · ");
    set("country", countryName(cc, info && info.country));
    set("city", (info && info.city) || "未知");
    set("asn", (info && info.asn) || "未知");
    set("isp", (info && info.isp) || "未知");
    const r = info && info.risk;
    set("type", !r ? "未知" : r.is_datacenter ? "机房" : r.is_mobile ? "移动网络" : "非机房（住宅或企业宽带）", r ? (r.is_datacenter ? "warn" : "ok") : "wait");
    set("region", blocked ? "不支持" : "不在已知不支持地区", blocked ? "bad" : "ok");
    saveHist(c.ip, countryName(cc));
    step("ip", blocked ? "bad" : info ? "ok" : "warn", blocked ? "地区不支持" : "");
  }

  function checkRisk(c, info) {
    const r = info && info.risk;
    if (!r) {
      ["vpn", "proxy", "tor", "dc", "mobile", "riskScore"].forEach((k) => set(k, "没有数据", "wait"));
      score.textContent = "—";
      return step("risk", "warn", c ? "没有数据" : "无法检测");
    }
    const flag = (k, v, level) => set(k, v ? "是" : "否", v ? level : "ok");
    flag("vpn", r.is_vpn, "warn");
    flag("proxy", r.is_proxy, "warn");
    flag("tor", r.is_tor, "bad");
    flag("dc", r.is_datacenter, "warn");
    set("mobile", r.is_mobile ? "是" : "否");
    const raw = Number(r.risk_score) || 0;
    let s = 100 - raw;
    if (r.is_datacenter) s = Math.min(s, 60);
    if (r.is_vpn || r.is_proxy) s = Math.min(s, 50);
    if (r.is_tor) s = Math.min(s, 10);
    s = Math.max(0, Math.round(s));
    data.score = s;
    set("riskScore", String(raw), raw >= 70 ? "bad" : raw >= 30 ? "warn" : "ok");
    score.textContent = s;
    step("risk", s >= 75 ? "ok" : s >= 40 ? "warn" : "bad");
  }

  // 不含局域网、CGNAT、链路本地、ULA 和 mDNS 地址
  const isPublic = (ip) => !/^(10\.|127\.|0\.|169\.254\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.|198\.1[89]\.|::1?$|f[cd]|fe80)/i.test(ip) && !ip.endsWith(".local");
  function webrtcIps() {
    return new Promise((resolve) => {
      if (!window.RTCPeerConnection) return resolve(null);
      const ips = new Set();
      let pc;
      const end = () => { try { pc.close(); } catch (e) { /* 已关闭 */ } resolve([...ips]); };
      try {
        pc = new RTCPeerConnection({ iceServers: [{ urls: "stun:stun.cloudflare.com:3478" }, { urls: "stun:stun.l.google.com:19302" }] });
      } catch (e) { return resolve(null); }
      const timer = setTimeout(end, 5000);
      pc.onicecandidate = (e) => {
        if (!e.candidate) { clearTimeout(timer); return end(); }
        const p = e.candidate.candidate.split(" ");
        if (p[4] && isPublic(p[4])) ips.add(p[4]);
      };
      pc.createDataChannel("x");
      pc.createOffer().then((o) => pc.setLocalDescription(o)).catch(() => { clearTimeout(timer); end(); });
    });
  }
  async function dnsIps() {
    const hex = [...crypto.getRandomValues(new Uint8Array(20))].map((b) => b.toString(16).padStart(2, "0")).join("");
    const urls = [1, 2, 3].map((i) => `https://${hex}-${i}${Math.random().toString(36).slice(2, 8)}.ipleak.net/dnsdetection/`);
    const ips = new Set();
    const collect = (d) => d && d.ip && Object.keys(d.ip).forEach((ip) => ips.add(ip));
    (await Promise.all(urls.map((u) => safe(json(u, 10000))))).forEach(collect);
    // 第一轮可能还没登记完，再读一次
    collect(await safe(json(urls[0], 6000)));
    return [...ips].slice(0, 6);
  }
  async function checkLeak(c, d, info, alive) {
    const [rtc, dns] = await Promise.all([webrtcIps(), safe(dnsIps())]);
    if (!alive()) return;
    const exit = c && c.ip, exitCc = c && c.loc;
    let rtcState = "ok";
    set("rtcIp", rtc && rtc.length ? rtc.join("、") : "—", "", true);
    if (!rtc) set("rtc", "浏览器已禁用", "ok");
    else if (!rtc.length) set("rtc", "没有暴露公网 IP", "ok");
    else if (!c) { set("rtc", "缺少 Claude 出口，无法比较", "warn"); rtcState = "warn"; }
    else if (rtc.every((ip) => ip === exit)) set("rtc", "与 Claude 出口一致", "ok");
    else {
      // IPv4 / IPv6 可能不同：同一国家只提醒，不同国家算泄露
      const ccs = await Promise.all(rtc.filter((ip) => ip !== exit).map(lookup));
      if (!alive()) return;
      const other = ccs.some((i) => i && i.cc !== exitCc);
      rtcState = other ? "bad" : "warn";
      set("rtc", other ? "泄露：出现其他地区的 IP" : "与 Claude 出口不同，地区相同", rtcState);
    }
    let dnsState = "ok";
    if (!dns || !dns.length) { set("dns", "没有拿到结果", "warn"); set("dnsIp", "—", "wait"); dnsState = "warn"; }
    else {
      const infos = await Promise.all(dns.map(lookup));
      if (!alive()) return;
      set("dnsIp", dns.map((ip, i) => `${ip} ${infos[i] ? countryName(infos[i].cc) : ""}`.trim()).join("、"), "", true);
      const cn = infos.some((i) => i && i.cc === "CN");
      if (cn && exitCc && exitCc !== "CN") { set("dns", "出现国内 DNS", "warn"); dnsState = "warn"; }
      else set("dns", cn ? "国内 DNS" : "没有国内 DNS", "ok");
    }
    const worst = [rtcState, dnsState].includes("bad") ? "bad" : [rtcState, dnsState].includes("warn") ? "warn" : "ok";
    step("leak", worst);
  }

  async function checkNet(alive) {
    const hosts = ["claude.ai", "api.anthropic.com", "www.anthropic.com"];
    const ms = await Promise.all(hosts.map(async (h) => {
      // 先连一次，第二次量复用连接后的延迟
      if (!await safe(trace(h))) return null;
      const t = performance.now();
      return (await safe(trace(h))) ? Math.round(performance.now() - t) : null;
    }));
    if (!alive()) return;
    ms.forEach((v, i) => set("n" + i, v == null ? "连不上" : `${v} ms${v > 600 ? "，偏慢" : ""}`, v == null ? "bad" : v > 600 ? "warn" : "ok"));
    step("net", ms.some((v) => v == null) ? "bad" : ms.some((v) => v > 600) ? "warn" : "ok");
  }
  async function checkStatus(alive) {
    const s = await safe(json("https://status.claude.com/api/v2/status.json"));
    if (!alive()) return;
    const map = { none: ["正常", "ok"], minor: ["轻微故障", "warn"], major: ["较大故障", "bad"], critical: ["严重故障", "bad"], maintenance: ["维护中", "warn"] };
    const m = s && s.status && map[s.status.indicator];
    set("status", m ? m[0] : "获取失败", m ? m[1] : "wait");
  }

  const hash = (s) => { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); } return (h >>> 0).toString(16).toUpperCase().padStart(8, "0"); };
  function offsetOf(tz) {
    const now = new Date(Math.floor(Date.now() / 60000) * 60000);
    const p = {};
    new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" })
      .formatToParts(now).forEach((x) => { p[x.type] = Number(x.value); });
    return (Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - now.getTime()) / 60000;
  }
  function browserName() {
    const ua = navigator.userAgent;
    const os = /Windows/.test(ua) ? "Windows" : /iPhone|iPad/.test(ua) ? "iOS" : /Android/.test(ua) ? "Android" : /Mac OS X/.test(ua) ? "macOS" : /Linux/.test(ua) ? "Linux" : "未知系统";
    const m = ua.match(/(Edg|OPR|Firefox|FxiOS|CriOS|Chrome)\/([\d.]+)/) || (/Safari/.test(ua) && ua.match(/(Version)\/([\d.]+)/));
    const names = { Edg: "Edge", OPR: "Opera", FxiOS: "Firefox", CriOS: "Chrome", Version: "Safari" };
    return `${os} / ${m ? `${names[m[1]] || m[1]} ${m[2]}` : "未知浏览器"}`;
  }
  function checkDevice(c, info) {
    let state = "ok";
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "未知";
    let same = null;
    try { if (info && info.tz) same = offsetOf(tz) === offsetOf(info.tz); } catch (e) { same = null; }
    if (same === false) state = "warn";
    set("tz", same == null ? `${tz}（无法比较）` : same ? `${tz}（与出口一致）` : `${tz}（出口是 ${info.tz}）`, same == null ? "wait" : same ? "ok" : "warn");
    const langs = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language]).filter(Boolean);
    const zhCn = /^zh(-hans)?(-cn)?$/i.test(langs[0] || "") && c && c.loc !== "CN";
    if (zhCn) state = "warn";
    set("lang", langs.join(", "), zhCn ? "warn" : "ok");
    set("ua", browserName());
    set("cookie", navigator.cookieEnabled ? "已启用" : "已禁用", navigator.cookieEnabled ? "ok" : "warn");
    try {
      const cv = document.createElement("canvas");
      cv.width = 220; cv.height = 40;
      const g = cv.getContext("2d");
      g.font = "16px Arial"; g.fillStyle = "#0a7"; g.fillRect(8, 6, 90, 22);
      g.fillStyle = "#124"; g.fillText("Rako 检测 123", 12, 24);
      set("canvas", hash(cv.toDataURL()));
    } catch (e) { set("canvas", "不可用", "wait"); }
    try {
      const gl = document.createElement("canvas").getContext("webgl");
      const ext = gl.getExtension("WEBGL_debug_renderer_info");
      const name = String(gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
      set("gpu", name);
      const params = [gl.VERSION, gl.SHADING_LANGUAGE_VERSION, gl.MAX_TEXTURE_SIZE, gl.MAX_VERTEX_ATTRIBS, gl.MAX_VARYING_VECTORS].map((k) => gl.getParameter(k));
      set("webgl", hash([name, ...params, ...(gl.getSupportedExtensions() || [])].join("|")));
      const lose = gl.getExtension("WEBGL_lose_context");
      if (lose) lose.loseContext();
    } catch (e) { set("gpu", "不可用", "wait"); set("webgl", "不可用", "wait"); }
    step("dev", state);
  }

  // ---------- 报告 ----------
  function reportLines() {
    const out = ["Claude 检测报告 · Rako 工作台", new Date().toLocaleString("zh-CN", { hour12: false }), "",
      `出口 IP：${data.ip ? show(data.ip) : "连不上 Claude"}`, `可信分：${data.score == null ? "—" : data.score}`, `结论：${verdict.textContent}`];
    CARDS.forEach(([title, items]) => {
      out.push("", `【${title}】`);
      items.forEach(([k]) => out.push(`${LABELS[k]}：${rows[k].isIp ? show(rows[k].text) : rows[k].text}`));
    });
    return out.concat("", "https://rako.im/Claude");
  }
  const report = () => reportLines().join("\n");
  function flash(b, text) {
    const old = b.dataset.label || (b.dataset.label = b.textContent);
    b.textContent = text;
    setTimeout(() => { b.textContent = old; }, 1500);
  }
  async function copyText(text) {
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* 换旧方法 */ }
    const t = el("textarea");
    t.value = text;
    t.style.cssText = "position:fixed;opacity:0";
    document.body.append(t);
    t.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    t.remove();
    return ok;
  }
  function download(blob, ext) {
    const a = el("a"), url = URL.createObjectURL(blob);
    a.href = url;
    a.download = `claude-check-${new Date().toISOString().slice(0, 10)}.${ext}`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
  function reportPng() {
    const W = 800, P = 40, LH = 28, FONT = '-apple-system, "PingFang SC", "Microsoft YaHei", sans-serif';
    const cv = el("canvas"), g = cv.getContext("2d");
    g.font = `16px ${FONT}`;
    const lines = [];
    reportLines().forEach((line) => {
      let cur = "";
      for (const ch of line) {
        if (g.measureText(cur + ch).width > W - P * 2) { lines.push(cur); cur = ""; }
        cur += ch;
      }
      lines.push(cur);
    });
    cv.width = W * 2; cv.height = (P * 2 + lines.length * LH) * 2;
    g.scale(2, 2);
    g.fillStyle = "#FFFFFF"; g.fillRect(0, 0, W, cv.height);
    g.fillStyle = "#111111";
    lines.forEach((l, i) => {
      g.font = `${i === 0 || l.startsWith("【") ? "700 " : ""}16px ${FONT}`;
      g.fillText(l, P, P + 18 + i * LH);
    });
    cv.toBlob((b) => b && download(b, "png"), "image/png");
  }

  // ---------- 主流程 ----------
  async function run() {
    const id = ++runId;
    const alive = () => id === runId && root.isConnected;
    data = {};
    Object.keys(ipCache).forEach((k) => delete ipCache[k]);
    Object.keys(rows).forEach((k) => set(k, "…", "wait"));
    Object.keys(steps).forEach((k) => step(k, "wait"));
    ipText.textContent = "检测中"; where.textContent = " "; score.textContent = "—";
    paintAll();

    checkStatus(alive);
    const net = checkNet(alive);
    const [c, f, d] = await Promise.all([safe(trace("claude.ai")), safe(trace("www.cloudflare.com")), safe(domestic())]);
    if (!alive()) return;
    checkSplit(c, f, d);
    const on = (v) => (v == null ? "—" : v === "off" ? "未启用" : "已启用");
    set("colo", c ? c.colo : "—");
    set("warp", on(c && c.warp));
    set("gateway", on(c && c.gateway));
    set("http", c ? c.http : "—");
    set("tls", c ? c.tls : "—");
    const info = c ? await lookup(c.ip) : null;
    if (!alive()) return;
    checkIp(c, info);
    checkRisk(c, info);
    checkDevice(c, info);
    await Promise.all([checkLeak(c, d, info, alive), net]);
  }
  run();
})();
