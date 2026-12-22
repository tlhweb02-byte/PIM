(function () {
function __rakoBuiltinApp(__html__) {
"use strict";
(() => {
  // src/account/protocol.ts
  var ACCOUNT_PREFIX = "acct:";

  // src/account/main.ts
  var STORAGE_KEY = "rako-account";
  function isStoredAccount(v) {
    const a = v;
    return !!a && typeof a.token === "string" && !!a.user && typeof a.user.username === "string";
  }
  function post(msg) {
    figma.ui.postMessage(msg);
  }
  function handleAccountMessage(msg) {
    if (typeof msg?.type !== "string" || !msg.type.startsWith(ACCOUNT_PREFIX)) return false;
    const m = msg;
    if (m.type === "acct:load") {
      figma.clientStorage.getAsync(STORAGE_KEY).then((v) => post({ type: "acct:state", account: isStoredAccount(v) ? v : null })).catch(() => post({ type: "acct:state", account: null }));
    } else if (m.type === "acct:save") {
      if (isStoredAccount(m.account)) figma.clientStorage.setAsync(STORAGE_KEY, m.account).catch(() => {
      });
    } else if (m.type === "acct:clear") {
      figma.clientStorage.deleteAsync(STORAGE_KEY).catch(() => {
      });
    }
    return true;
  }

  // src/plugin.js
  var Core = /* @__PURE__ */ (() => {
    const PREFIXES = [
      "tab_header_",
      "tab_content_",
      "longslider_",
      "scroller_",
      "inactive_",
      "hotspot_",
      "content_",
      "active_",
      "panel_",
      "base_",
      "cut_",
      "tab_"
    ];
    const CANON = {
      "base_": "base_",
      "cut_": "cut_",
      "hotspot_": "hotspot_",
      "tab_": "tab_",
      "tab_header_": "tab_header_",
      "tab_content_": "tab_content_",
      "active_": "active_",
      "inactive_": "inactive_",
      "panel_": "panel_",
      "longslider_": "LongSlider_",
      "scroller_": "scroller_",
      "content_": "content_"
    };
    const MAX_CUSTOM = 20;
    const CUSTOM_OK = /^[㐀-鿿A-Za-z0-9]*$/;
    const ACTION_RE = /全部|更多|查看|详情|购买|抢购|领取|领券|立即|去看看|去逛逛|马上|进入|了解|入会|报名|预约|收藏|加购|more|shop|buy/i;
    const SELECTED_RE = /^(yes|true|on|1|active|selected|checked|current|选中|已选|已选中|选择|是|开|激活|高亮)$/i;
    const UNSELECTED_RE = /^(no|false|off|0|inactive|unselected|default|normal|未选中|未选|否|关|默认|常态)$/i;
    function parseName(name) {
      const raw = String(name || "");
      const lower = raw.toLowerCase();
      for (const p of PREFIXES) {
        if (lower.startsWith(p)) return { prefix: p, custom: raw.slice(p.length), raw };
      }
      return null;
    }
    function sanitize(text) {
      return String(text || "").replace(/[^㐀-鿿A-Za-z0-9]/g, "").slice(0, MAX_CUSTOM);
    }
    function makeName(prefix, custom) {
      return CANON[prefix] + sanitize(custom);
    }
    function levenshtein(a, b) {
      const m = a.length, n = b.length;
      const d = Array.from({ length: m + 1 }, (_, i) => [i].concat(new Array(n).fill(0)));
      for (let j = 1; j <= n; j++) d[0][j] = j;
      for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) {
        d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      }
      return d[m][n];
    }
    function nearMissPrefix(name) {
      const m = String(name).toLowerCase().match(/^([a-z_]+?)[_\-\s]/);
      const head = m ? m[1] + "_" : "";
      if (!head || head.length < 3) return null;
      for (const p of PREFIXES) {
        if (head !== p && levenshtein(head, p) <= 1) return CANON[p];
      }
      if (/^[a-z]+-/.test(String(name).toLowerCase())) {
        const alt = String(name).toLowerCase().replace(/^([a-z]+)-/, "$1_");
        const hit = parseName(alt);
        if (hit) return CANON[hit.prefix];
      }
      return null;
    }
    function dedupe(entries, taken) {
      const used = new Set((taken || []).map((s) => s.toLowerCase()));
      const groups = /* @__PURE__ */ new Map();
      for (const e of entries) {
        const k = e.name.toLowerCase();
        if (!groups.has(k)) groups.set(k, []);
        groups.get(k).push(e);
      }
      for (const [k, list] of groups) {
        if (list.length === 1 && !used.has(k)) {
          used.add(k);
          continue;
        }
        let i = 1;
        for (const e of list) {
          const p = parseName(e.name);
          const prefix = p ? CANON[p.prefix] : "";
          const base = p ? p.custom : e.name;
          let name;
          do {
            const suffix = String(i++);
            name = prefix + base.slice(0, MAX_CUSTOM - suffix.length) + suffix;
          } while (used.has(name.toLowerCase()));
          e.name = name;
          used.add(name.toLowerCase());
        }
      }
      return entries;
    }
    const isVisible = (n) => n.visible !== false;
    const hasKids = (n) => "children" in n && n.children;
    function absBox(n) {
      const b = n.absoluteBoundingBox;
      if (b) return { x: b.x, y: b.y, w: b.width, h: b.height };
      const t = n.absoluteTransform;
      return { x: t[0][2], y: t[1][2], w: n.width, h: n.height };
    }
    function origin(n) {
      const t = n.absoluteTransform;
      return { x: t[0][2], y: t[1][2] };
    }
    function isAutoLayout(n) {
      return n && "layoutMode" in n && n.layoutMode && n.layoutMode !== "NONE";
    }
    function hasPaint(n) {
      const vis = (arr) => Array.isArray(arr) && arr.some((p) => p.visible !== false && (p.opacity === void 0 || p.opacity > 0));
      return "fills" in n && n.fills !== figma.mixed && vis(n.fills) || "strokes" in n && vis(n.strokes) || "effects" in n && Array.isArray(n.effects) && n.effects.some((e) => e.visible !== false);
    }
    function firstText(n) {
      if (n.type === "TEXT") return sanitize(n.characters);
      if (!hasKids(n)) return "";
      const texts = n.findAllWithCriteria({ types: ["TEXT"] }).filter((t) => {
        let p = t;
        while (p && p !== n) {
          if (!isVisible(p)) return false;
          p = p.parent;
        }
        return sanitize(t.characters).length > 0;
      });
      texts.sort((a, b) => {
        const A = absBox(a), B = absBox(b);
        return Math.abs(A.y - B.y) > 4 ? A.y - B.y : A.x - B.x;
      });
      return texts.length ? sanitize(texts[0].characters) : "";
    }
    function labelOf(n, fallback) {
      return firstText(n) || sanitize(n.name).replace(/^(Frame|Group|Rectangle|Instance|Component)\d*/i, "") || fallback;
    }
    function visibleKids(n) {
      return hasKids(n) ? n.children.filter(isVisible) : [];
    }
    function isBgName(name) {
      const p = parseName(name);
      return !!p && p.prefix === "cut_" && /^(bg|background|背景图?)$/i.test(p.custom);
    }
    function similar(a, b) {
      return Math.abs(a.width - b.width) <= 2 && Math.abs(a.height - b.height) <= 2;
    }
    const PLACEHOLDER_RE = /^(标题)?(文案|文字|标题|按钮|标签|名称|选项|内容|tab|text|label|title|button)?(文案|标签|名称)?\d*$/i;
    function tabLabels(texts, forceNumber) {
      const seen = new Set(texts.map((s) => s.toLowerCase()));
      if (forceNumber || seen.size !== texts.length || texts.some((s) => PLACEHOLDER_RE.test(s))) return texts.map((_, i) => "tab" + (i + 1));
      return texts.slice();
    }
    function panelName(label) {
      const m = /^tab(\d+)$/i.exec(label);
      return "panel_" + (m ? m[1] : sanitize(label));
    }
    function contains(a, b, tol) {
      return a.x <= b.x + tol && a.y <= b.y + tol && a.x + a.w >= b.x + b.w - tol && a.y + a.h >= b.y + b.h - tol;
    }
    function isBackground(n, container) {
      const kids = visibleKids(container);
      return kids.length > 1 && kids[0] === n && n.width >= container.width * 0.85 && n.height >= container.height * 0.85;
    }
    function findPanels(parent, list, count) {
      if (!hasKids(parent) || parent.type === "INSTANCE" || count < 2) return null;
      const horizontal = list.width >= list.height;
      const frames = parent.children.filter((k) => k !== list && hasKids(k) && k.children.length && (horizontal ? k.width >= list.width * 0.8 : k.height >= list.height * 0.8));
      for (const f of frames) {
        let group = frames.filter((k) => similar(f, k));
        if (group.length === count + 1 && isVisible(group[0]) && parent.children[0] === group[0]) group = group.slice(1);
        if (group.length === count) return group;
      }
      return null;
    }
    function orderPanels(panels, texts) {
      const byName = texts.map((s) => panels.filter((p) => s && sanitize(p.name).includes(s)));
      if (byName.every((l) => l.length === 1) && new Set(byName.map((l) => l[0].id)).size === panels.length) return { panels: byName.map((l) => l[0]), sure: true };
      const xs = panels.map((p) => Math.round(p.x));
      if (new Set(xs).size === panels.length) return { panels: panels.slice().sort((a, b) => a.x - b.x), sure: true };
      return { panels: panels.slice().sort((a, b) => Number(isVisible(b)) - Number(isVisible(a))), sure: false };
    }
    function findContent(wrapper, list) {
      const all = visibleKids(wrapper);
      const li = all.indexOf(list), lb = absBox(list);
      const sibs = all.filter((k) => k !== list);
      const area = (k) => k.width * k.height;
      const framed = sibs.filter((k) => hasKids(k));
      const pool = framed.length ? framed : sibs;
      const front = pool.filter((k) => !(all.indexOf(k) < li && contains(absBox(k), lb, 2)));
      const best = (l) => l.slice().sort((a, b) => Math.abs(area(a) - area(b)) <= area(a) * 0.05 ? all.indexOf(b) - all.indexOf(a) : area(b) - area(a))[0];
      const f = best(front), any = best(pool);
      if (!any) return null;
      if (f && area(f) >= area(any) * 0.25) return f;
      const back = pool.filter((k) => area(k) >= area(any) * 0.5);
      return back[back.length - 1];
    }
    async function detectTabList(container) {
      const kids = visibleKids(container);
      if (kids.length < 2 || !kids.every((k) => k.type === "INSTANCE")) return null;
      const mains = [];
      for (const k of kids) mains.push(await k.getMainComponentAsync());
      if (mains.some((m) => !m)) return null;
      const setOf = (m) => m.parent && m.parent.type === "COMPONENT_SET" ? m.parent : null;
      const set = setOf(mains[0]);
      if (!set || mains.some((m) => setOf(m) !== set)) return null;
      const defs = set.componentPropertyDefinitions;
      for (const prop of Object.keys(defs)) {
        const def = defs[prop];
        if (def.type !== "VARIANT") continue;
        const opts = def.variantOptions || [];
        if (opts.length < 2) continue;
        let active = opts.find((o) => SELECTED_RE.test(o));
        let inactive = opts.find((o) => UNSELECTED_RE.test(o));
        const values = kids.map((k) => k.componentProperties[prop] && k.componentProperties[prop].value);
        if (!active || !inactive) {
          const count = {};
          values.forEach((v) => {
            count[v] = (count[v] || 0) + 1;
          });
          const once = Object.keys(count).filter((v) => count[v] === 1);
          if (Object.keys(count).length === 2 && once.length === 1) {
            active = once[0];
            inactive = Object.keys(count).find((v) => v !== active);
          }
        }
        if (active && inactive && active !== inactive) {
          return { list: container, items: kids, prop, active, inactive, setName: set.name };
        }
      }
      return null;
    }
    function hiddenLayers(root, keep) {
      const own = [], inInstance = [];
      const walk = (n, inInst) => {
        if (!hasKids(n)) return;
        for (const c of n.children) {
          if (!isVisible(c) && !(keep && keep.has(c.id))) {
            (inInst ? inInstance : own).push(c);
            continue;
          }
          walk(c, inInst || c.type === "INSTANCE");
        }
      };
      walk(root, false);
      return { own, inInstance };
    }
    async function findAllTabs(root) {
      const out = [];
      const stack = [root];
      while (stack.length) {
        const n = stack.shift();
        if (!hasKids(n) || n.type === "INSTANCE") continue;
        const hit = await detectTabList(n);
        if (hit) {
          out.push(hit);
          continue;
        }
        for (const c of visibleKids(n)) stack.push(c);
      }
      return out;
    }
    async function findTab(root) {
      const stack = [root];
      while (stack.length) {
        const n = stack.shift();
        if (!hasKids(n) || n.type === "INSTANCE") continue;
        const hit = await detectTabList(n);
        if (hit) return hit;
        for (const c of visibleKids(n)) stack.push(c);
      }
      return null;
    }
    function findSliders(root, exclude) {
      const out = [];
      const walk = (n) => {
        if (!hasKids(n) || n.type === "INSTANCE" || exclude.has(n.id)) return;
        for (const c of visibleKids(n)) {
          const kids = visibleKids(c);
          if ((c.type === "FRAME" || c.type === "COMPONENT") && c.clipsContent && kids.length === 1 && kids[0].width > c.width + 1 && !parseName(c.name)) {
            out.push({ scroller: c, content: kids[0] });
          } else {
            walk(c);
          }
        }
      };
      walk(root);
      return out;
    }
    function findCards(node, minSize) {
      const cards = [];
      const walk = (n) => {
        if (!hasKids(n) || n.type === "INSTANCE") return;
        const kids = visibleKids(n).filter((k) => k.type !== "TEXT" && k.width >= minSize && k.height >= minSize);
        const used = /* @__PURE__ */ new Set();
        for (let i = 0; i < kids.length; i++) {
          if (used.has(i)) continue;
          const group = [i];
          for (let j = i + 1; j < kids.length; j++) if (!used.has(j) && similar(kids[i], kids[j])) group.push(j);
          if (group.length >= 2) group.forEach((g) => {
            used.add(g);
            cards.push(kids[g]);
          });
        }
        for (let i = 0; i < kids.length; i++) if (!used.has(i)) walk(kids[i]);
      };
      walk(node);
      return cards;
    }
    function findActions(node, skip) {
      const out = [];
      if (!hasKids(node)) return out;
      const area = node.width * node.height;
      const texts = node.findAllWithCriteria({ types: ["TEXT"] });
      for (const t of texts) {
        const s = sanitize(t.characters);
        if (!s || s.length > 8 || !ACTION_RE.test(s)) continue;
        let hidden = false, inSkip = false;
        for (let p2 = t; p2 && p2 !== node; p2 = p2.parent) {
          if (!isVisible(p2)) hidden = true;
          if (skip.has(p2.id)) inSkip = true;
        }
        if (hidden || inSkip) continue;
        let target = t;
        const p = t.parent;
        if (p === node && node.height <= 80 && texts.length <= 2) target = node;
        else if (p && p !== node && p.type !== "PAGE" && p.width * p.height < area * 0.25 && p.width < node.width * 0.6) target = p;
        out.push({ node: target, label: s });
      }
      return out;
    }
    function pathIds(root, nodes) {
      const ids = /* @__PURE__ */ new Set();
      for (const n of nodes) for (let p = n.parent; p && p !== root; p = p.parent) ids.add(p.id);
      return ids;
    }
    function outsideItems(root, stops) {
      const path = pathIds(root, stops), skip = new Set(stops.map((n) => n.id)), out = [];
      const walk = (n) => visibleKids(n).forEach((c) => {
        if (path.has(c.id)) walk(c);
        else if (!skip.has(c.id)) out.push(c);
      });
      walk(root);
      return out;
    }
    async function buildPlan(root, opts) {
      opts = Object.assign({ hotspots: true, flatten: true, fillPanels: false, keepNamed: true, liftWrapper: true, removeHidden: true, numberTabs: false, minCard: 40 }, opts || {});
      figma.skipInvisibleInstanceChildren = false;
      const warnings = [];
      const plan = { rootId: root.id, rootName: root.name, steps: [], warnings, tab: null, flatten: !!opts.flatten };
      if (root.type !== "FRAME") warnings.push("\u9009\u4E2D\u7684\u4E0D\u662F Frame\uFF1Abase_ \u5FC5\u987B\u662F Frame\u3002");
      const rootParsed = parseName(root.name);
      plan.steps.push({
        kind: "rename",
        id: root.id,
        role: "base_",
        from: root.name,
        // 已经有 base_ 但带括号等符号的，去掉符号（手册：自定义名称只能用中英文和数字）
        name: rootParsed && rootParsed.prefix === "base_" ? rootParsed.custom ? makeName("base_", rootParsed.custom) : root.name : makeName("base_", sanitize(root.name.replace(/^(Frame|Group)\s*\d*$/i, "")) || firstText(root) || "\u9875\u9762")
      });
      const tabs = await findAllTabs(root);
      const tabDone = tabs.some((x) => /^(in)?active_/i.test(x.list.name));
      const tab = tabDone ? null : tabs[0] || null;
      if (tabDone) warnings.push("\u8FD9\u4E2A\u753B\u677F\u7684 TAB \u5DF2\u7ECF\u5904\u7406\u8FC7\uFF0C\u4E0D\u518D\u91CD\u590D\u5904\u7406\u3002\u8981\u91CD\u505A\u8BF7\u5148\u64A4\u9500\uFF0C\u6216\u6362\u6CA1\u6539\u540D\u7684\u539F\u7A3F\u3002");
      if (tab && tabs.length > 1) warnings.push(`\u8BC6\u522B\u5230 ${tabs.length} \u7EC4 TAB \u6309\u94AE\u3002\u56E2\u961F\u8981\u6C42\u300C\u4E0D\u80FD\u53CC tab\u300D\uFF1A\u53EA\u4F1A\u628A\u7B2C\u4E00\u7EC4\uFF08${tabs[0].items.length} \u4E2A\u6309\u94AE\uFF09\u505A\u6210 tab_\uFF0C\u5176\u4ED6\u8BF7\u5408\u5E76\u6216\u6539\u6210\u56FE\u7247\u3002`);
      const contentJobs = [];
      if (tab) {
        const list = tab.list;
        const wrapper = list.parent;
        const texts = tab.items.map((it) => firstText(it));
        const labels = tabLabels(texts, opts.numberTabs);
        let panels = findPanels(wrapper, list, tab.items.length), content = null;
        if (!panels) {
          content = findContent(wrapper, list);
          const inner = content && findPanels(content, list, tab.items.length);
          if (inner && content.children.length === inner.length) panels = inner;
        }
        const ordered = panels && orderPanels(panels, texts);
        if (ordered) {
          panels = ordered.panels;
          const off = panels.filter((p) => !isVisible(p)).length;
          if (off) warnings.push(`\u6709 ${off} \u4E2A TAB \u9762\u677F\u662F\u9690\u85CF\u7684\uFF0C\u5E94\u7528\u65F6\u4F1A\u663E\u793A\u51FA\u6765\u5E76\u6A2A\u5411\u6392\u5F00\uFF08\u4E0D\u4F1A\u5F53\u9690\u85CF\u56FE\u5C42\u5220\u6389\uFF09\u3002`);
          if (!ordered.sure) warnings.push("TAB \u9762\u677F\u53E0\u653E\u5728\u4E00\u8D77\uFF0C\u5206\u4E0D\u51FA\u5148\u540E\uFF0C\u6309\u56FE\u5C42\u987A\u5E8F\u5BF9\u5E94\u6309\u94AE\uFF0C\u8BF7\u6838\u5BF9 panel_ \u7684\u5185\u5BB9\u3002");
        }
        const activeIndex = Math.max(0, tab.items.findIndex((it) => it.componentProperties[tab.prop] && it.componentProperties[tab.prop].value === tab.active));
        plan.tab = {
          // 批量时用来判断几个画板的按钮是不是同一套（同一分区、同一组件、文字和顺序都相同）
          key: JSON.stringify([root.parent ? root.parent.id : "", tab.setName, tab.prop, tab.active, tab.inactive, list.width >= list.height, texts, labels]),
          rest: content ? await restSignature(root, list, content) : "",
          activeIndex,
          wrapperId: wrapper.id,
          wrapperIsRoot: wrapper === root,
          listId: list.id,
          contentId: content ? content.id : null,
          panelIds: panels ? panels.map((p) => p.id) : null,
          prop: tab.prop,
          active: tab.active,
          inactive: tab.inactive,
          setName: tab.setName,
          fillPanels: !!opts.fillPanels && !!content && !panels,
          prefix: labels[activeIndex],
          // 内容里的图层名带着它，复制面板时换成各自的 TAB 名
          items: tab.items.map((it, i) => ({ id: it.id, label: labels[i], from: it.name, text: texts[i] }))
        };
        if (!content && !panels) warnings.push("TAB \u65C1\u8FB9\u6CA1\u6709\u627E\u5230\u5185\u5BB9\u533A\uFF0Ctab_content_ \u9700\u8981\u624B\u52A8\u8865 panel_\u3002");
        const job = (n, i) => contentJobs.push(!hasKids(n) || n.type === "INSTANCE" ? { container: n.parent, only: n, inPanel: true, label: labels[i], panel: i } : { container: n, inPanel: true, label: labels[i], panel: i });
        if (panels) panels.forEach(job);
        else if (content) job(content, activeIndex);
        const stops = [list].concat(content || [], panels || []);
        const outside = outsideItems(root, stops);
        plan.tab.bgCount = outside.length;
        for (const n of outside) contentJobs.push({ container: n.parent, only: n, hotOnly: true });
      } else if (!tabDone) {
        contentJobs.push({ container: root });
      }
      const hidden = hiddenLayers(root, new Set(plan.tab && plan.tab.panelIds || []));
      plan.hidden = { own: hidden.own.length, inInstance: hidden.inInstance.length };
      if (hidden.own.length) {
        warnings.push(opts.removeHidden ? `\u6709 ${hidden.own.length} \u4E2A\u9690\u85CF\u56FE\u5C42\uFF0C\u5E94\u7528\u65F6\u4F1A\u5220\u9664\uFF08\u56E2\u961F\u8981\u6C42\uFF1A\u4E0D\u80FD\u6709\u9690\u85CF\uFF09\u3002` : `\u6709 ${hidden.own.length} \u4E2A\u9690\u85CF\u56FE\u5C42\uFF0C\u56E2\u961F\u8981\u6C42\u300C\u4E0D\u80FD\u6709\u9690\u85CF\u300D\uFF0C\u5EFA\u8BAE\u52FE\u9009\u300C\u5220\u9664\u9690\u85CF\u56FE\u5C42\u300D\u3002`);
      }
      if (hidden.inInstance.length) warnings.push(`\u7EC4\u4EF6\u5B9E\u4F8B\u5185\u90E8\u6709 ${hidden.inInstance.length} \u4E2A\u9690\u85CF\u56FE\u5C42\uFF0C\u63D2\u4EF6\u5220\u4E0D\u4E86\uFF0C\u9700\u8981\u5728\u4E3B\u7EC4\u4EF6\u91CC\u5220\u6389\u6216\u5206\u79BB\u5B9E\u4F8B\u3002`);
      const sliderExclude = new Set(tab ? [tab.list.id] : []);
      const sliders = findSliders(root, sliderExclude);
      plan.sliders = sliders.map((s, i) => {
        const label = labelOf(s.scroller, "\u957F\u56FE" + (i + 1));
        return { scrollerId: s.scroller.id, contentId: s.content.id, label };
      });
      const sliderIds = new Set(plan.sliders.map((s) => s.scrollerId));
      const cutEntries = [];
      const hotEntries = [];
      for (const job of contentJobs) {
        let c = job.container;
        if (!job.inPanel && !job.only && c === root) {
          let w = c, chain = [];
          while (true) {
            const ks = visibleKids(w);
            if (ks.length === 1 && hasKids(ks[0]) && ks[0].type !== "INSTANCE" && !parseName(ks[0].name) && !sliderIds.has(ks[0].id)) {
              chain.push(ks[0]);
              w = ks[0];
            } else break;
          }
          if (chain.length && opts.liftWrapper) {
            plan.lift = { wrapperIds: chain.map((n) => n.id), innerId: w.id };
          }
          c = chain.length ? w : c;
        }
        const targets = job.only ? [job.only] : visibleKids(c);
        for (const t of targets) {
          if (sliderIds.has(t.id)) continue;
          const parsed = parseName(t.name);
          if (parsed && opts.keepNamed) continue;
          const bg = isBackground(t, c);
          const pre = job.label || "";
          if (!job.hotOnly) cutEntries.push({ kind: "rename", id: t.id, role: "cut_", from: t.name, name: makeName("cut_", pre + (bg ? "bg" : labelOf(t, "\u56FE\u7247"))), container: c.id });
          if (opts.hotspots) {
            const cards = bg ? [] : findCards(t, opts.minCard);
            const cardIds = new Set(cards.map((x) => x.id));
            const holder = job.hotOnly ? root.id : c.id;
            cards.forEach((card) => hotEntries.push({ kind: "hotspot", targetId: card.id, containerId: holder, role: "hotspot_", from: "\u5361\u7247 " + card.name, name: makeName("hotspot_", pre + labelOf(card, "\u5361\u7247")), panel: job.panel }));
            for (const a of findActions(t, cardIds)) hotEntries.push({ kind: "hotspot", targetId: a.node.id, containerId: holder, role: "hotspot_", from: "\u6309\u94AE " + a.label, name: makeName("hotspot_", pre + a.label), panel: job.panel });
          }
        }
      }
      plan.addBg = !tab && !tabDone && root.type === "FRAME" && hasPaint(root) && !cutEntries.some((e) => isBgName(e.name)) && !root.findAll((n) => isBgName(n.name)).length;
      for (const s of sliders) {
        for (const k of visibleKids(s.content)) {
          if (parseName(k.name) && opts.keepNamed) continue;
          cutEntries.push({ kind: "rename", id: k.id, role: "cut_", from: k.name, name: makeName("cut_", labelOf(k, "\u56FE\u7247")), container: s.content.id });
        }
      }
      const tabNames = plan.tab || plan.addBg ? ["cut_bg"] : [];
      if (plan.tab) plan.tab.items.forEach((it) => tabNames.push("cut_" + it.label + "\u9009\u4E2D", "cut_" + it.label + "\u672A\u9009\u4E2D", panelName(it.label)));
      const renamedIds = new Set(cutEntries.map((e) => e.id).concat(root.id));
      const kept = root.findAll((n) => !renamedIds.has(n.id) && !!parseName(n.name)).map((n) => n.name);
      dedupe(cutEntries.concat(hotEntries), tabNames.concat(kept));
      plan.steps.push(...cutEntries, ...hotEntries);
      if (plan.tab) plan.tab.items.forEach((it) => {
        delete it.text;
      });
      if (plan.tab && plan.tab.fillPanels && plan.tab.items.length > 1) {
        warnings.push(`\u5185\u5BB9\u533A\u53EA\u6709 1 \u4EFD\uFF0C\u4F1A\u590D\u5236\u6210 ${plan.tab.items.length} \u4E2A panel_ \u5E76\u6A2A\u5411\u6392\u5F00\uFF0C\u590D\u5236\u51FA\u6765\u7684\u8BF7\u6362\u6210\u5404\u81EA TAB \u7684\u5185\u5BB9\u3002`);
      }
      return plan;
    }
    async function get(id) {
      const n = await figma.getNodeByIdAsync(id);
      if (!n) throw new Error("\u627E\u4E0D\u5230\u56FE\u5C42 " + id + "\uFF08\u662F\u5426\u5DF2\u88AB\u5220\u9664\uFF1F\u8BF7\u91CD\u65B0\u751F\u6210\u9884\u89C8\uFF09");
      return n;
    }
    function placeAt(node, parent, absX, absY) {
      if (isAutoLayout(parent)) node.layoutPositioning = "ABSOLUTE";
      while (parent.type === "GROUP") parent = parent.parent;
      const o = origin(parent);
      node.x = absX - o.x;
      node.y = absY - o.y;
    }
    function newFrame(name, w, h) {
      const f = figma.createFrame();
      f.name = name;
      f.fills = [];
      f.clipsContent = false;
      f.resize(Math.max(1, w), Math.max(1, h));
      return f;
    }
    function wrapInPlace(node, name) {
      const parent = node.parent;
      const idx = parent.children.indexOf(node);
      const f = newFrame(name, node.width, node.height);
      const o = origin(node);
      const abs = node.layoutPositioning === "ABSOLUTE";
      parent.insertChild(idx, f);
      if (isAutoLayout(parent) && !abs) {
        f.layoutSizingHorizontal = "FIXED";
        f.layoutSizingVertical = "FIXED";
        if ("layoutAlign" in node) f.layoutAlign = node.layoutAlign === "STRETCH" ? "INHERIT" : node.layoutAlign;
      } else {
        placeAt(f, parent, o.x, o.y);
      }
      f.appendChild(node);
      if ("layoutPositioning" in node && node.layoutPositioning === "ABSOLUTE") node.layoutPositioning = "AUTO";
      node.x = 0;
      node.y = 0;
      return f;
    }
    function unclip(node, root) {
      for (let n = node; n; n = n.parent) {
        if ("clipsContent" in n && n.clipsContent) n.clipsContent = false;
        if (n === root) break;
      }
    }
    function visibleTexts(n) {
      return n.findAllWithCriteria({ types: ["TEXT"] }).filter((t) => {
        for (let p = t; p && p !== n; p = p.parent) if (!isVisible(p)) return false;
        return true;
      });
    }
    async function syncTexts(n, texts) {
      const nodes = visibleTexts(n);
      if (nodes.length !== texts.length) return nodes.length === 0;
      for (let i = 0; i < nodes.length; i++) {
        if (nodes[i].characters === texts[i]) continue;
        try {
          const len = nodes[i].characters.length;
          for (const f of len ? nodes[i].getRangeAllFontNames(0, len) : [nodes[i].fontName]) await figma.loadFontAsync(f);
          nodes[i].characters = texts[i];
        } catch (e) {
          return false;
        }
      }
      return true;
    }
    function flattenOne(f, keepOrder) {
      if (!isAutoLayout(f)) return false;
      const kids = f.children.slice(), w = f.width, h = f.height, reversed = f.itemReverseZIndex;
      const boxes = kids.map((k) => ({ x: k.x, y: k.y, w: k.width, h: k.height }));
      f.layoutMode = "NONE";
      if (f.width !== w || f.height !== h) f.resizeWithoutConstraints(w, h);
      if (reversed && !keepOrder) kids.slice().reverse().forEach((k) => f.appendChild(k));
      kids.forEach((k, i) => {
        const b = boxes[i];
        if (k.type !== "TEXT" && "resizeWithoutConstraints" in k && (Math.abs(k.width - b.w) > 0.01 || Math.abs(k.height - b.h) > 0.01)) k.resizeWithoutConstraints(b.w, b.h);
        if (Math.abs(k.x - b.x) > 1e-3) k.x = b.x;
        if (Math.abs(k.y - b.y) > 1e-3) k.y = b.y;
      });
      return true;
    }
    function flatten(root, keepOrderIds) {
      const res = { frames: 0, instances: 0 };
      const walk = (n) => {
        if (n.type === "INSTANCE" || n.type === "COMPONENT" || n.type === "COMPONENT_SET") {
          if (isAutoLayout(n)) res.instances++;
          return;
        }
        if (n.type === "FRAME" && flattenOne(n, keepOrderIds && keepOrderIds.has(n.id))) res.frames++;
        if (hasKids(n)) n.children.slice().forEach(walk);
      };
      walk(root);
      return res;
    }
    function copyCorners(from, to) {
      for (const k of ["topLeftRadius", "topRightRadius", "bottomLeftRadius", "bottomRightRadius"]) if (from[k]) to[k] = from[k];
    }
    function paintCopy(n, name) {
      const r = figma.createRectangle();
      r.name = name;
      r.resize(Math.max(1, n.width), Math.max(1, n.height));
      r.fills = "fills" in n && Array.isArray(n.fills) ? n.fills : [];
      if ("strokes" in n && n.strokes.length) {
        r.strokes = n.strokes;
        if (typeof n.strokeWeight === "number") r.strokeWeight = n.strokeWeight;
        if (n.strokeAlign) r.strokeAlign = n.strokeAlign;
      }
      if ("effects" in n && n.effects.length) r.effects = n.effects;
      if (typeof n.opacity === "number") r.opacity = n.opacity;
      copyCorners(n, r);
      return r;
    }
    function paintShows(n) {
      if (!hasPaint(n)) return false;
      const solid = (x) => {
        const f = "fills" in x && Array.isArray(x.fills) ? x.fills.filter((p2) => p2.visible !== false) : [];
        return f.length === 1 && f[0].type === "SOLID" && (f[0].opacity === void 0 || f[0].opacity === 1) ? f[0].color : null;
      };
      const has = (x, k) => k in x && Array.isArray(x[k]) && x[k].some((p2) => p2.visible !== false);
      const c = solid(n);
      if (!c || has(n, "strokes") || has(n, "effects")) return true;
      let p = n.parent;
      while (p && p.type !== "PAGE" && p.type !== "SECTION" && !hasPaint(p)) p = p.parent;
      const u = p && p.type !== "PAGE" && p.type !== "SECTION" ? solid(p) : null;
      return !u || ["r", "g", "b"].some((k) => Math.abs(u[k] - c[k]) > 2e-3);
    }
    function addHotspot(container, target, name) {
      const b = absBox(target);
      const r = figma.createRectangle();
      r.name = name;
      r.fills = [];
      r.resize(Math.max(1, b.w), Math.max(1, b.h));
      container.appendChild(r);
      placeAt(r, container, b.x, b.y);
      return r;
    }
    function liftChildren(root, wrappers, inner) {
      const created = [];
      for (const k of inner.children.slice()) {
        const b = origin(k);
        root.appendChild(k);
        placeAt(k, root, b.x, b.y);
      }
      let bg = 0;
      for (let i = wrappers.length - 1; i >= 0; i--) {
        const w = wrappers[i];
        if (!w || w.removed) continue;
        const wrapperIds = new Set(wrappers.filter(Boolean).map((x) => x.id));
        const others = w.children.filter((c) => !wrapperIds.has(c.id));
        if (others.length) continue;
        if (!hasPaint(w)) {
          w.remove();
          continue;
        }
        const b = origin(w);
        for (const c of w.children.slice()) {
          const o = origin(c);
          w.parent.appendChild(c);
          placeAt(c, w.parent, o.x, o.y);
        }
        root.insertChild(0, w);
        placeAt(w, root, b.x, b.y);
        bg++;
        w.name = "cut_bg" + (bg > 1 || root.findAll((n) => n !== w && n.name === "cut_bg").length ? bg + 1 : "");
        created.push(w.id);
      }
      return created;
    }
    const missTextWarning = (labels) => `${labels.join("\u3001")} \u7684\u9009\u4E2D / \u672A\u9009\u4E2D\u6587\u5B57\u6CA1\u80FD\u81EA\u52A8\u540C\u6B65\uFF0C\u8BF7\u6838\u5BF9\u6309\u94AE\u6587\u5B57\u3002`;
    async function setTabStates(activeList, inactiveList, t) {
      activeList.name = "active_";
      inactiveList.name = "inactive_";
      const missText = [];
      const inactiveKids = visibleKids(inactiveList);
      const activeKids = visibleKids(activeList);
      for (let i = 0; i < t.items.length; i++) {
        const label = sanitize(t.items[i].label) || "TAB" + (i + 1);
        const a = activeKids[i], n = inactiveKids[i];
        const texts = n ? visibleTexts(n).map((x) => x.characters) : [];
        let ok = true;
        if (n) {
          n.setProperties({ [t.prop]: t.inactive });
          n.name = "cut_" + label + "\u672A\u9009\u4E2D";
          ok = await syncTexts(n, texts);
        }
        if (a) {
          a.setProperties({ [t.prop]: t.active });
          a.name = "cut_" + label + "\u9009\u4E2D";
          ok = await syncTexts(a, texts) && ok;
        }
        if (!ok) missText.push(label);
      }
      return missText;
    }
    async function restSignature(root, list, content) {
      const path = /* @__PURE__ */ new Set();
      for (const n of [list, content]) for (let p = n; p; p = p.parent) {
        path.add(p.id);
        if (p === root) break;
      }
      const out = [];
      const walk = async (n) => {
        if (n === list || n === content || !isVisible(n)) return;
        if (!path.has(n.id)) {
          const main = n.type === "INSTANCE" ? await n.getMainComponentAsync() : null;
          out.push([n.type, Math.round(n.width), n.type === "TEXT" ? n.characters : "", main ? main.id : "", "fills" in n && Array.isArray(n.fills) ? n.fills : ""]);
        }
        if (hasKids(n)) for (const c of n.children) await walk(c);
      };
      await walk(root);
      return JSON.stringify(out);
    }
    function shareTabs(plans) {
      const groups = /* @__PURE__ */ new Map();
      for (const p of plans) {
        const t = p.tab;
        if (!t) continue;
        t.shared = t.keep = false;
        t.unshared = "";
        if (t.skip || t.panelIds || !t.contentId) continue;
        groups.set(t.key, (groups.get(t.key) || []).concat(p));
      }
      const shared = [];
      for (const g of groups.values()) {
        if (g.length < 2) continue;
        const count = (r) => g.filter((p) => p.tab.rest === r).length;
        const rest = g.map((p) => p.tab.rest).reduce((a, b) => count(b) > count(a) ? b : a);
        const used = /* @__PURE__ */ new Set(), members = [];
        for (const p of g) {
          const t = p.tab;
          if (t.rest !== rest) t.unshared = "TAB \u4EE5\u5916\u7684\u56FE\u5C42\u548C\u5176\u4ED6\u5206\u7C7B\u9875\u4E0D\u4E00\u6837\uFF0C\u4E0D\u5408\u5E76\uFF0C\u5355\u72EC\u751F\u6210\u5B8C\u6574 TAB\u3002";
          else if (used.has(t.activeIndex)) t.unshared = "\u9009\u4E2D\u7684 TAB \u548C\u53E6\u4E00\u4E2A\u753B\u677F\u76F8\u540C\uFF0C\u4E0D\u5408\u5E76\uFF0C\u5355\u72EC\u751F\u6210\u5B8C\u6574 TAB\u3002";
          else {
            used.add(t.activeIndex);
            members.push(p);
          }
        }
        if (members.length < 2) continue;
        members.sort((a, b) => a.tab.activeIndex - b.tab.activeIndex);
        members.forEach((p, i) => {
          p.tab.shared = true;
          p.tab.keep = i === 0;
        });
        shared.push(members);
      }
      return shared;
    }
    const PANEL_GAP = 40;
    async function buildTab(members) {
      const main = members[0], root = main.root, t = main.plan.tab, log = main.log;
      const labels = t.items.map((it, i) => sanitize(it.label) || "tab" + (i + 1));
      const list = await get(t.listId);
      const W = root.width, H0 = root.height;
      const pages = [];
      let mainPath = null;
      for (const m of members) {
        const mt = m.plan.tab, l = await get(mt.listId), nodes = [];
        for (const id of mt.panelIds || (mt.contentId ? [mt.contentId] : [])) nodes.push(await get(id));
        const path = pathIds(m.root, [l].concat(nodes));
        flattenOne(m.root);
        for (const id of path) {
          const n = await get(id);
          if (n.type === "FRAME") flattenOne(n);
        }
        if (m === main) mainPath = path;
        const shown = nodes.find(isVisible) || nodes[0];
        const o = origin(m.root);
        nodes.forEach((n, i) => {
          const a = origin(shown);
          pages.push({ m, node: n, index: mt.panelIds ? i : mt.activeIndex, at: { x: a.x - o.x, y: a.y - o.y } });
        });
      }
      pages.sort((a, b) => a.index - b.index);
      const H = Math.max(...members.map((m) => m.root.height));
      const grow = H - H0;
      const contentEnd = Math.max(0, ...pages.filter((p) => p.m === main).map((p) => p.at.y + p.node.height));
      const tabFrame = newFrame("tab_", W, H), tc = newFrame("tab_content_", W, H);
      root.appendChild(tabFrame);
      placeAt(tabFrame, root, origin(root).x, origin(root).y);
      tabFrame.appendChild(tc);
      tc.x = tc.y = 0;
      log.created.push(tabFrame.id, tc.id);
      const panels = [];
      for (const pg of pages) {
        const n = pg.node, label = labels[pg.index];
        const p = newFrame(panelName(label), W, Math.max(pg.m.root.height, pg.at.y + n.height));
        p.clipsContent = true;
        tc.appendChild(p);
        p.x = p.y = 0;
        n.visible = true;
        const o = origin(n);
        const put = (k) => {
          const q = origin(k);
          p.appendChild(k);
          k.x = pg.at.x + q.x - o.x;
          k.y = pg.at.y + q.y - o.y;
        };
        const hot = [];
        for (const h of pg.m.log.hot) if (h.panel === pg.index) {
          const r = await figma.getNodeByIdAsync(h.id);
          if (r) hot.push(r);
        }
        if (!hasKids(n) || n.type === "INSTANCE") put(n);
        else {
          if (n.type === "FRAME") flattenOne(n);
          if (paintShows(n)) {
            const r = paintCopy(n, makeName("cut_", label + "bg"));
            p.appendChild(r);
            r.x = pg.at.x;
            r.y = pg.at.y;
            log.created.push(r.id);
          }
          const box = absBox(n);
          if (n.clipsContent && visibleKids(n).some((k) => !contains(box, absBox(k), 1))) {
            n.name = "\u5185\u5BB9";
            put(n);
          } else {
            n.children.slice().forEach(put);
            if (!n.removed) n.remove();
          }
        }
        hot.forEach(put);
        panels[pg.index] = p;
        log.created.push(p.id);
      }
      if (t.fillPanels && members.length === 1 && pages.length === 1) {
        const src = panels[pages[0].index], old = t.prefix;
        labels.forEach((label, i) => {
          if (panels[i]) return;
          const c = src.clone();
          c.name = panelName(label);
          tc.appendChild(c);
          namedLayers(c).forEach((n) => {
            const p = parseName(n.name);
            if (p.custom) n.name = makeName(p.prefix, label + (p.custom.startsWith(old) ? p.custom.slice(old.length) : p.custom));
          });
          panels[i] = c;
          log.created.push(c.id);
        });
      }
      let x = 0;
      for (const p of panels.filter(Boolean)) {
        tc.appendChild(p);
        p.x = x;
        p.y = 0;
        x += p.width + PANEL_GAP;
      }
      const lo = origin(list), bar = paintShows(list) ? paintCopy(list, "TAB\u5E95\u6761") : null;
      const header = newFrame("tab_header_", list.width, list.height);
      tabFrame.appendChild(header);
      placeAt(header, tabFrame, lo.x, lo.y);
      if (hasPaint(list)) {
        list.fills = [];
        if ("strokes" in list) list.strokes = [];
        if ("effects" in list) list.effects = [];
      }
      const activeList = list.clone();
      header.appendChild(activeList);
      header.appendChild(list);
      if ("layoutPositioning" in list && list.layoutPositioning === "ABSOLUTE") list.layoutPositioning = activeList.layoutPositioning = "AUTO";
      list.x = list.y = activeList.y = 0;
      activeList.x = W + PANEL_GAP;
      const missText = await setTabStates(activeList, list, t);
      if (missText.length) log.warnings.push(missTextWarning(missText));
      log.created.push(header.id, activeList.id);
      log.mutated.push(list.id);
      const top = origin(root);
      if (grow > 0) {
        const rest = root.children.filter((c) => c !== tabFrame);
        const stretch = (n) => {
          if (mainPath.has(n.id)) {
            visibleKids(n).forEach(stretch);
            if (n.type === "FRAME") n.resizeWithoutConstraints(n.width, n.height + grow);
            return;
          }
          const y = origin(n).y - top.y;
          if (y >= contentEnd - 1 && y > 0) n.y += grow;
          else if (["FRAME", "RECTANGLE"].includes(n.type) && n.height >= H0 * 0.5 && y + n.height >= H0 - 2) n.resizeWithoutConstraints(n.width, n.height + grow);
        };
        rest.forEach(stretch);
        root.resizeWithoutConstraints(W, H);
      }
      const bg = newFrame("cut_bg", W, H);
      bg.clipsContent = true;
      if (Array.isArray(root.fills)) bg.fills = root.fills;
      copyCorners(root, bg);
      root.insertChild(0, bg);
      placeAt(bg, root, top.x, top.y);
      log.created.push(bg.id);
      const outside = [];
      const move = (n, to) => {
        const o = origin(n);
        to.appendChild(n);
        placeAt(n, to, o.x, o.y);
      };
      const settle = (n) => {
        if (mainPath.has(n.id) && parseName(n.name)) n.name = "\u80CC\u666F";
        if (parseName(n.name) && !isBgName(n.name)) {
          outside.push(n);
          return;
        }
        if (hasKids(n) && n.type !== "INSTANCE" && namedLayers(n).some((c) => !isBgName(c.name))) {
          if (hasPaint(n)) {
            const r = paintCopy(n, "\u80CC\u666F"), o = origin(n);
            bg.appendChild(r);
            placeAt(r, bg, o.x, o.y);
          }
          n.children.slice().forEach(settle);
          outside.filter((k) => k.parent === n).forEach((k) => move(k, root));
          if (!n.removed) n.remove();
          return;
        }
        if (mainPath.has(n.id) && !hasPaint(n) && !n.children.length) {
          n.remove();
          return;
        }
        if (isBgName(n.name)) n.name = "\u80CC\u666F";
        move(n, bg);
      };
      root.children.filter((c) => c !== bg && c !== tabFrame).forEach(settle);
      if (bar) {
        bg.appendChild(bar);
        placeAt(bar, bg, lo.x, lo.y);
      }
      outside.forEach((n) => move(n, root));
      root.clipsContent = false;
      for (const m of members.slice(1)) m.root.remove();
      dedupe(namedLayers(root).filter((n) => ["cut_", "hotspot_", "longslider_"].includes(parseName(n.name).prefix)));
    }
    function namedLayers(root) {
      const out = [];
      const walk = (n) => {
        if (!hasKids(n) || n.type === "INSTANCE") return;
        for (const c of n.children) {
          const p = parseName(c.name);
          if (p) out.push(c);
          if (!p || p.prefix !== "cut_") walk(c);
        }
      };
      walk(root);
      return out;
    }
    function makeRoom(root) {
      const parent = root.parent;
      if (!parent || parent.type !== "PAGE" && parent.type !== "SECTION") return "";
      const o = origin(root);
      let w = root.width, h = root.height;
      for (const n of namedLayers(root)) if (/^(panel_|active_)/i.test(n.name)) {
        const b = absBox(n);
        w = Math.max(w, b.x - o.x + b.w);
        h = Math.max(h, b.y - o.y + b.h);
      }
      const self = { x: root.x, y: root.y, w: root.width, h: root.height };
      const others = parent.children.filter((c) => c !== root && isVisible(c) && c.type !== "SLICE" && "width" in c).map((c) => ({ x: c.x, y: c.y, w: c.width, h: c.height })).filter((b) => !contains(b, self, 1));
      const over = (b, ww, hh) => root.x < b.x + b.w && root.x + ww > b.x && root.y < b.y + b.h && root.y + hh > b.y;
      let moved = "";
      if (others.some((b) => over(b, w, h) && !over(b, self.w, self.h))) {
        root.y = Math.max(...others.map((b) => b.y + b.h), self.y + self.h) + 80;
        moved = "\u53F3\u8FB9\u653E\u4E0D\u4E0B\u6A2A\u5411\u6392\u5F00\u7684 TAB\uFF0C\u5DF2\u628A\u300C" + root.name + "\u300D\u632A\u5230\u65C1\u8FB9\u753B\u677F\u7684\u4E0B\u65B9\u3002";
      }
      if (parent.type === "SECTION") {
        const r = root.x + w, b = root.y + h;
        if (r > parent.width || b > parent.height) parent.resizeWithoutConstraints(r > parent.width ? r + 80 : parent.width, b > parent.height ? b + 80 : parent.height);
      }
      return moved;
    }
    async function applyBatch(plans, opts) {
      const groups = shareTabs(plans);
      const results = [], done = /* @__PURE__ */ new Map(), merged = [];
      for (const plan of plans) {
        const root = await figma.getNodeByIdAsync(plan.rootId);
        if (!root) {
          results.push({ name: plan.rootName, error: "\u627E\u4E0D\u5230\u753B\u677F" });
          continue;
        }
        try {
          let removed = 0;
          if (opts && opts.removeHidden) removed = await removeHidden(root, plan.tab && !plan.tab.skip && plan.tab.panelIds);
          const log = await applyPlan(plan, true);
          const item = { name: root.name, log, removed, root, tab: !!plan.tab && !plan.tab.skip };
          done.set(plan, item);
          results.push(item);
        } catch (e) {
          results.push({ name: plan.rootName, error: e && e.message || String(e) });
        }
      }
      for (const g of groups) {
        const ok = g.filter((p) => done.has(p)).map((p) => Object.assign({ plan: p }, done.get(p)));
        if (!ok.length) continue;
        try {
          await buildTab(ok);
          merged.push({ id: ok[0].root.id, name: ok[0].root.name, boards: ok.length });
          ok.slice(1).forEach((m) => {
            done.get(m.plan).root = null;
          });
        } catch (e) {
          results.push({ name: ok[0].name, error: "\u5206\u7C7B\u9875\u6CA1\u80FD\u5408\u5E76\uFF1A" + (e && e.message || String(e)) });
        }
      }
      for (const r of results) if (r.root && r.tab && !r.root.removed) {
        const w = makeRoom(r.root);
        if (w) r.log.warnings.push(w);
      }
      for (const r of results) {
        const root = r.root;
        delete r.root;
        if (!root || root.removed) continue;
        try {
          r.report = await validate(root, opts);
        } catch (e) {
          r.error = e && e.message || String(e);
        }
      }
      return { results, merged };
    }
    async function applyPlan(plan, inBatch) {
      const root = await get(plan.rootId);
      const log = { renamed: 0, hotspots: 0, flattened: 0, hot: [], created: [], mutated: [], warnings: [] };
      const t = plan.tab && !plan.tab.skip ? plan.tab : null;
      if (plan.flatten) log.flattened = flatten(root, new Set(t ? [t.listId] : [])).frames;
      const hot = plan.steps.filter((s) => s.kind === "hotspot" && !s.skip);
      for (const s of hot) {
        const target = await figma.getNodeByIdAsync(s.targetId);
        const container = await figma.getNodeByIdAsync(s.containerId);
        if (!target || !container) continue;
        const r = addHotspot(container, target, s.name);
        log.hotspots++;
        log.created.push(r.id);
        log.hot.push({ id: r.id, panel: s.panel });
      }
      for (const s of plan.steps.filter((x) => x.kind === "rename" && !x.skip)) {
        const n = await figma.getNodeByIdAsync(s.id);
        if (!n) continue;
        if (n.name !== s.name) {
          n.name = s.name;
          log.renamed++;
          log.mutated.push(n.id);
        }
      }
      if (plan.lift && !plan.tab) {
        const ws = [];
        for (const id of plan.lift.wrapperIds) ws.push(await figma.getNodeByIdAsync(id));
        const inner = await figma.getNodeByIdAsync(plan.lift.innerId);
        if (inner) log.created.push(...liftChildren(root, ws, inner));
      }
      if (plan.addBg) {
        const r = paintCopy(root, "cut_bg"), o = origin(root);
        r.opacity = 1;
        root.insertChild(0, r);
        placeAt(r, root, o.x, o.y);
        log.created.push(r.id);
      }
      for (const s of plan.sliders || []) {
        if (s.skip) continue;
        const sc = await figma.getNodeByIdAsync(s.scrollerId);
        const ct = await figma.getNodeByIdAsync(s.contentId);
        if (!sc || !ct) continue;
        const ls = wrapInPlace(sc, makeName("longslider_", s.label));
        sc.name = "scroller_";
        ct.name = "content_";
        unclip(sc, root);
        log.created.push(ls.id);
        log.mutated.push(sc.id, ct.id);
      }
      if (t && !t.shared) {
        await buildTab([{ root, plan, log }]);
        const w = inBatch ? "" : makeRoom(root);
        if (w) log.warnings.push(w);
      }
      return log;
    }
    async function validate(root, opts) {
      opts = Object.assign({ viewport: 726 }, opts || {});
      const issues = [];
      const add = (level, node, msg) => issues.push({ level, id: node ? node.id : null, name: node ? node.name : "", msg });
      const stats = { named: 0 };
      const page = root.parent && (root.parent.type === "PAGE" || root.parent.type === "SECTION") ? root.parent : null;
      const rp = parseName(root.name);
      if (!rp || rp.prefix !== "base_") add("error", root, "\u6839\u8282\u70B9\u6CA1\u6709 base_ \u524D\u7F00");
      if (root.type !== "FRAME") add("error", root, "base_ \u5FC5\u987B\u662F Frame\uFF08\u73B0\u5728\u662F " + root.type + "\uFF09");
      if (Math.round(root.width) !== opts.viewport) add("warn", root, `base_ \u5BBD\u5EA6 ${Math.round(root.width)}\uFF0C\u624B\u518C\u8981\u6C42 ${opts.viewport}\uFF08\u82E5\u6309\u500D\u7387\u51FA\u56FE\u53EF\u5FFD\u7565\uFF09`);
      if (page) {
        const bases = page.children.filter((c) => {
          const p = parseName(c.name);
          return p && p.prefix === "base_";
        });
        if (bases.length > 1 && page.type === "PAGE") add("warn", root, `\u5F53\u524D\u9875\u9762\u6709 ${bases.length} \u4E2A base_\uFF0C\u5BFC\u5165\u65F6\u4E00\u4E2A\u9879\u76EE\u53EA\u5141\u8BB8\u4E00\u4E2A base_\uFF0C\u8BF7\u5206\u522B\u590D\u5236\u5404\u81EA\u7684\u94FE\u63A5`);
      }
      if (!root.visible) add("error", root, "base_ \u662F\u9690\u85CF\u72B6\u6001");
      const names = /* @__PURE__ */ new Map();
      const panelNames = /* @__PURE__ */ new Map();
      let tabCount = 0;
      const STRUCTURAL = ["tab_", "tab_header_", "tab_content_", "active_", "inactive_", "scroller_", "content_"];
      function checkName(n, p) {
        stats.named++;
        if (/^\s/.test(n.name)) add("error", n, "\u540D\u79F0\u524D\u9762\u6709\u7A7A\u683C\uFF0C\u7EA6\u5B9A\u5B57\u6BB5\u5FC5\u987B\u6253\u5934");
        if (!CUSTOM_OK.test(p.custom)) {
          const bad = p.custom.replace(/[㐀-鿿A-Za-z0-9]/g, "");
          add("error", n, `\u81EA\u5B9A\u4E49\u540D\u79F0\u542B\u4E0D\u5141\u8BB8\u7684\u5B57\u7B26\u300C${bad.replace(/ /g, "\u7A7A\u683C")}\u300D\uFF0C\u53EA\u80FD\u7528\u4E2D\u82F1\u6587\u548C\u6570\u5B57`);
        }
        if (p.custom.length > MAX_CUSTOM) add("error", n, `\u81EA\u5B9A\u4E49\u540D\u79F0 ${p.custom.length} \u4E2A\u5B57\uFF0C\u8D85\u8FC7 ${MAX_CUSTOM}`);
        if (["cut_", "hotspot_", "panel_"].includes(p.prefix) && !p.custom) add("warn", n, `${CANON[p.prefix]} \u6CA1\u6709\u81EA\u5B9A\u4E49\u540D\u79F0\uFF0C\u5EFA\u8BAE\u8865\u4E0A\uFF08\u4FBF\u4E8E\u70ED\u533A\u94FE\u63A5\u548C\u57CB\u70B9\uFF09`);
        if (!STRUCTURAL.includes(p.prefix)) {
          const k = n.name.toLowerCase();
          names.set(k, (names.get(k) || []).concat(n));
        }
      }
      function walk(n, ctx) {
        if (!hasKids(n)) return;
        for (const c of n.children) {
          if (!c.visible) continue;
          const p = parseName(c.name);
          if (!p) {
            const near = nearMissPrefix(c.name);
            if (near) add("warn", c, `\u540D\u79F0\u50CF\u662F\u62FC\u9519\u7684\u7EA6\u5B9A\u5B57\u6BB5\uFF0C\u53EF\u80FD\u60F3\u5199 ${near}`);
            if (ctx.inCut) continue;
            if (c.type !== "INSTANCE") walk(c, ctx);
            continue;
          }
          checkName(c, p);
          const pre = p.prefix;
          if (pre === "base_") add("error", c, "base_ \u91CC\u9762\u53C8\u51FA\u73B0 base_\uFF08\u4E00\u4E2A\u9879\u76EE\u53EA\u5141\u8BB8\u4E00\u4E2A\uFF09");
          if (pre === "scroller_" && ctx.parentPrefix !== "longslider_") add("error", c, "scroller_ \u5FC5\u987B\u76F4\u63A5\u653E\u5728 LongSlider_ \u4E0B");
          if (pre === "tab_") {
            tabCount++;
            if (ctx.inTab) add("error", c, "\u4E0D\u652F\u6301 TAB \u5D4C\u5957 TAB");
            checkTab(c);
            walk(c, Object.assign({}, ctx, { inTab: true, parentPrefix: pre }));
            continue;
          }
          if (pre === "longslider_") {
            if (ctx.inSlider) add("error", c, "\u4E0D\u652F\u6301\u957F\u56FE\u6ED1\u52A8\u5D4C\u5957\u957F\u56FE\u6ED1\u52A8");
            checkSlider(c);
            walk(c, Object.assign({}, ctx, { inSlider: true, parentPrefix: pre }));
            continue;
          }
          if (pre === "panel_") {
            const k = p.custom.toLowerCase();
            panelNames.set(k, (panelNames.get(k) || []).concat(c));
          }
          if (pre === "cut_") {
            continue;
          }
          if (c.type !== "INSTANCE") walk(c, Object.assign({}, ctx, { parentPrefix: pre }));
        }
      }
      function named(n, prefix) {
        return visibleKids(n).filter((k) => {
          const p = parseName(k.name);
          return p && p.prefix === prefix;
        });
      }
      function countCuts(n) {
        return visibleKids(n).filter((k) => {
          const p = parseName(k.name);
          return p && p.prefix === "cut_";
        }).length;
      }
      function checkTab(tab) {
        const headers = named(tab, "tab_header_");
        const contents = named(tab, "tab_content_");
        if (!headers.length) {
          add("error", tab, "tab_ \u4E0B\u7F3A\u5C11 tab_header_");
        }
        if (!contents.length) add("error", tab, "tab_ \u4E0B\u7F3A\u5C11 tab_content_");
        if (headers.length > 1) add("error", tab, "tab_ \u4E0B\u6709\u591A\u4E2A tab_header_");
        if (contents.length > 1) add("error", tab, "tab_ \u4E0B\u6709\u591A\u4E2A tab_content_");
        const h = headers[0], ct = contents[0];
        if (ct) {
          const ps = named(ct, "panel_");
          const covered = ps.some((p, i) => ps.slice(i + 1).some((q) => {
            const A = absBox(p), B = absBox(q);
            return Math.min(A.x + A.w, B.x + B.w) - Math.max(A.x, B.x) > A.w * 0.5 && Math.min(A.y + A.h, B.y + B.h) - Math.max(A.y, B.y) > A.h * 0.5;
          }));
          if (covered) add("warn", ct, "panel_ \u53E0\u653E\u5728\u4E00\u8D77\u4E92\u76F8\u906E\u6321\uFF0C\u5EFA\u8BAE\u6A2A\u5411\u6392\u5F00");
          for (const p of ps) {
            const n0 = issues.length;
            checkClipped(p, "TAB \u9762\u677F");
            if (issues.length > n0) break;
          }
        }
        if (h) {
          const act = named(h, "active_"), ina = named(h, "inactive_");
          if (!act.length) add("error", h, "tab_header_ \u672A\u5305\u542B active_");
          if (!ina.length) add("error", h, "tab_header_ \u672A\u5305\u542B inactive_");
          if (act[0] && ina[0]) {
            const a = countCuts(act[0]), b = countCuts(ina[0]);
            if (a !== b) add("error", h, `active_ \u6709 ${a} \u4E2A cut_\uFF0Cinactive_ \u6709 ${b} \u4E2A\uFF0C\u6570\u91CF\u5BF9\u4E0D\u4E0A`);
            if (!a) add("error", act[0], "active_ \u91CC\u6CA1\u6709 cut_");
            if (ct) {
              const panels = named(ct, "panel_").length;
              if (panels === 1 && a > 1) add("warn", ct, `TAB \u6309\u94AE ${a} \u4E2A\uFF0C\u8FD9\u4E2A\u753B\u677F\u53EA\u653E\u4E86\u5F53\u524D TAB \u7684 1 \u4E2A panel_\uFF08\u5176\u4ED6 TAB \u5728\u522B\u7684\u753B\u677F\u91CC\uFF09`);
              else if (panels !== a) add("error", ct, `TAB \u6309\u94AE ${a} \u4E2A\uFF0Cpanel_ ${panels} \u4E2A\uFF0C\u6570\u91CF\u5BF9\u4E0D\u4E0A`);
            }
            const preview = visibleKids(h).find((c) => c.name === "\u539F\u7A3F\u9884\u89C8");
            const folded = h.clipsContent && act[0].x + act[0].width <= 0;
            if (folded && preview && ina[0].x + ina[0].width <= 0) checkClipped(preview, "\u539F\u7A3F\u9884\u89C8");
            else if (folded && ina[0].x === 0) checkClipped(ina[0], "\u672A\u9009\u4E2D\u72B6\u6001 inactive_ ");
            else checkClipped(act[0], "\u9009\u4E2D\u72B6\u6001 active_ ");
          }
        }
      }
      function checkClipped(n, what) {
        const b = absBox(n);
        for (let p = n.parent; p; p = p.parent) {
          if (p.clipsContent && !contains(absBox(p), b, 1)) {
            add("warn", p, `\u5F00\u7740\u300C\u88C1\u526A\u5185\u5BB9\u300D\uFF0C${what}\u6709\u4E00\u90E8\u5206\u770B\u4E0D\u89C1\uFF0C\u5EFA\u8BAE\u5173\u6389\u5C55\u5F00`);
            return;
          }
          if (p === root) return;
        }
      }
      function checkSlider(ls) {
        const sc = named(ls, "scroller_");
        if (!sc.length) {
          add("error", ls, "LongSlider_ \u4E0B\u6CA1\u6709 scroller_");
          return;
        }
        for (const s of sc) {
          const kids = visibleKids(s);
          const contents = kids.filter((k) => {
            const p = parseName(k.name);
            return p && p.prefix === "content_";
          });
          if (contents.length !== 1) add("error", s, `scroller_ \u4E0B\u5FC5\u987B\u6709\u4E14\u4EC5\u6709\u4E00\u4E2A content_\uFF08\u73B0\u5728 ${contents.length} \u4E2A\uFF09`);
          kids.forEach((k) => {
            const p = parseName(k.name);
            if (p && p.prefix !== "content_") add("error", k, `scroller_ \u4E0B\u4E0D\u80FD\u653E ${CANON[p.prefix]}\uFF0C\u53EA\u80FD\u653E content_`);
          });
        }
      }
      walk(root, { parentPrefix: "base_" });
      if (stats.named && !namedLayers(root).some((n) => isBgName(n.name))) add("warn", root, "\u6CA1\u6709\u80CC\u666F\u5207\u56FE cut_bg");
      const auto = [root].concat(namedLayers(root)).filter((n) => isAutoLayout(n) && n.type === "FRAME" && /^(base_|tab_|tab_content_|panel_)/i.test(n.name) && !/^tab_header_/i.test(n.name));
      if (auto.length) add("warn", auto[0], `${auto.map((n) => n.name).slice(0, 3).join("\u3001")} \u8FD8\u662F\u81EA\u52A8\u5E03\u5C40\uFF0C\u53EF\u7528\u300C\u8F6C\u753B\u677F\u300D\u8F6C\u6210\u666E\u901A\u753B\u677F`);
      if (stats.named === 0) add("warn", root, "base_ \u4E0B\u6CA1\u6709\u4EFB\u4F55\u7EA6\u5B9A\u547D\u540D\u7684\u56FE\u5C42\uFF0C\u5DE5\u5177\u4F1A\u5168\u90E8\u5FFD\u7565");
      for (const [k, list] of panelNames) if (list.length > 1) list.forEach((n) => add("error", n, `panel_ \u81EA\u5B9A\u4E49\u540D\u79F0\u300C${k}\u300D\u91CD\u590D`));
      for (const [k, list] of names) {
        if (list.length > 1 && !k.startsWith("panel_")) list.forEach((n) => add("error", n, `\u540D\u79F0\u91CD\u590D\uFF08\u5171 ${list.length} \u4E2A\uFF09\uFF0C\u56E2\u961F\u8981\u6C42\u4E0D\u80FD\u91CD\u590D`));
      }
      if (tabCount > 1) add("error", root, `base_ \u91CC\u6709 ${tabCount} \u4E2A tab_\uFF0C\u56E2\u961F\u8981\u6C42\u4E0D\u80FD\u53CC tab`);
      const hidden = hiddenLayers(root);
      hidden.own.slice(0, 50).forEach((n) => add("error", n, "\u9690\u85CF\u56FE\u5C42\uFF0C\u56E2\u961F\u8981\u6C42\u4E0D\u80FD\u6709\u9690\u85CF\uFF08\u53EF\u52FE\u9009\u300C\u5220\u9664\u9690\u85CF\u56FE\u5C42\u300D\u540E\u91CD\u65B0\u5E94\u7528\uFF0C\u6216\u624B\u52A8\u5220\u9664\uFF09"));
      if (hidden.own.length > 50) add("error", root, `\u8FD8\u6709 ${hidden.own.length - 50} \u4E2A\u9690\u85CF\u56FE\u5C42\u672A\u5217\u51FA`);
      if (hidden.inInstance.length) add("warn", root, `\u7EC4\u4EF6\u5B9E\u4F8B\u5185\u90E8\u6709 ${hidden.inInstance.length} \u4E2A\u9690\u85CF\u56FE\u5C42\uFF0C\u9700\u5728\u4E3B\u7EC4\u4EF6\u91CC\u5220\u9664\u6216\u5206\u79BB\u5B9E\u4F8B`);
      const rootO = origin(root);
      let W = 0, H = 0;
      const measure = (n) => {
        if (!hasKids(n)) return;
        for (const c of n.children) {
          if (!c.visible) continue;
          if (parseName(c.name) && "width" in c) {
            const b = absBox(c);
            W = Math.max(W, b.x - rootO.x + b.w);
            H = Math.max(H, b.y - rootO.y + b.h);
          }
          if (c.type !== "INSTANCE") measure(c);
        }
      };
      measure(root);
      const order = { error: 0, warn: 1, info: 2 };
      issues.sort((a, b) => order[a.level] - order[b.level]);
      return {
        issues,
        errors: issues.filter((i) => i.level === "error").length,
        warns: issues.filter((i) => i.level === "warn").length,
        size: { w: Math.round(W), h: Math.round(H) },
        named: stats.named,
        hidden: hidden.own.length,
        tabs: tabCount
      };
    }
    async function removeHidden(root, keepIds) {
      const { own } = hiddenLayers(root, new Set(keepIds || []));
      own.forEach((n) => n.remove());
      return own.length;
    }
    return { buildPlan, applyPlan, shareTabs, applyBatch, flatten, validate, removeHidden, parseName, sanitize, makeName, CANON };
  })();
  if (typeof figma !== "undefined" && figma.ui && typeof __html__ !== "undefined") {
    let topOf2 = function(n) {
      while (n.parent && n.parent.type !== "PAGE" && n.parent.type !== "SECTION") n = n.parent;
      return n;
    }, isBoard2 = function(n) {
      const p = Core.parseName(n.name);
      return n.type === "FRAME" && n.visible && (!p || p.prefix === "base_");
    }, currentRoots2 = function() {
      const sel = figma.currentPage.selection;
      if (sel.length === 1 && sel[0].type === "SECTION") {
        return { section: sel[0], roots: sel[0].children.filter(isBoard2) };
      }
      const roots = [];
      for (const n of sel) {
        if (n.type === "SECTION") {
          n.children.filter(isBoard2).forEach((c) => roots.includes(c) || roots.push(c));
          continue;
        }
        const t = topOf2(n);
        if (t.type !== "SECTION" && !roots.includes(t)) roots.push(t);
      }
      return { section: null, roots: roots.length > 1 ? roots.filter(isBoard2) : roots };
    };
    topOf = topOf2, isBoard = isBoard2, currentRoots = currentRoots2;
    figma.showUI(__html__, { width: 380, height: 640, themeColors: true });
    const post2 = (msg) => figma.ui.postMessage(msg);
    async function currentRoot() {
      const { roots } = currentRoots2();
      return roots.length === 1 ? roots[0] : null;
    }
    async function sendSelection() {
      const sel = figma.currentPage.selection;
      const { section, roots } = currentRoots2();
      const root = roots.length === 1 ? roots[0] : null;
      post2({
        type: "selection",
        count: sel.length,
        root: root ? { id: root.id, name: root.name, type: root.type, w: Math.round(root.width), h: Math.round(root.height) } : null,
        batch: roots.length > 1 ? { name: section ? section.name : "", count: roots.length, ids: roots.map((r) => r.id) } : null
      });
    }
    figma.on("selectionchange", () => {
      sendSelection();
    });
    figma.ui.onmessage = async (msg) => {
      if (handleAccountMessage(msg)) return;
      try {
        if (msg.type === "ready") return sendSelection();
        if (msg.type === "analyze") {
          const { roots } = currentRoots2();
          if (roots.length > 1) {
            const plans = [];
            for (const r of roots) plans.push(await Core.buildPlan(r, msg.options));
            Core.shareTabs(plans);
            plans.forEach((p) => {
              if (p.tab && p.tab.unshared) p.warnings.push(p.tab.unshared);
            });
            return post2({ type: "batch", plans });
          }
          const root = roots[0];
          if (!root) return post2({ type: "error", message: "\u8BF7\u5148\u9009\u4E2D\u4E00\u4E2A\u9875\u9762\u6A21\u5757\uFF08\u753B\u677F Frame\uFF09\uFF0C\u6216\u9009\u4E2D\u4E00\u4E2A\u5206\u533A\u6279\u91CF\u5904\u7406\u3002" });
          const plan = await Core.buildPlan(root, msg.options);
          return post2({ type: "plan", plan });
        }
        if (msg.type === "apply") {
          const plan = msg.plan;
          const root = await figma.getNodeByIdAsync(plan.rootId);
          if (!root) return post2({ type: "error", message: "\u627E\u4E0D\u5230\u539F\u6765\u7684\u753B\u677F\uFF0C\u8BF7\u91CD\u65B0\u751F\u6210\u9884\u89C8\u3002" });
          let removed = 0;
          if (msg.options && msg.options.removeHidden) removed = await Core.removeHidden(root, plan.tab && !plan.tab.skip && plan.tab.panelIds);
          const log = await Core.applyPlan(plan);
          const report = await Core.validate(root, msg.options);
          figma.currentPage.selection = [root];
          return post2({ type: "applied", log, removed, report });
        }
        if (msg.type === "applyBatch") {
          const { results, merged } = await Core.applyBatch(msg.plans, msg.options);
          return post2({ type: "batchApplied", results, merged });
        }
        if (msg.type === "flatten") {
          const { roots } = currentRoots2();
          if (!roots.length) return post2({ type: "error", message: "\u8BF7\u5148\u9009\u4E2D\u4E00\u4E2A\u753B\u677F\uFF0C\u6216\u9009\u4E2D\u4E00\u4E2A\u5206\u533A\u6279\u91CF\u8F6C\u6362\u3002" });
          const res = { frames: 0, instances: 0, boards: roots.length };
          for (const r of roots) {
            const x = Core.flatten(r);
            res.frames += x.frames;
            res.instances += x.instances;
          }
          return post2(Object.assign({ type: "flattened" }, res));
        }
        if (msg.type === "validate") {
          const { roots } = currentRoots2();
          if (roots.length > 1) {
            const results = [];
            for (const r of roots) results.push({ name: r.name, report: await Core.validate(r, msg.options) });
            return post2({ type: "batchReport", results });
          }
          const root = roots[0];
          if (!root) return post2({ type: "error", message: "\u8BF7\u5148\u9009\u4E2D base_ \u753B\u677F\u3002" });
          const report = await Core.validate(root, msg.options);
          return post2({ type: "report", report, rootName: root.name });
        }
        if (msg.type === "focus") {
          const n = await figma.getNodeByIdAsync(msg.id);
          if (n && n.type !== "PAGE" && n.type !== "DOCUMENT") {
            figma.currentPage.selection = [n];
            figma.viewport.scrollAndZoomIntoView([n]);
          }
          return;
        }
        if (msg.type === "resize") {
          figma.ui.resize(380, Math.max(420, Math.min(900, msg.height)));
        }
      } catch (e) {
        post2({ type: "error", message: e && e.message || String(e) });
      }
    };
  }
  var topOf;
  var isBoard;
  var currentRoots;
})();

}
"use strict";
(() => {
  // src/update/protocol.ts
  var LOADER_VERSION = 1;
  function compareVersions(a, b) {
    const pa = a.replace(/^v/, "").split(".").map((n) => parseInt(n, 10) || 0);
    const pb = b.replace(/^v/, "").split(".").map((n) => parseInt(n, 10) || 0);
    for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
      const d = (pa[i] || 0) - (pb[i] || 0);
      if (d) return d;
    }
    return 0;
  }

  // src/loader.ts
  var PKG_KEY = "rako-update";
  var BOOT_KEY = "rako-update-boot";
  var MAX_SIZE = 8 * 1024 * 1024;
  var VERSION_RE = /^\d+\.\d+\.\d+$/;
  function isPackage(v) {
    const p = v;
    return !!p && typeof p.version === "string" && VERSION_RE.test(p.version) && typeof p.app === "string" && typeof p.ui === "string" && p.app.length > 0 && p.ui.length > 0 && p.app.length <= MAX_SIZE && p.ui.length <= MAX_SIZE;
  }
  var storage = figma.clientStorage;
  var launched = false;
  var safe = (p, fallback) => p.catch(() => fallback);
  async function boot() {
    const [stored, bootRec] = await Promise.all([
      safe(storage.getAsync(PKG_KEY), void 0),
      safe(storage.getAsync(BOOT_KEY), void 0)
    ]);
    let pkg = isPackage(stored) && compareVersions(stored.version, "1.5.0") > 0 ? stored : null;
    let fallback;
    if (pkg && bootRec && bootRec.version === pkg.version && bootRec.ok === false) {
      fallback = pkg.version;
      pkg = null;
    }
    if (!pkg && stored !== void 0) {
      await safe(storage.deleteAsync(PKG_KEY), void 0);
      await safe(storage.deleteAsync(BOOT_KEY), void 0);
    }
    const env = {
      loader: LOADER_VERSION,
      builtin: "1.5.0",
      running: "1.5.0",
      source: "builtin",
      cached: pkg ? pkg.version : null,
      manifest: "120856c9df0896abeba6ff105b96e2d7eff978848ce03c3a700272e93558e3e6",
      fallback
    };
    let started = false;
    if (pkg) {
      await safe(storage.setAsync(BOOT_KEY, { version: pkg.version, ok: false }), void 0);
      try {
        const run = new Function("__html__", pkg.app);
        launched = true;
        run(pkg.ui);
        started = true;
        env.running = pkg.version;
        env.source = "update";
      } catch (err) {
        console.error("[\u70ED\u66F4\u65B0] \u65B0\u7248\u672C\u542F\u52A8\u5931\u8D25\uFF0C\u6539\u7528\u5185\u7F6E\u7248\u672C", err);
        env.fallback = pkg.version;
        env.cached = null;
        await safe(storage.deleteAsync(PKG_KEY), void 0);
        await safe(storage.deleteAsync(BOOT_KEY), void 0);
      }
    }
    if (!started) {
      launched = true;
      __rakoBuiltinApp(__html__);
    }
    listen(env);
  }
  function listen(env) {
    const post = (msg) => figma.ui.postMessage(msg);
    figma.ui.on("message", (msg) => {
      if (!msg || typeof msg.type !== "string" || !msg.type.startsWith("upd:")) return;
      if (msg.type === "upd:hello") {
        if (env.source === "update") storage.setAsync(BOOT_KEY, { version: env.running, ok: true }).catch(() => {
        });
        post({ type: "upd:env", env });
      } else if (msg.type === "upd:store") {
        const pkg = msg.pkg;
        if (!isPackage(pkg)) {
          post({ type: "upd:store-failed", message: "\u65B0\u7248\u672C\u6587\u4EF6\u4E0D\u5B8C\u6574" });
          return;
        }
        storage.setAsync(PKG_KEY, { version: pkg.version, app: pkg.app, ui: pkg.ui }).then(() => storage.deleteAsync(BOOT_KEY)).then(() => {
          env.cached = pkg.version;
          post({ type: "upd:stored", version: pkg.version });
        }).catch((err) => post({ type: "upd:store-failed", message: "\u4FDD\u5B58\u65B0\u7248\u672C\u5931\u8D25\uFF1A" + (err?.message || err) }));
      } else if (msg.type === "upd:restart") {
        figma.closePlugin(env.cached ? `\u5DF2\u66F4\u65B0\u5230 v${env.cached}\uFF0C\u8BF7\u91CD\u65B0\u6253\u5F00\u63D2\u4EF6\uFF08\u2325\u2318P / Ctrl+Alt+P \u53EF\u5FEB\u901F\u91CD\u65B0\u8FD0\u884C\uFF09` : void 0);
      } else if (msg.type === "upd:reset") {
        Promise.all([storage.deleteAsync(PKG_KEY), storage.deleteAsync(BOOT_KEY)]).catch(() => {
        }).then(() => {
          env.cached = null;
          post({ type: "upd:env", env });
        });
      }
    });
  }
  boot().catch((err) => {
    console.error("[\u70ED\u66F4\u65B0] \u542F\u52A8\u5668\u51FA\u9519", err);
    if (launched) return;
    launched = true;
    try {
      __rakoBuiltinApp(__html__);
    } catch (e) {
      figma.closePlugin("\u63D2\u4EF6\u542F\u52A8\u5931\u8D25\uFF1A" + (e?.message || e));
    }
  });
})();

})();
