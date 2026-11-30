// 检测类页面（/Claude、/gpt、/split）的公共函数，由 modules/netcheck.py 拼在页面脚本前面
const HIDE_KEY = "rako_claude_hide";
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* 隐私模式下忽略 */ } },
};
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

const IP_RE = /(?:\d{1,3}\.){3}\d{1,3}|(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}/gi;
const mask = (s) => String(s).replace(IP_RE, (ip) => {
  const sep = ip.includes(":") ? ":" : ".";
  return ip.split(sep).slice(0, 2).join(sep) + sep + "*" + sep + "*";
});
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
// 国旗：文字里用国旗 emoji 表示，显示时换成图片（Windows 的 Chrome 不显示国旗 emoji），导出时去掉
const FLAG_RE = /[\u{1F1E6}-\u{1F1FF}]{2}/gu;
const flag = (cc) => (/^[A-Z]{2}$/.test(cc || "") ? String.fromCodePoint(...[...cc].map((c) => 0x1F1E6 + c.charCodeAt(0) - 65)) + " " : "");
const noFlag = (s) => String(s).replace(/[\u{1F1E6}-\u{1F1FF}]{2} ?/gu, "");
function icon(src, cls) {
  const i = el("img", cls);
  i.alt = "";
  i.addEventListener("error", () => i.remove());
  i.src = src;
  return i;
}
const LOGO_KEYS = new Set(CFG.logos);
// 没有图标的网站返回空字符串，不发请求
const logo = (key) => (LOGO_KEYS.has(key) ? icon(`/app/static/logos/${key}.png`, "cl-logo") : "");
// 把文字写进节点，其中的国旗换成图片；内容没变就不重画，避免国旗反复加载（用过 put 的节点不要再直接改 textContent）
function put(node, text) {
  const s = String(text), kids = [];
  if (node.dataset.text === s) return;
  node.dataset.text = s;
  let last = 0;
  for (const m of s.matchAll(FLAG_RE)) {
    const cc = [...m[0]].map((c) => String.fromCharCode(c.codePointAt(0) - 0x1F1E6 + 97)).join("");
    kids.push(s.slice(last, m.index), icon(`/app/static/flags/${cc}.png`, "cl-flag"));
    last = m.index + m[0].length;
  }
  node.replaceChildren(...kids, s.slice(last));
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
const placeName = (cc, fallback) => flag(cc) + countryName(cc, fallback);
// 网址对应的 Logo 文件名
const logoKey = (host) => host.replace(/^www\./, "");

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
