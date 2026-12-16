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
  function _typeof(o) {
    "@babel/helpers - typeof";
    return _typeof = "function" == typeof Symbol && "symbol" == typeof Symbol.iterator ? function(o2) {
      return typeof o2;
    } : function(o2) {
      return o2 && "function" == typeof Symbol && o2.constructor === Symbol && o2 !== Symbol.prototype ? "symbol" : typeof o2;
    }, _typeof(o);
  }
  function _regenerator() {
    var e, t, r = "function" == typeof Symbol ? Symbol : {}, n = r.iterator || "@@iterator", o = r.toStringTag || "@@toStringTag";
    function i(r2, n2, o2, i2) {
      var c2 = n2 && n2.prototype instanceof Generator ? n2 : Generator, u2 = Object.create(c2.prototype);
      return _regeneratorDefine2(u2, "_invoke", (function(r3, n3, o3) {
        var i3, c3, u3, f2 = 0, p = o3 || [], y = false, G = { p: 0, n: 0, v: e, a: d, f: d.bind(e, 4), d: function d2(t2, r4) {
          return i3 = t2, c3 = 0, u3 = e, G.n = r4, a;
        } };
        function d(r4, n4) {
          for (c3 = r4, u3 = n4, t = 0; !y && f2 && !o4 && t < p.length; t++) {
            var o4, i4 = p[t], d2 = G.p, l = i4[2];
            r4 > 3 ? (o4 = l === n4) && (u3 = i4[(c3 = i4[4]) ? 5 : (c3 = 3, 3)], i4[4] = i4[5] = e) : i4[0] <= d2 && ((o4 = r4 < 2 && d2 < i4[1]) ? (c3 = 0, G.v = n4, G.n = i4[1]) : d2 < l && (o4 = r4 < 3 || i4[0] > n4 || n4 > l) && (i4[4] = r4, i4[5] = n4, G.n = l, c3 = 0));
          }
          if (o4 || r4 > 1) return a;
          throw y = true, n4;
        }
        return function(o4, p2, l) {
          if (f2 > 1) throw TypeError("Generator is already running");
          for (y && 1 === p2 && d(p2, l), c3 = p2, u3 = l; (t = c3 < 2 ? e : u3) || !y; ) {
            i3 || (c3 ? c3 < 3 ? (c3 > 1 && (G.n = -1), d(c3, u3)) : G.n = u3 : G.v = u3);
            try {
              if (f2 = 2, i3) {
                if (c3 || (o4 = "next"), t = i3[o4]) {
                  if (!(t = t.call(i3, u3))) throw TypeError("iterator result is not an object");
                  if (!t.done) return t;
                  u3 = t.value, c3 < 2 && (c3 = 0);
                } else 1 === c3 && (t = i3["return"]) && t.call(i3), c3 < 2 && (u3 = TypeError("The iterator does not provide a '" + o4 + "' method"), c3 = 1);
                i3 = e;
              } else if ((t = (y = G.n < 0) ? u3 : r3.call(n3, G)) !== a) break;
            } catch (t2) {
              i3 = e, c3 = 1, u3 = t2;
            } finally {
              f2 = 1;
            }
          }
          return { value: t, done: y };
        };
      })(r2, o2, i2), true), u2;
    }
    var a = {};
    function Generator() {
    }
    function GeneratorFunction() {
    }
    function GeneratorFunctionPrototype() {
    }
    t = Object.getPrototypeOf;
    var c = [][n] ? t(t([][n]())) : (_regeneratorDefine2(t = {}, n, function() {
      return this;
    }), t), u = GeneratorFunctionPrototype.prototype = Generator.prototype = Object.create(c);
    function f(e2) {
      return Object.setPrototypeOf ? Object.setPrototypeOf(e2, GeneratorFunctionPrototype) : (e2.__proto__ = GeneratorFunctionPrototype, _regeneratorDefine2(e2, o, "GeneratorFunction")), e2.prototype = Object.create(u), e2;
    }
    return GeneratorFunction.prototype = GeneratorFunctionPrototype, _regeneratorDefine2(u, "constructor", GeneratorFunctionPrototype), _regeneratorDefine2(GeneratorFunctionPrototype, "constructor", GeneratorFunction), GeneratorFunction.displayName = "GeneratorFunction", _regeneratorDefine2(GeneratorFunctionPrototype, o, "GeneratorFunction"), _regeneratorDefine2(u), _regeneratorDefine2(u, o, "Generator"), _regeneratorDefine2(u, n, function() {
      return this;
    }), _regeneratorDefine2(u, "toString", function() {
      return "[object Generator]";
    }), (_regenerator = function _regenerator2() {
      return { w: i, m: f };
    })();
  }
  function _regeneratorDefine2(e, r, n, t) {
    var i = Object.defineProperty;
    try {
      i({}, "", {});
    } catch (e2) {
      i = 0;
    }
    _regeneratorDefine2 = function _regeneratorDefine(e2, r2, n2, t2) {
      function o(r3, n3) {
        _regeneratorDefine2(e2, r3, function(e3) {
          return this._invoke(r3, n3, e3);
        });
      }
      r2 ? i ? i(e2, r2, { value: n2, enumerable: !t2, configurable: !t2, writable: !t2 }) : e2[r2] = n2 : (o("next", 0), o("throw", 1), o("return", 2));
    }, _regeneratorDefine2(e, r, n, t);
  }
  function _toConsumableArray(r) {
    return _arrayWithoutHoles(r) || _iterableToArray(r) || _unsupportedIterableToArray(r) || _nonIterableSpread();
  }
  function _nonIterableSpread() {
    throw new TypeError("Invalid attempt to spread non-iterable instance.\nIn order to be iterable, non-array objects must have a [Symbol.iterator]() method.");
  }
  function _iterableToArray(r) {
    if ("undefined" != typeof Symbol && null != r[Symbol.iterator] || null != r["@@iterator"]) return Array.from(r);
  }
  function _arrayWithoutHoles(r) {
    if (Array.isArray(r)) return _arrayLikeToArray(r);
  }
  function _createForOfIteratorHelper(r, e) {
    var t = "undefined" != typeof Symbol && r[Symbol.iterator] || r["@@iterator"];
    if (!t) {
      if (Array.isArray(r) || (t = _unsupportedIterableToArray(r)) || e && r && "number" == typeof r.length) {
        t && (r = t);
        var _n = 0, F = function F2() {
        };
        return { s: F, n: function n() {
          return _n >= r.length ? { done: true } : { done: false, value: r[_n++] };
        }, e: function e2(r2) {
          throw r2;
        }, f: F };
      }
      throw new TypeError("Invalid attempt to iterate non-iterable instance.\nIn order to be iterable, non-array objects must have a [Symbol.iterator]() method.");
    }
    var o, a = true, u = false;
    return { s: function s() {
      t = t.call(r);
    }, n: function n() {
      var r2 = t.next();
      return a = r2.done, r2;
    }, e: function e2(r2) {
      u = true, o = r2;
    }, f: function f() {
      try {
        a || null == t["return"] || t["return"]();
      } finally {
        if (u) throw o;
      }
    } };
  }
  function _unsupportedIterableToArray(r, a) {
    if (r) {
      if ("string" == typeof r) return _arrayLikeToArray(r, a);
      var t = {}.toString.call(r).slice(8, -1);
      return "Object" === t && r.constructor && (t = r.constructor.name), "Map" === t || "Set" === t ? Array.from(r) : "Arguments" === t || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(t) ? _arrayLikeToArray(r, a) : void 0;
    }
  }
  function _arrayLikeToArray(r, a) {
    (null == a || a > r.length) && (a = r.length);
    for (var e = 0, n = Array(a); e < a; e++) n[e] = r[e];
    return n;
  }
  function asyncGeneratorStep(n, t, e, r, o, a, c) {
    try {
      var i = n[a](c), u = i.value;
    } catch (n2) {
      return void e(n2);
    }
    i.done ? t(u) : Promise.resolve(u).then(r, o);
  }
  function _asyncToGenerator(n) {
    return function() {
      var t = this, e = arguments;
      return new Promise(function(r, o) {
        var a = n.apply(t, e);
        function _next(n2) {
          asyncGeneratorStep(a, r, o, _next, _throw, "next", n2);
        }
        function _throw(n2) {
          asyncGeneratorStep(a, r, o, _next, _throw, "throw", n2);
        }
        _next(void 0);
      });
    };
  }
  function _defineProperties(e, r) {
    for (var t = 0; t < r.length; t++) {
      var o = r[t];
      o.enumerable = o.enumerable || false, o.configurable = true, "value" in o && (o.writable = true), Object.defineProperty(e, _toPropertyKey(o.key), o);
    }
  }
  function _createClass(e, r, t) {
    return r && _defineProperties(e.prototype, r), t && _defineProperties(e, t), Object.defineProperty(e, "prototype", { writable: false }), e;
  }
  function _toPropertyKey(t) {
    var i = _toPrimitive(t, "string");
    return "symbol" == _typeof(i) ? i : i + "";
  }
  function _toPrimitive(t, r) {
    if ("object" != _typeof(t) || !t) return t;
    var e = t[Symbol.toPrimitive];
    if (void 0 !== e) {
      var i = e.call(t, r || "default");
      if ("object" != _typeof(i)) return i;
      throw new TypeError("@@toPrimitive must return a primitive value.");
    }
    return ("string" === r ? String : Number)(t);
  }
  function _classCallCheck(a, n) {
    if (!(a instanceof n)) throw new TypeError("Cannot call a class as a function");
  }
  var PLUGIN_VERSION = "v1.4.2";
  figma.showUI(__html__, {
    width: 420,
    height: 680,
    // 让界面跟随 Figma 浅色/深色主题（注入 --figma-color-* 变量）
    themeColors: true
  });
  var GOOGLE_SHEETS_API_KEY = "";
  var SPREADSHEET_ID = "";
  var ProductData = /* @__PURE__ */ _createClass(function ProductData2(data) {
    _classCallCheck(this, ProductData2);
    this.id = data.id || "";
    this.name = data.name || "";
    this.fullName = data.fullName || "";
    this.variant = data.variant || "";
    this.componentInstance = data.componentInstance || "";
    this.price = data.price || "";
    this.originalPrice = data.originalPrice || "";
    this.imageUrl = data.imageUrl || "";
    this.sellingPoint = data.sellingPoint || "";
    this.\u6587\u6848 = data.\u6587\u6848 || "";
    this.cardType = data.cardType || "";
    this.fields = data.fields || {};
    this.imageSource = data.imageSource || "";
    if (data.imageBytes) this.imageBytes = data.imageBytes;
  });
  function fetchWithTimeout(url) {
    var timeoutMs = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : 15e3;
    var timeoutPromise = new Promise(function(_, reject) {
      setTimeout(function() {
        return reject(new Error("\u8BF7\u6C42\u8D85\u65F6"));
      }, timeoutMs);
    });
    return Promise.race([fetch(url), timeoutPromise]);
  }
  function fetchJson(url) {
    return fetchWithTimeout(url).then(function(res) {
      return res.json().catch(function() {
        return null;
      }).then(function(body) {
        return { ok: res.ok, status: res.status, body };
      });
    });
  }
  function isRangeError(r) {
    var msg = r && r.body && r.body.error && r.body.error.message || "";
    return r.status === 400 && /Unable to parse range/i.test(msg);
  }
  function sheetsError(r) {
    var err = r.body && r.body.error || {};
    var reasons = (err.details || []).map(function(d) {
      return d && d.reason;
    }).filter(Boolean).join(" ");
    var all = [err.message || "", reasons, err.status || ""].join(" ");
    var code = "other";
    var text;
    if (/API_KEY_INVALID|API key not valid/i.test(all)) {
      code = "key-invalid";
      text = "API Key \u65E0\u6548\uFF1A\u8BF7\u68C0\u67E5\u662F\u5426\u5B8C\u6574\u590D\u5236\uFF08\u4EE5 AIza \u5F00\u5934\uFF0C\u5171 39 \u4F4D\uFF09\uFF0C\u6216\u6309\u300C\u8868\u683C\u8BBE\u7F6E \u203A \u9AD8\u7EA7\u8BBE\u7F6E\u300D\u91CC\u7684\u300C\u514D\u8D39\u83B7\u53D6\u300D\u5F15\u5BFC\u91CD\u65B0\u521B\u5EFA\u4E00\u4E2A\uFF0C\u6216\u8005\u6E05\u7A7A API Key \u6539\u7528\u516C\u5F00\u94FE\u63A5\u8BFB\u53D6";
    } else if (/SERVICE_DISABLED|has not been used|is disabled|accessNotConfigured/i.test(all)) {
      code = "key-api-disabled";
      text = "\u8FD9\u4E2A API Key \u6240\u5728\u7684\u9879\u76EE\u8FD8\u6CA1\u542F\u7528 Google Sheets API\uFF1A\u6309\u300C\u8868\u683C\u8BBE\u7F6E \u203A \u9AD8\u7EA7\u8BBE\u7F6E\u300D\u91CC\u300C\u514D\u8D39\u83B7\u53D6\u300D\u7684\u7B2C 1 \u6B65\u70B9\u300C\u542F\u7528\u300D\uFF0C\u7B49 1\uFF5E2 \u5206\u949F\u518D\u83B7\u53D6\u6570\u636E";
    } else if (/API_KEY_\w*BLOCKED|are blocked/i.test(all)) {
      code = "key-restricted";
      text = "API Key \u8BBE\u7F6E\u4E86\u4F7F\u7528\u9650\u5236\uFF0C\u8BFB\u4E0D\u4E86\u8868\u683C\uFF1A\u5230 Google Cloud\u300C\u51ED\u636E\u300D\u91CC\u6253\u5F00\u8FD9\u4E2A\u5BC6\u94A5\uFF0C\u300C\u5E94\u7528\u9650\u5236\u300D\u9009\u300C\u65E0\u300D\uFF0C\u300CAPI \u9650\u5236\u300D\u91CC\u8981\u5305\u542B Google Sheets API";
    } else if (r.status === 403) {
      code = "sheet-private";
      text = "\u6CA1\u6709\u6743\u9650\u8BFB\u53D6\u8FD9\u4E2A\u8868\u683C\uFF1A\u5728\u8868\u683C\u53F3\u4E0A\u89D2\u70B9\u300C\u5171\u4EAB\u300D\uFF0C\u300C\u4E00\u822C\u8BBF\u95EE\u6743\u9650\u300D\u6539\u6210\u300C\u77E5\u9053\u94FE\u63A5\u7684\u4EFB\u4F55\u4EBA\u300D\uFF08\u67E5\u770B\u8005\uFF09";
    } else if (r.status === 404) {
      code = "sheet-not-found";
      text = "\u627E\u4E0D\u5230\u8FD9\u4E2A\u8868\u683C\uFF1A\u8BF7\u68C0\u67E5\u7C98\u8D34\u7684\u8868\u683C\u94FE\u63A5\u662F\u5426\u5B8C\u6574";
    } else if (r.status === 429) {
      text = "\u8BF7\u6C42\u592A\u9891\u7E41\uFF0C\u88AB Google \u6682\u65F6\u9650\u6D41\u4E86\uFF1A\u8BF7\u7A0D\u7B49\u4E00\u5206\u949F\u518D\u8BD5";
    } else {
      text = "\u8BFB\u53D6 Google \u8868\u683C\u5931\u8D25\uFF08HTTP " + r.status + (err.message ? "\uFF1A" + err.message : "") + "\uFF09";
    }
    var e = new Error(text);
    e.code = code;
    return e;
  }
  function sheetTitleFromMeta(spreadsheetId, apiKey, gid) {
    var url = "https://sheets.googleapis.com/v4/spreadsheets/" + encodeURIComponent(spreadsheetId) + "?fields=sheets.properties(sheetId,title)&key=" + encodeURIComponent(apiKey);
    return fetchJson(url).then(function(r) {
      var sheets = r.ok && r.body && r.body.sheets || [];
      var hit = null;
      if (gid !== void 0 && gid !== null && gid !== "") {
        hit = sheets.find(function(s) {
          return s.properties && String(s.properties.sheetId) === String(gid);
        });
      }
      if (!hit) hit = sheets[0];
      return hit && hit.properties ? hit.properties.title : null;
    }).catch(function() {
      return null;
    });
  }
  function fetchSheetValues(spreadsheetId, apiKey, sheet) {
    var range = "'" + String(sheet).replace(/'/g, "''") + "'!A:M";
    var url = "https://sheets.googleapis.com/v4/spreadsheets/" + encodeURIComponent(spreadsheetId) + "/values/" + encodeURIComponent(range) + "?key=" + encodeURIComponent(apiKey);
    return fetchJson(url);
  }
  var gvizPending = {};
  var gvizSeq = 0;
  var gvizUseJsonp = false;
  function gvizViaUi(url) {
    return new Promise(function(resolve, reject) {
      var id = ++gvizSeq;
      var timer = setTimeout(function() {
        delete gvizPending[id];
        reject(new Error("\u8BF7\u6C42\u8D85\u65F6"));
      }, 2e4);
      gvizPending[id] = function(msg) {
        clearTimeout(timer);
        delete gvizPending[id];
        if (msg.error) reject(new Error(msg.error));
        else resolve(msg.data);
      };
      figma.ui.postMessage({ type: "gviz-jsonp", id, url });
    });
  }
  function handleGvizMessage(msg) {
    if (!msg || msg.type !== "gviz-jsonp-result") return false;
    var fn = gvizPending[msg.id];
    if (fn) fn(msg);
    return true;
  }
  function parseGvizText(text) {
    var s = String(text || "");
    var a = s.indexOf("setResponse(");
    var b = s.lastIndexOf(")");
    if (a < 0 || b <= a) return null;
    try {
      return JSON.parse(s.slice(a + "setResponse(".length, b));
    } catch (e) {
      return null;
    }
  }
  async function gvizQuery(spreadsheetId, param) {
    var url = "https://docs.google.com/spreadsheets/d/" + encodeURIComponent(spreadsheetId) + "/gviz/tq?headers=1" + (param ? "&" + param : "");
    var denied = { status: "error", errors: [{ reason: "access_denied" }] };
    if (!gvizUseJsonp) {
      try {
        var res = await fetchWithTimeout(url + "&tqx=out:json");
        var text = await res.text();
        var obj = parseGvizText(text);
        if (obj) return obj;
        if (res.status === 404) return { status: "error", errors: [{ reason: "not_found" }] };
        return denied;
      } catch (e) {
        if (e && e.message === "\u8BF7\u6C42\u8D85\u65F6") throw e;
        gvizUseJsonp = true;
      }
    }
    try {
      return await gvizViaUi(url);
    } catch (e) {
      if (e && e.message === "no-data") return denied;
      throw e;
    }
  }
  function gvizRows(obj) {
    var table = obj && obj.table || {};
    var cols = table.cols || [];
    var cell = function(c) {
      if (!c) return "";
      if (c.f !== void 0 && c.f !== null) return String(c.f);
      return c.v === void 0 || c.v === null ? "" : String(c.v);
    };
    var body = (table.rows || []).map(function(r) {
      return (r.c || []).map(cell);
    });
    var header = cols.map(function(c) {
      return String(c.label || "").trim();
    });
    if (header.every(function(h) {
      return !h;
    }) && body.length) header = body.shift();
    return [header].concat(body);
  }
  function looksLikeProductSheet(header) {
    return headerScore(header) >= 2;
  }
  function keylessError(code, text) {
    var e = new Error(text);
    e.code = code;
    return e;
  }
  async function fetchRowsKeyless(spreadsheetId, gid) {
    var candidates = ["sheet=Products"];
    if (gid) candidates.push("gid=" + encodeURIComponent(gid));
    candidates.push("sheet=Sheet1", "");
    for (var i = 0; i < candidates.length; i++) {
      var obj;
      try {
        obj = await gvizQuery(spreadsheetId, candidates[i]);
      } catch (e) {
        throw keylessError("keyless-failed", "\u8FDE\u4E0D\u4E0A Google \u8868\u683C\uFF08" + (e && e.message || e) + "\uFF09\uFF1A\u8BF7\u68C0\u67E5\u7F51\u7EDC\u540E\u91CD\u8BD5\uFF1B\u8FD8\u662F\u4E0D\u884C\u7684\u8BDD\uFF0C\u5728\u300C\u8868\u683C\u8BBE\u7F6E \u203A \u9AD8\u7EA7\u8BBE\u7F6E\u300D\u91CC\u586B API Key \u518D\u8BD5");
      }
      if (obj.status === "error") {
        var reasons = (obj.errors || []).map(function(x) {
          return x && x.reason;
        }).join(" ");
        if (/access_denied|user_not_authenticated/.test(reasons)) {
          throw keylessError("keyless-private", "\u8BFB\u4E0D\u5230\u8FD9\u4E2A\u8868\u683C\uFF1A\u8BF7\u5728\u8868\u683C\u53F3\u4E0A\u89D2\u70B9\u300C\u5171\u4EAB\u300D\uFF0C\u300C\u4E00\u822C\u8BBF\u95EE\u6743\u9650\u300D\u6539\u6210\u300C\u77E5\u9053\u94FE\u63A5\u7684\u4EFB\u4F55\u4EBA\u300D\uFF08\u67E5\u770B\u8005\uFF09\u3002\u5DF2\u7ECF\u5171\u4EAB\u4E86\u8FD8\u8BFB\u4E0D\u5230\uFF0C\u5C31\u5728\u300C\u8868\u683C\u8BBE\u7F6E \u203A \u9AD8\u7EA7\u8BBE\u7F6E\u300D\u91CC\u586B API Key \u518D\u8BD5");
        }
        if (/not_found/.test(reasons) && i === 0) {
          throw keylessError("sheet-not-found", "\u627E\u4E0D\u5230\u8FD9\u4E2A\u8868\u683C\uFF1A\u8BF7\u68C0\u67E5\u7C98\u8D34\u7684\u8868\u683C\u94FE\u63A5\u662F\u5426\u5B8C\u6574");
        }
        continue;
      }
      var rows = gvizRows(obj);
      if (looksLikeProductSheet(rows[0])) return rows;
    }
    throw keylessError("sheet-tab", "\u8BFB\u5230\u4E86\u8868\u683C\uFF0C\u4F46\u6CA1\u627E\u5230\u5546\u54C1\u6570\u636E\u6240\u5728\u7684\u5DE5\u4F5C\u8868\uFF08\u8868\u5934\u8981\u6709\u300C\u4E2D\u6587\u540D\u79F0\u300D\u300C\u5230\u624B\u4EF7\u300D\u7B49\u5217\uFF09\uFF1A\u8BF7\u628A\u90A3\u4E2A\u5DE5\u4F5C\u8868\u6539\u540D\u4E3A Products");
  }
  async function fetchRowsWithKey(spreadsheetId, apiKey, gid) {
    var tried = [];
    var data = null;
    var metaDone = false;
    var candidates = ["Products", "Sheet1", "sheet1"];
    for (var i = 0; i < candidates.length && !data; i++) {
      var sheet = candidates[i];
      if (tried.indexOf(sheet) >= 0) continue;
      tried.push(sheet);
      var r;
      try {
        r = await fetchSheetValues(spreadsheetId, apiKey, sheet);
      } catch (e) {
        throw new Error("\u8FDE\u4E0D\u4E0A Google \u8868\u683C\uFF08" + (e && e.message || e) + "\uFF09\uFF1A\u8BF7\u68C0\u67E5\u7F51\u7EDC\u540E\u91CD\u8BD5");
      }
      if (r.ok) {
        data = r.body;
        break;
      }
      if (!isRangeError(r)) throw sheetsError(r);
      if (!metaDone) {
        metaDone = true;
        var title = await sheetTitleFromMeta(spreadsheetId, apiKey, gid);
        if (title && tried.indexOf(title) < 0) candidates.splice(i + 1, 0, title);
      }
    }
    if (!data) {
      var notFound = new Error("\u8868\u683C\u91CC\u627E\u4E0D\u5230\u5546\u54C1\u6570\u636E\u6240\u5728\u7684\u5DE5\u4F5C\u8868\uFF08\u8BD5\u8FC7\uFF1A" + tried.join("\u3001") + "\uFF09\uFF1A\u8BF7\u628A\u90A3\u4E2A\u5DE5\u4F5C\u8868\u6539\u540D\u4E3A Products");
      notFound.code = "sheet-tab";
      throw notFound;
    }
    return data.values || [];
  }
  async function fetchProductData(spreadsheetId, apiKey, gid) {
    GOOGLE_SHEETS_API_KEY = apiKey || "";
    SPREADSHEET_ID = spreadsheetId;
    var rows = apiKey ? await fetchRowsWithKey(spreadsheetId, apiKey, gid) : await fetchRowsKeyless(spreadsheetId, gid);
    return rowsToProducts(rows);
  }
  var HEADER_ALIASES = {
    style: ["style", "sku", "\u6B3E\u53F7", "\u8D27\u53F7", "\u5546\u54C1\u7F16\u7801"],
    name: ["\u4E2D\u6587\u540D\u79F0", "\u5546\u54C1\u540D\u79F0", "cn", "\u4E2D\u6587\u540D", "\u54C1\u540D"],
    fullName: ["\u540D\u79F0"],
    componentInstance: ["\u7EC4\u4EF6\u793A\u4F8B", "\u7EC4\u4EF6\u5B9E\u4F8B", "\u53D8\u4F53"],
    price: ["\u5230\u624B\u4EF7", "\u73B0\u4EF7", "\u552E\u4EF7"],
    originalPrice: ["\u539F\u4EF7", "\u540A\u724C\u4EF7", "\u5212\u7EBF\u4EF7"],
    imageUrl: ["\u5546\u54C1\u56FE", "\u4EA7\u54C1\u56FE", "\u4EA7\u54C1\u56FElink", "\u56FE\u7247", "\u4E3B\u56FE", "\u56FE\u7247\u94FE\u63A5", "\u5546\u54C1\u56FE\u7247"],
    sellingPoint: ["\u5356\u70B9", "\u79D1\u6280\u5356\u70B9", "\u79D1\u6280\u5356\u70B9\u6807\u7B7E"],
    cardType: ["\u5361\u7247", "\u5361\u7247\u7C7B\u578B", "\u5546\u54C1\u5361", "\u5361\u7247\u7EC4\u4EF6"]
    // 这一行要填进哪种商品卡（如 商品卡_服饰、商品卡_大）
  };
  function headerKey(h) {
    return String(h === void 0 || h === null ? "" : h).trim().replace(/^#+/, "").trim();
  }
  function headerNorm(h) {
    return normalize(headerKey(h));
  }
  function headerScore(row) {
    var n = 0;
    (row || []).forEach(function(h) {
      var k = headerNorm(h);
      if (!k) return;
      for (var f in HEADER_ALIASES) if (HEADER_ALIASES[f].indexOf(k) >= 0) {
        n++;
        break;
      }
    });
    return n;
  }
  function findHeaderRow(rows) {
    var best = -1, bestScore = 0;
    for (var i = 0; i < rows.length && i < 15; i++) {
      var sc = headerScore(rows[i]);
      if (sc > bestScore) {
        best = i;
        bestScore = sc;
      }
    }
    if (best >= 0) return best;
    for (var j = 0; j < rows.length; j++) {
      if ((rows[j] || []).some(function(c) {
        return String(c || "").trim() !== "";
      })) return j;
    }
    return 0;
  }
  function cellText(v) {
    if (v === void 0 || v === null) return "";
    var s = String(v).trim();
    if (/^-?\d+\.\d{6,}$/.test(s)) s = String(Math.round(Number(s) * 100) / 100);
    return s;
  }
  function rowsToProducts(rows, images) {
    if (!rows || rows.length === 0) return [];
    var hr = findHeaderRow(rows);
    var headers = (rows[hr] || []).map(function(h) {
      return headerKey(h);
    });
    var col = {};
    Object.keys(HEADER_ALIASES).forEach(function(f) {
      col[f] = -1;
      for (var a = 0; a < HEADER_ALIASES[f].length && col[f] < 0; a++) {
        col[f] = headers.findIndex(function(h) {
          return normalize(h) === HEADER_ALIASES[f][a];
        });
      }
    });
    var products = [];
    for (var j = hr + 1; j < rows.length; j++) {
      var row = rows[j] || [];
      var bytes = images && images[j];
      var empty = row.every(function(cell) {
        return cellText(cell) === "";
      });
      if (empty) continue;
      var get = function(idx) {
        return idx >= 0 ? cellText(row[idx]) : "";
      };
      var fields = {};
      headers.forEach(function(h, k) {
        if (h && fields[h] === void 0) fields[h] = cellText(row[k]);
      });
      var image = get(col.imageUrl);
      products.push(new ProductData({
        id: get(col.style),
        variant: get(col.style),
        name: get(col.name),
        fullName: get(col.fullName),
        componentInstance: get(col.componentInstance),
        price: get(col.price),
        originalPrice: get(col.originalPrice),
        imageUrl: /^https?:\/\//i.test(image) ? image : "",
        imageSource: image,
        // 表格里原样的产品图格子（不是网址时用于提示）
        sellingPoint: get(col.sellingPoint),
        cardType: get(col.cardType),
        \u6587\u6848: get(col.name),
        fields,
        imageBytes: bytes && bytes.length ? bytes : null
      }));
    }
    return products;
  }
  function localSheetsToProducts(sheets) {
    var list = (sheets || []).filter(function(sh) {
      return sh && sh.rows && sh.rows.length;
    });
    if (list.length === 0) throw new Error("\u8FD9\u4E2A\u6587\u4EF6\u91CC\u6CA1\u6709\u8BFB\u5230\u4EFB\u4F55\u6570\u636E");
    var best = list[0], bestScore = -1;
    list.forEach(function(sh) {
      var sc = headerScore(sh.rows[findHeaderRow(sh.rows)]);
      if (sc > bestScore) {
        best = sh;
        bestScore = sc;
      }
    });
    return { sheet: best.name || "", products: rowsToProducts(best.rows, best.images) };
  }
  function getField(product, key) {
    var f = product && product.fields;
    if (!f || !key) return void 0;
    if (Object.prototype.hasOwnProperty.call(f, key)) return f[key];
    var nk = normalize(key);
    for (var h in f) if (normalize(h) === nk) return f[h];
    return void 0;
  }
  var SHEET_SETTINGS_KEY = "sheet-settings";
  var UI_PREFS_KEY = "ui-prefs";
  function handlePrefMessage(msg) {
    if (!msg || msg.type !== "pref:get" && msg.type !== "pref:set") return false;
    var key = String(msg.key || "");
    figma.clientStorage.getAsync(UI_PREFS_KEY).then(function(v) {
      var prefs = v && typeof v === "object" ? v : {};
      if (msg.type === "pref:set") {
        prefs[key] = msg.value;
        return figma.clientStorage.setAsync(UI_PREFS_KEY, prefs);
      }
      figma.ui.postMessage({ type: "pref:state", key, value: prefs[key] });
    }).catch(function() {
      if (msg.type === "pref:get") figma.ui.postMessage({ type: "pref:state", key, value: false });
    });
    return true;
  }
  function handleSheetSettingsMessage(msg) {
    if (!msg || typeof msg.type !== "string" || msg.type.indexOf("sheet:") !== 0) return false;
    if (msg.type === "sheet:load") {
      figma.clientStorage.getAsync(SHEET_SETTINGS_KEY).then(function(v) {
        figma.ui.postMessage({ type: "sheet:state", settings: v && typeof v === "object" ? v : null });
      }).catch(function() {
        figma.ui.postMessage({ type: "sheet:state", settings: null });
      });
    } else if (msg.type === "sheet:save" && msg.settings && typeof msg.settings === "object") {
      figma.clientStorage.setAsync(SHEET_SETTINGS_KEY, {
        sheet: String(msg.settings.sheet || ""),
        apiKey: String(msg.settings.apiKey || "")
      }).catch(function() {
      });
    }
    return true;
  }
  function normalize(s) {
    if (s === void 0 || s === null) return "";
    return String(s).replace(/[（）()\[\]【】{}]/g, "").replace(/\s+/g, "").replace(/类型[=:：]/g, "").replace(/模式[=:：]/g, "").toLowerCase();
  }
  function safeVariants(node) {
    if (node.type !== "COMPONENT") return {};
    try {
      return node.variantProperties || {};
    } catch (e) {
      return {};
    }
  }
  function isVariantMatch(child, product) {
    if (child.type !== "COMPONENT") return false;
    var wantValues = [];
    var addWant = function addWant2(raw) {
      if (!raw) return;
      String(raw).split(/[,，、]/).forEach(function(seg) {
        var n = normalize(seg);
        if (n && !wantValues.includes(n)) wantValues.push(n);
      });
    };
    addWant(product.componentInstance);
    if (wantValues.length === 0) return false;
    var variantValues = (child.name || "").split(/[,，、]/).map(function(p) {
      return normalize(p);
    }).filter(function(p) {
      return p !== "";
    });
    var keyed = parseKeyedWants(product.componentInstance);
    var vp = safeVariants(child);
    var vpKeys = Object.keys(vp);
    var relevant = keyed.filter(function(w) {
      return vpKeys.some(function(k) {
        return normalize(k) === w.key;
      });
    });
    if (relevant.length > 0) {
      return relevant.every(function(w) {
        return vpKeys.some(function(k) {
          return normalize(k) === w.key && normalize(vp[k]) === w.value;
        });
      });
    }
    return wantValues.every(function(want) {
      return variantValues.includes(want);
    });
  }
  function parseKeyedWants(raw) {
    var out = [];
    String(raw || "").split(/[,，、]/).forEach(function(seg) {
      var m = /^\s*([^=:：]+?)\s*[=:：]\s*(.+?)\s*$/.exec(seg);
      if (m) out.push({ key: normalize(m[1]), value: normalize(m[2]) });
    });
    return out;
  }
  function pickVariant(set, product, current) {
    var hits = set.children.filter(function(c) {
      return isVariantMatch(c, product);
    });
    if (hits.length <= 1) return hits[0] || null;
    var cur = current ? safeVariants(current) : {};
    var same = function(c) {
      var vp = safeVariants(c);
      return Object.keys(vp).filter(function(k) {
        return vp[k] === cur[k];
      }).length;
    };
    hits.sort(function(a, b) {
      return same(b) - same(a);
    });
    return hits[0];
  }
  function findNestedInstances(node) {
    var results = [];
    if (node.type === "INSTANCE" || node.type === "COMPONENT_SET" || node.type === "COMPONENT") {
      results.push(node);
    }
    if (node.children) {
      var _iterator = _createForOfIteratorHelper(node.children), _step;
      try {
        for (_iterator.s(); !(_step = _iterator.n()).done; ) {
          var child = _step.value;
          results.push.apply(results, _toConsumableArray(findNestedInstances(child)));
        }
      } catch (err) {
        _iterator.e(err);
      } finally {
        _iterator.f();
      }
    }
    return results;
  }
  function findAllTextNodes(node) {
    var texts = [];
    if (node.type === "TEXT") texts.push(node);
    if (node.children) {
      var _iterator2 = _createForOfIteratorHelper(node.children), _step2;
      try {
        for (_iterator2.s(); !(_step2 = _iterator2.n()).done; ) {
          var child = _step2.value;
          texts.push.apply(texts, _toConsumableArray(findAllTextNodes(child)));
        }
      } catch (err) {
        _iterator2.e(err);
      } finally {
        _iterator2.f();
      }
    }
    return texts;
  }
  function switchVariant(_x3, _x4) {
    return _switchVariant.apply(this, arguments);
  }
  function _switchVariant() {
    _switchVariant = _asyncToGenerator(/* @__PURE__ */ _regenerator().m(function _callee3(node, product) {
      var nested, processedCount, _iterator6, _step6, instance, mainComponent, parent, targetVariant, variant, newInstance;
      return _regenerator().w(function(_context4) {
        while (1) switch (_context4.n) {
          case 0:
            nested = findNestedInstances(node);
            if (!(nested.length === 0)) {
              _context4.n = 1;
              break;
            }
            figma.notify("\u9009\u4E2D\u7684\u8282\u70B9\u5185\u6CA1\u6709\u627E\u5230\u7EC4\u4EF6\u5B9E\u4F8B\u6216\u7EC4\u4EF6\u96C6");
            return _context4.a(2, false);
          case 1:
            processedCount = 0;
            _iterator6 = _createForOfIteratorHelper(nested);
            try {
              for (_iterator6.s(); !(_step6 = _iterator6.n()).done; ) {
                instance = _step6.value;
                try {
                  if (instance.type === "INSTANCE") {
                    mainComponent = instance.mainComponent;
                    if (mainComponent) {
                      parent = mainComponent.parent;
                      if (parent && parent.type === "COMPONENT_SET") {
                        targetVariant = pickVariant(parent, product, mainComponent);
                        if (targetVariant && targetVariant !== mainComponent) {
                          instance.swapComponent(targetVariant);
                          processedCount++;
                        }
                      }
                    }
                  } else if (instance.type === "COMPONENT_SET") {
                    variant = instance.children.find(function(child) {
                      return isVariantMatch(child, product);
                    });
                    if (variant) {
                      newInstance = variant.createInstance();
                      newInstance.x = instance.x;
                      newInstance.y = instance.y;
                      newInstance.resize(instance.width, instance.height);
                      instance.parent.appendChild(newInstance);
                      instance.remove();
                      figma.currentPage.selection = [newInstance];
                      processedCount++;
                    }
                  }
                } catch (error) {
                  console.error("\u8282\u70B9\u5904\u7406\u51FA\u9519:", error);
                }
              }
            } catch (err) {
              _iterator6.e(err);
            } finally {
              _iterator6.f();
            }
            return _context4.a(2, processedCount);
        }
      }, _callee3);
    }));
    return _switchVariant.apply(this, arguments);
  }
  function updateTextContent(_x5, _x6) {
    return _updateTextContent.apply(this, arguments);
  }
  function _updateTextContent() {
    _updateTextContent = _asyncToGenerator(/* @__PURE__ */ _regenerator().m(function _callee4(node, product) {
      var texts, updated, _iterator7, _step7, text, newText, name, saved, _t4, _t5;
      return _regenerator().w(function(_context5) {
        while (1) switch (_context5.p = _context5.n) {
          case 0:
            texts = findAllTextNodes(node);
            updated = 0;
            _iterator7 = _createForOfIteratorHelper(texts);
            _context5.p = 1;
            _iterator7.s();
          case 2:
            if ((_step7 = _iterator7.n()).done) {
              _context5.n = 8;
              break;
            }
            text = _step7.value;
            _context5.p = 3;
            newText = null;
            name = (text.name || "").trim();
            if (name === "#CN" || name === "#\u4E2D\u6587\u540D\u79F0" || name.includes("\u4E2D\u6587\u540D\u79F0")) {
              newText = product.name || getField(product, headerKey(name));
            } else if (name === "#\u5230\u624B\u4EF7" || name.includes("\u5230\u624B\u4EF7") || name.includes("\u73B0\u4EF7")) {
              newText = PRICE_SYMBOL && product.price ? "\xA5" + product.price : product.price;
            } else if (name === "#\u539F\u4EF7" || name.includes("\u539F\u4EF7") || name.includes("\u5212\u7EBF\u4EF7")) {
              newText = PRICE_SYMBOL && product.originalPrice ? "\xA5" + product.originalPrice : product.originalPrice;
            } else if (name === "#\u5356\u70B9" || name.includes("\u5356\u70B9") || name.includes("\u4EAE\u70B9")) {
              newText = product.sellingPoint;
            } else if (name === "#\u7ACB\u7701\u4EF7" || name.includes("\u7ACB\u7701")) {
              if (product.originalPrice && product.price) {
                saved = Number(product.originalPrice) - Number(product.price);
                newText = PRICE_SYMBOL ? "\xA5" + (saved >= 0 ? saved : 0) : String(saved >= 0 ? saved : 0);
              }
            }
            if ((newText === null || newText === void 0 || newText === "") && name.charAt(0) === "#") {
              newText = getField(product, headerKey(name));
            }
            if (!(newText !== null && newText !== void 0 && newText !== "")) {
              _context5.n = 5;
              break;
            }
            _context5.n = 4;
            return figma.loadFontAsync(text.fontName);
          case 4:
            text.characters = String(newText);
            updated++;
          case 5:
            _context5.n = 7;
            break;
          case 6:
            _context5.p = 6;
            _t4 = _context5.v;
            console.error("\u6587\u672C\u66F4\u65B0\u5931\u8D25:", _t4);
          case 7:
            _context5.n = 2;
            break;
          case 8:
            _context5.n = 10;
            break;
          case 9:
            _context5.p = 9;
            _t5 = _context5.v;
            _iterator7.e(_t5);
          case 10:
            _context5.p = 10;
            _iterator7.f();
            return _context5.f(10);
          case 11:
            return _context5.a(2, updated);
        }
      }, _callee4, null, [[3, 6], [1, 9, 10, 11]]);
    }));
    return _updateTextContent.apply(this, arguments);
  }
  function applyImageBytes(node, bytes) {
    try {
      if (!bytes || bytes.length === 0) return 0;
      var imageNode = null;
      var _walk = function walk(n) {
        if (imageNode) return;
        if (isImageNode(n)) {
          imageNode = n;
          return;
        }
        if (n.children) {
          var _iterator3 = _createForOfIteratorHelper(n.children), _step3;
          try {
            for (_iterator3.s(); !(_step3 = _iterator3.n()).done; ) {
              var child = _step3.value;
              _walk(child);
            }
          } catch (err) {
            _iterator3.e(err);
          } finally {
            _iterator3.f();
          }
        }
      };
      _walk(node);
      if (!imageNode) return 0;
      var image = figma.createImage(bytes);
      var hash = image.hash;
      imageNode.fills = [{
        type: "IMAGE",
        scaleMode: "FILL",
        imageHash: hash
      }];
      return 1;
    } catch (error) {
      console.error("\u56FE\u7247\u5E94\u7528\u5931\u8D25:", error);
      return 0;
    }
  }
  function isImageNode(n) {
    var name = (n.name || "").trim();
    if (name.charAt(0) !== "#" || !/商品图|产品图/.test(name)) return false;
    return "fills" in n && n.type !== "TEXT" && n.type !== "INSTANCE";
  }
  function variantWithValue(set, value, prop) {
    var want = String(value).split(/[,，、\/]/).map(normalize).filter(Boolean);
    for (var w = 0; w < want.length; w++) {
      var hit = set.children.find(function(c) {
        if (c.type !== "COMPONENT") return false;
        var vp = safeVariants(c);
        var keys = prop ? [prop] : Object.keys(vp);
        return keys.some(function(k) {
          return normalize(vp[k]) === want[w];
        });
      });
      if (hit) return hit;
    }
    return null;
  }
  function switchNestedVariants(card, product) {
    var count = 0;
    var walk = function walk2(n) {
      if (n !== card && n.type === "INSTANCE") {
        try {
          var main = n.mainComponent;
          var set = main && main.parent && main.parent.type === "COMPONENT_SET" ? main.parent : null;
          if (set) {
            var name = (n.name || "").trim();
            var target = null;
            if (name.charAt(0) === "#") {
              var key = headerKey(name);
              var value = getField(product, key);
              if ((value === void 0 || value === "") && /卖点/.test(key) && product.sellingPoint) value = product.sellingPoint;
              if (value !== void 0) {
                n.visible = value !== "";
                if (value !== "") target = variantWithValue(set, value);
              }
            } else {
              var own = getField(product, name);
              if (own) target = variantWithValue(set, own);
              var props = set.variantGroupProperties || {};
              for (var prop in props) {
                if (target) break;
                var v = getField(product, prop);
                if (v) {
                  target = variantWithValue(set, v, prop);
                  if (target) break;
                }
              }
            }
            if (target && target !== main) {
              n.swapComponent(target);
              count++;
            }
          }
        } catch (e) {
          console.error("\u5D4C\u5957\u7EC4\u4EF6\u5207\u6362\u5931\u8D25:", n.name, e);
        }
      }
      if (n.children) for (var k = 0; k < n.children.length; k++) walk2(n.children[k]);
    };
    walk(card);
    return count;
  }
  function findImageNodes(node) {
    var result = [];
    var walk = function walk2(n) {
      if (isImageNode(n)) result.push(n);
      if (n.children) {
        for (var k = 0; k < n.children.length; k++) walk2(n.children[k]);
      }
    };
    try {
      walk(node);
    } catch (e) {
      console.error("\u67E5\u627E#\u5546\u54C1\u56FE\u5931\u8D25:", e);
    }
    return result;
  }
  function snapshotImageFills(node) {
    return findImageNodes(node).map(function(n) {
      try {
        return n.fills === figma.mixed ? null : JSON.parse(JSON.stringify(n.fills));
      } catch (e) {
        return null;
      }
    });
  }
  function restoreImageFills(node, snapshot) {
    if (!snapshot || snapshot.length === 0) return;
    var nodes = findImageNodes(node);
    for (var k = 0; k < nodes.length && k < snapshot.length; k++) {
      if (!snapshot[k]) continue;
      try {
        nodes[k].fills = snapshot[k];
      } catch (e) {
        console.error("\u6062\u590D\u4EA7\u54C1\u56FE\u5931\u8D25:", e);
      }
    }
  }
  function downloadImageBytes(_x7) {
    return _downloadImageBytes.apply(this, arguments);
  }
  function _downloadImageBytes() {
    _downloadImageBytes = _asyncToGenerator(/* @__PURE__ */ _regenerator().m(function _callee5(url) {
      var resp, buf, _t6;
      return _regenerator().w(function(_context6) {
        while (1) switch (_context6.p = _context6.n) {
          case 0:
            _context6.p = 0;
            _context6.n = 1;
            return fetch(url);
          case 1:
            resp = _context6.v;
            if (resp.ok) {
              _context6.n = 2;
              break;
            }
            console.error("\u56FE\u7247\u4E0B\u8F7D\u5931\u8D25 status:", resp.status);
            return _context6.a(2, null);
          case 2:
            _context6.n = 3;
            return resp.arrayBuffer();
          case 3:
            buf = _context6.v;
            return _context6.a(2, new Uint8Array(buf));
          case 4:
            _context6.p = 4;
            _t6 = _context6.v;
            console.error("\u56FE\u7247\u4E0B\u8F7D\u5F02\u5E38:", _t6);
            return _context6.a(2, null);
        }
      }, _callee5, null, [[0, 4]]);
    }));
    return _downloadImageBytes.apply(this, arguments);
  }
  function getAbsolutePos(node) {
    try {
      var t = node.absoluteTransform;
      return {
        x: t[0][2],
        y: t[1][2]
      };
    } catch (e) {
      var x = 0, y = 0, cur = node;
      while (cur && cur.type !== "PAGE") {
        if (typeof cur.x === "number") x += cur.x;
        if (typeof cur.y === "number") y += cur.y;
        cur = cur.parent;
      }
      return {
        x,
        y
      };
    }
  }
  var WALL_MARKER = "\u5546\u54C1\u6392\u5899";
  var PRICE_SYMBOL = false;
  var SKIP_IMAGE = false;
  var CARD_MARKER = "\u5546\u54C1\u5361";
  function cardNames(n) {
    var names = [n.name || ""];
    try {
      var main = n.mainComponent;
      if (main) {
        names.push(main.name || "");
        if (main.parent && main.parent.type === "COMPONENT_SET") names.push(main.parent.name || "");
      }
    } catch (e) {
    }
    return names;
  }
  function isCard(n) {
    if (n.type !== "INSTANCE") return false;
    return cardNames(n).some(function(name) {
      return name.indexOf(CARD_MARKER) !== -1;
    });
  }
  function hasCardMarkers(n) {
    var found = false;
    var walk = function walk2(c) {
      if (found) return;
      var name = (c.name || "").trim();
      if (isImageNode(c) || c.type === "TEXT" && name.charAt(0) === "#") {
        found = true;
        return;
      }
      if (c.children) for (var k = 0; k < c.children.length && !found; k++) walk2(c.children[k]);
    };
    try {
      walk(n);
    } catch (e) {
    }
    return found;
  }
  function isMarkedCard(n) {
    return n.type === "INSTANCE" && hasCardMarkers(n);
  }
  function getProductCards(nodes) {
    const cards = collectCards(nodes, isCard);
    return cards.length > 0 ? cards : collectCards(nodes, isMarkedCard);
  }
  function collectCards(nodes, matches) {
    const roots = Array.from(new Set(Array.isArray(nodes) ? nodes : [nodes]));
    const selected = new Set(roots);
    const ordered = [];
    const seen = /* @__PURE__ */ new Set();
    const childOrder = /* @__PURE__ */ new Map();
    const orderedChildren = (parent) => {
      if (childOrder.has(parent)) return childOrder.get(parent);
      const children = Array.from(parent.children || []);
      if (!parent.layoutMode || parent.layoutMode === "NONE") {
        children.sort((a, b) => {
          const A = getAbsolutePos(a), B = getAbsolutePos(b);
          return A.y - B.y || A.x - B.x;
        });
      }
      childOrder.set(parent, children);
      return children;
    };
    const path = (node) => {
      const result = [];
      for (let current = node; current; current = current.parent) result.unshift(current);
      return result;
    };
    const compareRoots = (a, b) => {
      const A = path(a), B = path(b);
      let i = 0;
      while (i < A.length && i < B.length && A[i] === B[i]) i++;
      if (i > 0 && i < A.length && i < B.length) {
        const siblings = orderedChildren(A[i - 1]);
        return siblings.indexOf(A[i]) - siblings.indexOf(B[i]);
      }
      const posA = getAbsolutePos(a), posB = getAbsolutePos(b);
      return posA.y - posB.y || posA.x - posB.x;
    };
    const walk = (node) => {
      if (seen.has(node)) return;
      seen.add(node);
      if (matches(node)) {
        ordered.push(node);
        return;
      }
      for (const child of orderedChildren(node)) walk(child);
    };
    roots.filter((node) => {
      for (let parent = node.parent; parent; parent = parent.parent) {
        if (selected.has(parent)) return false;
      }
      return true;
    }).sort(compareRoots).forEach(walk);
    return ordered;
  }
  function planCards(cards, products) {
    if (!products.some(function(p) {
      return p && p.cardType;
    })) {
      var n = Math.min(cards.length, products.length);
      return { cards: cards.slice(0, n), products: products.slice(0, n), skippedCards: cards.length - n, unusedRows: products.length - n };
    }
    var used = products.map(function() {
      return false;
    });
    var outCards = [], outProducts = [], skipped = 0;
    cards.forEach(function(card) {
      var names = cardNames(card).map(normalize);
      var idx = -1;
      for (var i = 0; i < products.length && idx < 0; i++) {
        if (!used[i] && products[i].cardType && names.indexOf(normalize(products[i].cardType)) >= 0) idx = i;
      }
      for (var j = 0; j < products.length && idx < 0; j++) {
        if (!used[j] && !products[j].cardType) idx = j;
      }
      if (idx < 0) {
        skipped++;
        return;
      }
      used[idx] = true;
      outCards.push(card);
      outProducts.push(products[idx]);
    });
    return { cards: outCards, products: outProducts, skippedCards: skipped, unusedRows: used.filter(function(u) {
      return !u;
    }).length };
  }
  function processSingleCardWithImage(_x0, _x1) {
    return _processSingleCardWithImage.apply(this, arguments);
  }
  function _processSingleCardWithImage() {
    _processSingleCardWithImage = _asyncToGenerator(/* @__PURE__ */ _regenerator().m(function _callee7(card, product) {
      var switched, textUpdated, imgUpdated, bytes, imgSnapshot;
      return _regenerator().w(function(_context8) {
        while (1) switch (_context8.n) {
          case 0:
            imgSnapshot = snapshotImageFills(card);
            _context8.n = 1;
            return switchVariant(card, product);
          case 1:
            switched = _context8.v + switchNestedVariants(card, product);
            if (switched) restoreImageFills(card, imgSnapshot);
            _context8.n = 2;
            return updateTextContent(card, product);
          case 2:
            textUpdated = _context8.v;
            imgUpdated = 0;
            if (!SKIP_IMAGE && product.imageBytes && product.imageBytes.length) {
              imgUpdated = applyImageBytes(card, product.imageBytes);
              _context8.n = 4;
              break;
            }
            if (SKIP_IMAGE || !product.imageUrl) {
              _context8.n = 4;
              break;
            }
            _context8.n = 3;
            return downloadImageBytes(product.imageUrl);
          case 3:
            bytes = _context8.v;
            if (bytes) {
              imgUpdated = applyImageBytes(card, bytes);
              if (imgUpdated === 0) console.error("\u627E\u5230\u56FE\u7247\u4F46\u5E94\u7528\u5931\u8D25, url:", product.imageUrl);
            } else {
              console.error("\u56FE\u7247\u4E0B\u8F7D\u5931\u8D25(\u5B57\u8282\u4E3A\u7A7A), url:", product.imageUrl);
            }
          case 4:
            return _context8.a(2, {
              switched,
              textUpdated,
              imgUpdated
            });
        }
      }, _callee7);
    }));
    return _processSingleCardWithImage.apply(this, arguments);
  }
  function processProduct(_x10) {
    return _processProduct.apply(this, arguments);
  }
  function _processProduct() {
    _processProduct = _asyncToGenerator(/* @__PURE__ */ _regenerator().m(function _callee8(product) {
      var selection, node, result;
      return _regenerator().w(function(_context9) {
        while (1) switch (_context9.n) {
          case 0:
            selection = figma.currentPage.selection;
            if (!(selection.length === 0)) {
              _context9.n = 1;
              break;
            }
            figma.notify("\u8BF7\u5148\u5728 Figma \u9009\u4E2D\u8981\u5904\u7406\u7684\u4EA7\u54C1\u5361");
            return _context9.a(2, {
              switched: 0,
              textUpdated: 0,
              imgUpdated: 0,
              error: "\u8BF7\u5148\u5728 Figma \u4E2D\u9009\u4E2D\u8981\u5904\u7406\u7684\u5546\u54C1\u5361\uFF0C\u518D\u70B9\u51FB\u5E94\u7528"
            });
          case 1:
            node = selection[0];
            _context9.n = 2;
            return processSingleCardWithImage(node, product);
          case 2:
            result = _context9.v;
            return _context9.a(2, result);
        }
      }, _callee8);
    }));
    return _processProduct.apply(this, arguments);
  }
  function processAllInOrder(_x11) {
    return _processAllInOrder.apply(this, arguments);
  }
  function _processAllInOrder() {
    _processAllInOrder = _asyncToGenerator(/* @__PURE__ */ _regenerator().m(function _callee9(products) {
      var selection, cards, count, totalSwitched, totalText, totalImg, i, result, summary, plan;
      return _regenerator().w(function(_context0) {
        while (1) switch (_context0.n) {
          case 0:
            selection = figma.currentPage.selection;
            if (!(selection.length === 0)) {
              _context0.n = 1;
              break;
            }
            figma.notify('\u8BF7\u5148\u9009\u4E2D\u5305\u542B\u5546\u54C1\u5361\u7684"\u8DD1\u4EF7\u683C"\u7EC4');
            figma.ui.postMessage({
              type: "error",
              message: '\u8BF7\u5148\u5728 Figma \u4E2D\u9009\u4E2D\u5305\u542B\u5546\u54C1\u5361\u7684"\u8DD1\u4EF7\u683C"\u7EC4\uFF0C\u518D\u70B9\u51FB\u6279\u91CF\u5904\u7406'
            });
            return _context0.a(2);
          case 1:
            cards = getProductCards(selection);
            if (!(cards.length === 0)) {
              _context0.n = 2;
              break;
            }
            figma.notify('\u672A\u627E\u5230\u5546\u54C1\u5361\u5B9E\u4F8B\uFF0C\u8BF7\u9009\u4E2D"\u8DD1\u4EF7\u683C"\u7EC4');
            figma.ui.postMessage({
              type: "error",
              message: '\u9009\u4E2D\u8303\u56F4\u5185\u6CA1\u6709\u627E\u5230\u5546\u54C1\u5361\uFF1A\u8BF7\u9009\u4E2D"\u8DD1\u4EF7\u683C"\u7EC4\uFF1B\u5546\u54C1\u5361\u8981\u662F\u7EC4\u4EF6\u5B9E\u4F8B\uFF0C\u7EC4\u4EF6\u540D\u542B\u300C\u5546\u54C1\u5361\u300D\uFF08\u5982 \u5546\u54C1\u5361_\u670D\u9970\u3001\u5546\u54C1\u5361_\u5927\uFF09\uFF0C\u6216\u5361\u5185\u6709 #\u5546\u54C1\u56FE\u3001#\u4E2D\u6587\u540D\u79F0 \u7B49\u56FE\u5C42'
            });
            return _context0.a(2);
          case 2:
            plan = planCards(cards, products);
            if (plan.skippedCards || plan.unusedRows) {
              figma.notify("\u6CE8\u610F\uFF1A\u627E\u5230 ".concat(cards.length, " \u4E2A\u5546\u54C1\u5361\uFF0C\u8868\u683C\u6709 ").concat(products.length, " \u884C\uFF0C\u5C06\u5904\u7406 ").concat(plan.cards.length, " \u4E2A"));
            }
            cards = plan.cards;
            products = plan.products;
            count = cards.length;
            figma.notify("\u5F00\u59CB\u6309\u987A\u5E8F\u66F4\u65B0 ".concat(count, " \u4E2A\u5546\u54C1\u5361..."));
            totalSwitched = 0, totalText = 0, totalImg = 0;
            i = 0;
          case 3:
            if (!(i < count)) {
              _context0.n = 6;
              break;
            }
            figma.ui.postMessage({
              type: "progress",
              current: i + 1,
              total: count
            });
            _context0.n = 4;
            return processSingleCardWithImage(cards[i], products[i]);
          case 4:
            result = _context0.v;
            totalSwitched += result.switched;
            totalText += result.textUpdated;
            totalImg += result.imgUpdated;
          case 5:
            i++;
            _context0.n = 3;
            break;
          case 6:
            summary = "\u5DF2\u5904\u7406 ".concat(count, " \u4E2A\u5546\u54C1\u5361\uFF08\u53D8\u4F53\xD7").concat(totalSwitched, ", \u6587\u6848\xD7").concat(totalText, SKIP_IMAGE ? "\uFF0C\u672A\u5904\u7406\u4EA7\u54C1\u56FE\uFF09" : ", \u56FE\xD7".concat(totalImg, "\uFF09"));
            var noName = products.filter(function(p) {
              return !p.name;
            }).length;
            var badImg = SKIP_IMAGE ? 0 : products.filter(function(p) {
              return !p.imageUrl && !(p.imageBytes && p.imageBytes.length) && p.imageSource;
            }).length;
            if (noName) summary += "\uFF1B".concat(noName, " \u884C\u6CA1\u6709\u4E2D\u6587\u540D\u79F0\uFF0C\u4FDD\u7559\u539F\u6587\u5B57");
            if (badImg) summary += "\uFF1B".concat(badImg, " \u884C\u4EA7\u54C1\u56FE\u4E0D\u662F\u7F51\u5740\uFF08\u5982\u5171\u4EAB\u76D8\u8DEF\u5F84\uFF09\uFF0C\u4FDD\u7559\u539F\u56FE\uFF1A\u5728\u7B2C 1 \u6B65\u300C\u9009\u62E9\u56FE\u7247\u6587\u4EF6\u5939\u300D\u6309 SKU \u914D\u56FE\u540E\u518D\u8DD1");
            figma.notify(summary);
            figma.ui.postMessage({
              type: "result",
              message: summary
            });
          case 7:
            return _context0.a(2);
        }
      }, _callee9);
    }));
    return _processAllInOrder.apply(this, arguments);
  }
  var handlePluginMessage = /* @__PURE__ */ (function() {
    var _ref = _asyncToGenerator(/* @__PURE__ */ _regenerator().m(function _callee(msg) {
      var products, result, parts, m, _t;
      return _regenerator().w(function(_context) {
        while (1) switch (_context.p = _context.n) {
          case 0:
            _context.p = 0;
            if (!(msg.type === "fetch-data")) {
              _context.n = 2;
              break;
            }
            _context.n = 1;
            return fetchProductData(msg.spreadsheetId, msg.apiKey, msg.gid);
          case 1:
            products = _context.v;
            figma.ui.postMessage({
              type: "data-loaded",
              products
            });
            figma.notify("\u5DF2\u52A0\u8F7D ".concat(products.length, " \u4E2A\u5546\u54C1"));
            _context.n = 7;
            break;
          case 2:
            if (msg.type === "local-sheets") {
              m = localSheetsToProducts(msg.sheets);
              figma.ui.postMessage({ type: "data-loaded", products: m.products, source: "local", sheet: m.sheet, fileName: msg.fileName || "" });
              figma.notify("\u5DF2\u4ECE\u672C\u5730\u8868\u683C\u52A0\u8F7D ".concat(m.products.length, " \u4E2A\u5546\u54C1"));
              _context.n = 7;
              break;
            }
            if (!(msg.type === "process-product")) {
              _context.n = 4;
              break;
            }
            if (typeof msg.priceSymbol === "boolean") PRICE_SYMBOL = msg.priceSymbol;
            SKIP_IMAGE = msg.skipImage === true;
            _context.n = 3;
            return processProduct(msg.product);
          case 3:
            result = _context.v;
            if (result && result.error) {
              figma.ui.postMessage({
                type: "error",
                message: result.error
              });
              _context.n = 7;
              break;
            }
            parts = [];
            if (result.switched) parts.push("\u53D8\u4F53\xD7".concat(result.switched));
            if (result.textUpdated) parts.push("\u6587\u6848\xD7".concat(result.textUpdated));
            if (result.imgUpdated) parts.push("\u56FE\u7247\xD7".concat(result.imgUpdated));
            figma.notify(parts.length > 0 ? "\u5B8C\u6210: ".concat(parts.join(" / ")) : "\u672A\u66F4\u65B0\u4EFB\u4F55\u5185\u5BB9");
            figma.ui.postMessage({
              type: "result",
              message: parts.length > 0 ? "\u5B8C\u6210\uFF1A".concat(parts.join(" / ")) : "\u672A\u66F4\u65B0\u4EFB\u4F55\u5185\u5BB9\uFF1A\u8BF7\u68C0\u67E5\u9009\u4E2D\u7684\u5546\u54C1\u5361\u548C\u8868\u683C\u6570\u636E"
            });
            _context.n = 7;
            break;
          case 4:
            if (!(msg.type === "process-all-products")) {
              _context.n = 6;
              break;
            }
            if (msg.wallMarker !== void 0 && msg.wallMarker !== null) {
              m = String(msg.wallMarker).trim();
              if (m) WALL_MARKER = m;
            }
            if (typeof msg.priceSymbol === "boolean") PRICE_SYMBOL = msg.priceSymbol;
            SKIP_IMAGE = msg.skipImage === true;
            _context.n = 5;
            return processAllInOrder(msg.products);
          case 5:
            _context.n = 7;
            break;
          case 6:
            if (msg.type === "cancel") {
              figma.closePlugin();
            }
          case 7:
            _context.n = 9;
            break;
          case 8:
            _context.p = 8;
            _t = _context.v;
            console.error("Plugin error:", _t);
            figma.ui.postMessage({
              type: "error",
              message: _t.message,
              code: _t.code
            });
          case 9:
            return _context.a(2);
        }
      }, _callee, null, [[0, 8]]);
    }));
    return function(_x12) {
      return _ref.apply(this, arguments);
    };
  })();
  figma.ui.postMessage({
    type: "ready",
    version: PLUGIN_VERSION
  });
  figma.ui.onmessage = function(msg) {
    if (handleAccountMessage(msg)) return;
    if (handleSheetSettingsMessage(msg)) return;
    if (handlePrefMessage(msg)) return;
    if (handleGvizMessage(msg)) return;
    if (msg && typeof msg.type === "string" && msg.type.indexOf("upd:") === 0) return;
    return handlePluginMessage(msg);
  };
})();
/*! regenerator-runtime -- Copyright (c) 2014-present, Facebook, Inc. -- license (MIT): https://github.com/babel/babel/blob/main/packages/babel-helpers/LICENSE */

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
    let pkg = isPackage(stored) && compareVersions(stored.version, "1.4.2") > 0 ? stored : null;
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
      builtin: "1.4.2",
      running: "1.4.2",
      source: "builtin",
      cached: pkg ? pkg.version : null,
      manifest: "0eaaadd841adbff170c58407cd9b0edb0806abe59f52252dd5430cd03119562b",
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
