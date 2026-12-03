/******/ (() => { // webpackBootstrap
function _typeof(o) { "@babel/helpers - typeof"; return _typeof = "function" == typeof Symbol && "symbol" == typeof Symbol.iterator ? function (o) { return typeof o; } : function (o) { return o && "function" == typeof Symbol && o.constructor === Symbol && o !== Symbol.prototype ? "symbol" : typeof o; }, _typeof(o); }
function _regeneratorValues(e) { if (null != e) { var t = e["function" == typeof Symbol && Symbol.iterator || "@@iterator"], r = 0; if (t) return t.call(e); if ("function" == typeof e.next) return e; if (!isNaN(e.length)) return { next: function next() { return e && r >= e.length && (e = void 0), { value: e && e[r++], done: !e }; } }; } throw new TypeError(_typeof(e) + " is not iterable"); }
function _regenerator() { /*! regenerator-runtime -- Copyright (c) 2014-present, Facebook, Inc. -- license (MIT): https://github.com/babel/babel/blob/main/packages/babel-helpers/LICENSE */ var e, t, r = "function" == typeof Symbol ? Symbol : {}, n = r.iterator || "@@iterator", o = r.toStringTag || "@@toStringTag"; function i(r, n, o, i) { var c = n && n.prototype instanceof Generator ? n : Generator, u = Object.create(c.prototype); return _regeneratorDefine2(u, "_invoke", function (r, n, o) { var i, c, u, f = 0, p = o || [], y = !1, G = { p: 0, n: 0, v: e, a: d, f: d.bind(e, 4), d: function d(t, r) { return i = t, c = 0, u = e, G.n = r, a; } }; function d(r, n) { for (c = r, u = n, t = 0; !y && f && !o && t < p.length; t++) { var o, i = p[t], d = G.p, l = i[2]; r > 3 ? (o = l === n) && (u = i[(c = i[4]) ? 5 : (c = 3, 3)], i[4] = i[5] = e) : i[0] <= d && ((o = r < 2 && d < i[1]) ? (c = 0, G.v = n, G.n = i[1]) : d < l && (o = r < 3 || i[0] > n || n > l) && (i[4] = r, i[5] = n, G.n = l, c = 0)); } if (o || r > 1) return a; throw y = !0, n; } return function (o, p, l) { if (f > 1) throw TypeError("Generator is already running"); for (y && 1 === p && d(p, l), c = p, u = l; (t = c < 2 ? e : u) || !y;) { i || (c ? c < 3 ? (c > 1 && (G.n = -1), d(c, u)) : G.n = u : G.v = u); try { if (f = 2, i) { if (c || (o = "next"), t = i[o]) { if (!(t = t.call(i, u))) throw TypeError("iterator result is not an object"); if (!t.done) return t; u = t.value, c < 2 && (c = 0); } else 1 === c && (t = i["return"]) && t.call(i), c < 2 && (u = TypeError("The iterator does not provide a '" + o + "' method"), c = 1); i = e; } else if ((t = (y = G.n < 0) ? u : r.call(n, G)) !== a) break; } catch (t) { i = e, c = 1, u = t; } finally { f = 1; } } return { value: t, done: y }; }; }(r, o, i), !0), u; } var a = {}; function Generator() {} function GeneratorFunction() {} function GeneratorFunctionPrototype() {} t = Object.getPrototypeOf; var c = [][n] ? t(t([][n]())) : (_regeneratorDefine2(t = {}, n, function () { return this; }), t), u = GeneratorFunctionPrototype.prototype = Generator.prototype = Object.create(c); function f(e) { return Object.setPrototypeOf ? Object.setPrototypeOf(e, GeneratorFunctionPrototype) : (e.__proto__ = GeneratorFunctionPrototype, _regeneratorDefine2(e, o, "GeneratorFunction")), e.prototype = Object.create(u), e; } return GeneratorFunction.prototype = GeneratorFunctionPrototype, _regeneratorDefine2(u, "constructor", GeneratorFunctionPrototype), _regeneratorDefine2(GeneratorFunctionPrototype, "constructor", GeneratorFunction), GeneratorFunction.displayName = "GeneratorFunction", _regeneratorDefine2(GeneratorFunctionPrototype, o, "GeneratorFunction"), _regeneratorDefine2(u), _regeneratorDefine2(u, o, "Generator"), _regeneratorDefine2(u, n, function () { return this; }), _regeneratorDefine2(u, "toString", function () { return "[object Generator]"; }), (_regenerator = function _regenerator() { return { w: i, m: f }; })(); }
function _regeneratorDefine2(e, r, n, t) { var i = Object.defineProperty; try { i({}, "", {}); } catch (e) { i = 0; } _regeneratorDefine2 = function _regeneratorDefine(e, r, n, t) { function o(r, n) { _regeneratorDefine2(e, r, function (e) { return this._invoke(r, n, e); }); } r ? i ? i(e, r, { value: n, enumerable: !t, configurable: !t, writable: !t }) : e[r] = n : (o("next", 0), o("throw", 1), o("return", 2)); }, _regeneratorDefine2(e, r, n, t); }
function _toConsumableArray(r) { return _arrayWithoutHoles(r) || _iterableToArray(r) || _unsupportedIterableToArray(r) || _nonIterableSpread(); }
function _nonIterableSpread() { throw new TypeError("Invalid attempt to spread non-iterable instance.\nIn order to be iterable, non-array objects must have a [Symbol.iterator]() method."); }
function _iterableToArray(r) { if ("undefined" != typeof Symbol && null != r[Symbol.iterator] || null != r["@@iterator"]) return Array.from(r); }
function _arrayWithoutHoles(r) { if (Array.isArray(r)) return _arrayLikeToArray(r); }
function _createForOfIteratorHelper(r, e) { var t = "undefined" != typeof Symbol && r[Symbol.iterator] || r["@@iterator"]; if (!t) { if (Array.isArray(r) || (t = _unsupportedIterableToArray(r)) || e && r && "number" == typeof r.length) { t && (r = t); var _n = 0, F = function F() {}; return { s: F, n: function n() { return _n >= r.length ? { done: !0 } : { done: !1, value: r[_n++] }; }, e: function e(r) { throw r; }, f: F }; } throw new TypeError("Invalid attempt to iterate non-iterable instance.\nIn order to be iterable, non-array objects must have a [Symbol.iterator]() method."); } var o, a = !0, u = !1; return { s: function s() { t = t.call(r); }, n: function n() { var r = t.next(); return a = r.done, r; }, e: function e(r) { u = !0, o = r; }, f: function f() { try { a || null == t["return"] || t["return"](); } finally { if (u) throw o; } } }; }
function _unsupportedIterableToArray(r, a) { if (r) { if ("string" == typeof r) return _arrayLikeToArray(r, a); var t = {}.toString.call(r).slice(8, -1); return "Object" === t && r.constructor && (t = r.constructor.name), "Map" === t || "Set" === t ? Array.from(r) : "Arguments" === t || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(t) ? _arrayLikeToArray(r, a) : void 0; } }
function _arrayLikeToArray(r, a) { (null == a || a > r.length) && (a = r.length); for (var e = 0, n = Array(a); e < a; e++) n[e] = r[e]; return n; }
function asyncGeneratorStep(n, t, e, r, o, a, c) { try { var i = n[a](c), u = i.value; } catch (n) { return void e(n); } i.done ? t(u) : Promise.resolve(u).then(r, o); }
function _asyncToGenerator(n) { return function () { var t = this, e = arguments; return new Promise(function (r, o) { var a = n.apply(t, e); function _next(n) { asyncGeneratorStep(a, r, o, _next, _throw, "next", n); } function _throw(n) { asyncGeneratorStep(a, r, o, _next, _throw, "throw", n); } _next(void 0); }); }; }
function _defineProperties(e, r) { for (var t = 0; t < r.length; t++) { var o = r[t]; o.enumerable = o.enumerable || !1, o.configurable = !0, "value" in o && (o.writable = !0), Object.defineProperty(e, _toPropertyKey(o.key), o); } }
function _createClass(e, r, t) { return r && _defineProperties(e.prototype, r), t && _defineProperties(e, t), Object.defineProperty(e, "prototype", { writable: !1 }), e; }
function _toPropertyKey(t) { var i = _toPrimitive(t, "string"); return "symbol" == _typeof(i) ? i : i + ""; }
function _toPrimitive(t, r) { if ("object" != _typeof(t) || !t) return t; var e = t[Symbol.toPrimitive]; if (void 0 !== e) { var i = e.call(t, r || "default"); if ("object" != _typeof(i)) return i; throw new TypeError("@@toPrimitive must return a primitive value."); } return ("string" === r ? String : Number)(t); }
function _classCallCheck(a, n) { if (!(a instanceof n)) throw new TypeError("Cannot call a class as a function"); }
// 浣客·妙笔排图（Product Image Generator）Figma Plugin - Main Code
// 版本号：每次调整后更新，并同步 ui.html 标题和 CHANGELOG.md
var PLUGIN_VERSION = 'v1.2.2';
figma.showUI(__html__, {
  width: 420,
  height: 680,
  // 让界面跟随 Figma 浅色/深色主题（注入 --figma-color-* 变量）
  themeColors: true
});

// Google Sheets API configuration
var GOOGLE_SHEETS_API_KEY = '';
var SPREADSHEET_ID = '';

// ===== 商品数据结构（对应您的表格列）=====
var ProductData = /*#__PURE__*/_createClass(function ProductData(data) {
  _classCallCheck(this, ProductData);
  this.id = data.id || ''; // style列 (D)
  this.name = data.name || ''; // 中文名称 (H，短名称)
  this.fullName = data.fullName || ''; // 名称 (G，长名称，用于列表显示)
  this.variant = data.variant || ''; // style (D)
  this.componentInstance = data.componentInstance || ''; // 组件示例 (I，变体名)
  this.price = data.price || ''; // 到手价 (J)
  this.originalPrice = data.originalPrice || ''; // 原价 (K)
  this.imageUrl = data.imageUrl || ''; // 商品图 (L，URL)
  this.sellingPoint = data.sellingPoint || ''; // 卖点 (M)
  this.文案 = data.文案 || '';
}); // ===== 从 Google Sheets 读取数据 =====
// 带超时的 fetch（Figma沙箱不支持AbortController，用Promise.race实现）
function fetchWithTimeout(url) {
  var timeoutMs = arguments.length > 1 && arguments[1] !== undefined ? arguments[1] : 15000;
  var timeoutPromise = new Promise(function (_, reject) {
    setTimeout(function () {
      return reject(new Error('请求超时'));
    }, timeoutMs);
  });
  return Promise.race([fetch(url), timeoutPromise]);
}
function fetchProductData(_x, _x2) {
  return _fetchProductData.apply(this, arguments);
} // ===== 匹配工具函数 =====
function _fetchProductData() {
  _fetchProductData = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee2(spreadsheetId, apiKey) {
    var sheetCandidates, data, lastError, _i2, _sheetCandidates, sheet, range, url, response, rows, headers, colIndex, products, _loop, i, _t2, _t3;
    return _regenerator().w(function (_context3) {
      while (1) switch (_context3.p = _context3.n) {
        case 0:
          _context3.p = 0;
          GOOGLE_SHEETS_API_KEY = apiKey;
          SPREADSHEET_ID = spreadsheetId;

          // 优先尝试常见工作表名（"Products"，否则 "Sheet1"），不依赖 metadata 端点（它常返回403）
          sheetCandidates = ['Products', 'Sheet1', 'sheet1'];
          data = null;
          lastError = '';
          _i2 = 0, _sheetCandidates = sheetCandidates;
        case 1:
          if (!(_i2 < _sheetCandidates.length)) {
            _context3.n = 9;
            break;
          }
          sheet = _sheetCandidates[_i2];
          range = "".concat(sheet, "!A:M"); // 读到M列（卖点）
          url = "https://sheets.googleapis.com/v4/spreadsheets/".concat(SPREADSHEET_ID, "/values/").concat(range, "?key=").concat(GOOGLE_SHEETS_API_KEY);
          _context3.p = 2;
          _context3.n = 3;
          return fetchWithTimeout(url);
        case 3:
          response = _context3.v;
          if (!response.ok) {
            _context3.n = 5;
            break;
          }
          _context3.n = 4;
          return response.json();
        case 4:
          data = _context3.v;
          return _context3.a(3, 9);
        case 5:
          lastError = "HTTP ".concat(response.status);
        case 6:
          _context3.n = 8;
          break;
        case 7:
          _context3.p = 7;
          _t2 = _context3.v;
          lastError = _t2.message || String(_t2);
        case 8:
          _i2++;
          _context3.n = 1;
          break;
        case 9:
          if (data) {
            _context3.n = 10;
            break;
          }
          console.error('读取表格失败:', lastError);
          throw new Error('读取Google表格失败: ' + lastError + '，请检查工作表是否为"Products"或"Sheet1"');
        case 10:
          rows = data.values || [];
          if (!(rows.length === 0)) {
            _context3.n = 11;
            break;
          }
          return _context3.a(2, []);
        case 11:
          headers = rows[0];
          colIndex = {
            style: headers.findIndex(function (h) {
              return h === 'style' || h === 'SKU' || h === 'sku';
            }),
            // 中文名称必须精确匹配 H列；不能用 '名称'，因为 G列也叫"名称"(长名称)
            name: headers.findIndex(function (h) {
              return h === '中文名称' || h === '商品名称';
            }),
            fullName: headers.findIndex(function (h) {
              return h === '名称';
            }),
            // G列长名称，用于列表显示
            componentInstance: headers.findIndex(function (h) {
              return h === '组件示例' || h === '组件实例';
            }),
            price: headers.findIndex(function (h) {
              return h === '到手价';
            }),
            originalPrice: headers.findIndex(function (h) {
              return h === '原价';
            }),
            imageUrl: headers.findIndex(function (h) {
              return h === '商品图';
            }),
            sellingPoint: headers.findIndex(function (h) {
              return h === '卖点';
            })
          };
          products = [];
          _loop = /*#__PURE__*/_regenerator().m(function _loop() {
            var row, get;
            return _regenerator().w(function (_context2) {
              while (1) switch (_context2.n) {
                case 0:
                  row = rows[i];
                  if (!(!row || row.every(function (cell) {
                    return cell === '' || cell === undefined || cell === null;
                  }))) {
                    _context2.n = 1;
                    break;
                  }
                  return _context2.a(2, 1);
                case 1:
                  get = function get(idx) {
                    return idx >= 0 && row[idx] !== undefined ? row[idx] : '';
                  };
                  products.push(new ProductData({
                    id: get(colIndex.style),
                    variant: get(colIndex.style),
                    name: get(colIndex.name),
                    // H列 中文名称（短）
                    fullName: get(colIndex.fullName),
                    // G列 名称（长）
                    componentInstance: get(colIndex.componentInstance),
                    price: get(colIndex.price),
                    originalPrice: get(colIndex.originalPrice),
                    imageUrl: get(colIndex.imageUrl),
                    sellingPoint: get(colIndex.sellingPoint),
                    文案: get(colIndex.name)
                  }));
                case 2:
                  return _context2.a(2);
              }
            }, _loop);
          });
          i = 1;
        case 12:
          if (!(i < rows.length)) {
            _context3.n = 15;
            break;
          }
          return _context3.d(_regeneratorValues(_loop()), 13);
        case 13:
          if (!_context3.v) {
            _context3.n = 14;
            break;
          }
          return _context3.a(3, 14);
        case 14:
          i++;
          _context3.n = 12;
          break;
        case 15:
          return _context3.a(2, products);
        case 16:
          _context3.p = 16;
          _t3 = _context3.v;
          console.error('Error fetching data from Google Sheets:', _t3);
          throw _t3;
        case 17:
          return _context3.a(2);
      }
    }, _callee2, null, [[2, 7], [0, 16]]);
  }));
  return _fetchProductData.apply(this, arguments);
}
function normalize(s) {
  if (s === undefined || s === null) return '';
  return String(s).replace(/[（）()\[\]【】{}]/g, '').replace(/\s+/g, '').replace(/类型[=:：]/g, '').replace(/模式[=:：]/g, '').toLowerCase();
}
function safeVariants(node) {
  if (node.type !== 'COMPONENT') return {};
  try {
    return node.variantProperties || {};
  } catch (e) {
    return {};
  }
}

// 判断变体是否匹配（用户值和变体name都按逗号拆段逐段比对）
function isVariantMatch(child, product) {
  if (child.type !== 'COMPONENT') return false;
  var wantValues = [];
  var addWant = function addWant(raw) {
    if (!raw) return;
    String(raw).split(/[,，、]/).forEach(function (seg) {
      var n = normalize(seg);
      if (n && !wantValues.includes(n)) wantValues.push(n);
    });
  };
  addWant(product.componentInstance);
  if (wantValues.length === 0) return false;
  var variantValues = (child.name || '').split(/[,，、]/).map(function (p) {
    return normalize(p);
  }).filter(function (p) {
    return p !== '';
  });
  return wantValues.every(function (want) {
    return variantValues.includes(want);
  });
}

// 递归查找嵌套的组件实例
function findNestedInstances(node) {
  var results = [];
  if (node.type === 'INSTANCE' || node.type === 'COMPONENT_SET' || node.type === 'COMPONENT') {
    results.push(node);
  }
  if (node.children) {
    var _iterator = _createForOfIteratorHelper(node.children),
      _step;
    try {
      for (_iterator.s(); !(_step = _iterator.n()).done;) {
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

// 递归查找所有文本节点
function findAllTextNodes(node) {
  var texts = [];
  if (node.type === 'TEXT') texts.push(node);
  if (node.children) {
    var _iterator2 = _createForOfIteratorHelper(node.children),
      _step2;
    try {
      for (_iterator2.s(); !(_step2 = _iterator2.n()).done;) {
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

// ===== 切换变体（接受 node 参数）=====
function switchVariant(_x3, _x4) {
  return _switchVariant.apply(this, arguments);
} // ===== 更新文本内容 =====
function _switchVariant() {
  _switchVariant = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee3(node, product) {
    var nested, processedCount, _iterator6, _step6, instance, mainComponent, parent, targetVariant, variant, newInstance;
    return _regenerator().w(function (_context4) {
      while (1) switch (_context4.n) {
        case 0:
          nested = findNestedInstances(node);
          if (!(nested.length === 0)) {
            _context4.n = 1;
            break;
          }
          figma.notify('选中的节点内没有找到组件实例或组件集');
          return _context4.a(2, false);
        case 1:
          processedCount = 0;
          _iterator6 = _createForOfIteratorHelper(nested);
          try {
            for (_iterator6.s(); !(_step6 = _iterator6.n()).done;) {
              instance = _step6.value;
              try {
                if (instance.type === 'INSTANCE') {
                  mainComponent = instance.mainComponent;
                  if (mainComponent) {
                    parent = mainComponent.parent;
                    if (parent && parent.type === 'COMPONENT_SET') {
                      targetVariant = parent.children.find(function (child) {
                        return isVariantMatch(child, product);
                      });
                      if (targetVariant) {
                        instance.swapComponent(targetVariant);
                        processedCount++;
                      }
                    }
                  }
                } else if (instance.type === 'COMPONENT_SET') {
                  variant = instance.children.find(function (child) {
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
                console.error('节点处理出错:', error);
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
} // ===== 用图片字节数组(Uint8Array)更新商品图（#商品图 节点）=====
function _updateTextContent() {
  _updateTextContent = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee4(node, product) {
    var texts, updated, _iterator7, _step7, text, newText, name, saved, _t4, _t5;
    return _regenerator().w(function (_context5) {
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
          newText = null; // 根据图层名精确匹配（用户命名：#中文名称、#到手价、#原价、#卖点、#立省价）
          name = (text.name || '').trim();
          if (name === '#中文名称' || name.includes('中文名称')) {
            newText = product.name;
          } else if (name === '#到手价' || name.includes('到手价') || name.includes('现价')) {
            newText = PRICE_SYMBOL && product.price ? '¥' + product.price : product.price;
          } else if (name === '#原价' || name.includes('原价') || name.includes('划线价')) {
            newText = PRICE_SYMBOL && product.originalPrice ? '¥' + product.originalPrice : product.originalPrice;
          } else if (name === '#卖点' || name.includes('卖点') || name.includes('亮点')) {
            newText = product.sellingPoint;
          } else if (name === '#立省价' || name.includes('立省')) {
            // 立省 = 原价 - 到手价
            if (product.originalPrice && product.price) {
              saved = Number(product.originalPrice) - Number(product.price);
              newText = PRICE_SYMBOL ? '¥' + (saved >= 0 ? saved : 0) : String(saved >= 0 ? saved : 0);
            }
          }
          if (!(newText !== null && newText !== undefined && newText !== '')) {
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
          console.error('文本更新失败:', _t4);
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
    // 递归按图层名精确查找名为 "#商品图" 的节点（RECTANGLE）
    var imageNode = null;
    var _walk = function walk(n) {
      if (imageNode) return;
      var name = (n.name || '').trim();
      if (name === '#商品图') {
        imageNode = n;
        return;
      }
      if (n.children) {
        var _iterator3 = _createForOfIteratorHelper(n.children),
          _step3;
        try {
          for (_iterator3.s(); !(_step3 = _iterator3.n()).done;) {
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

    // figma.createImage 直接接受 Uint8Array，保留PNG透明（参考Google Sheets Sync）
    var image = figma.createImage(bytes);
    var hash = image.hash;
    imageNode.fills = [{
      type: 'IMAGE',
      scaleMode: 'FILL',
      imageHash: hash
    }];
    return 1;
  } catch (error) {
    console.error('图片应用失败:', error);
    return 0;
  }
}

// ===== 切变体前后保留产品图：swapComponent 会把 #商品图 重置成变体默认图 =====
function findImageNodes(node) {
  var result = [];
  var walk = function walk(n) {
    if ((n.name || '').trim() === '#商品图') result.push(n);
    if (n.children) {
      for (var k = 0; k < n.children.length; k++) walk(n.children[k]);
    }
  };
  try {
    walk(node);
  } catch (e) {
    console.error('查找#商品图失败:', e);
  }
  return result;
}
function snapshotImageFills(node) {
  return findImageNodes(node).map(function (n) {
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
      console.error('恢复产品图失败:', e);
    }
  }
}

// ===== 主代码直接下载图片为字节数组（不经过UI/base64，保留PNG）=====
function downloadImageBytes(_x7) {
  return _downloadImageBytes.apply(this, arguments);
} // ===== 获取节点在页面上的绝对坐标（考虑父级画板/自动布局/旋转缩放变换）=====
function _downloadImageBytes() {
  _downloadImageBytes = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee5(url) {
    var resp, buf, _t6;
    return _regenerator().w(function (_context6) {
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
          console.error('图片下载失败 status:', resp.status);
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
          console.error('图片下载异常:', _t6);
          return _context6.a(2, null);
      }
    }, _callee5, null, [[0, 4]]);
  }));
  return _downloadImageBytes.apply(this, arguments);
}
function getAbsolutePos(node) {
  try {
    // Figma 的 absoluteTransform 为 2D 矩阵，平移分量在最后一列，[0][2]=x, [1][2]=y
    var t = node.absoluteTransform;
    return {
      x: t[0][2],
      y: t[1][2]
    };
  } catch (e) {
    // 回退：沿父链累加相对坐标
    var x = 0,
      y = 0,
      cur = node;
    while (cur && cur.type !== 'PAGE') {
      if (typeof cur.x === 'number') x += cur.x;
      if (typeof cur.y === 'number') y += cur.y;
      cur = cur.parent;
    }
    return {
      x: x,
      y: y
    };
  }
}

// ===== 大组（排墙）标识 =====
// 每个"大组"的名字中一定包含该关键字（如"男女鞋_商品排墙_页面切片"）。
// 批量时先按大组整组跑完，再跑下一组；组内才按坐标排序。
// 默认 '商品排墙'，可在 UI 界面的「大组名称关键字」输入框中修改。
var WALL_MARKER = '商品排墙';

// 是否给价格（到手价/原价/立省价）加人民币符号 ￥。
// 表格里是纯数字时保持 false（多加 ¥）；可在 UI 的「给价格加 ￥ 符号」勾选框中控制。
var PRICE_SYMBOL = false;
// 是否跳过产品图（只跑价格和文案）：由 UI 的「批量处理(只跑价格/文案)」按钮设置
var SKIP_IMAGE = false;

// ===== 判断节点是否为"新的商品卡"实例 =====
function isCard(n) {
  if (n.type !== 'INSTANCE') return false;
  try {
    var set = n.mainComponent && n.mainComponent.parent;
    return n.name === '新的商品卡' || set && set.type === 'COMPONENT_SET' && set.name === '新的商品卡';
  } catch (e) {
    return n.name === '新的商品卡';
  }
}

// ===== 收集选中范围内所有"新的商品卡"，按"排墙大组"分组后整组输出 =====
// 传入一个或多个根节点（支持多选，混合"画板"与"自动布局"分组）。
// 规则：每个名字含 WALL_MARKER 的容器视为一个"大组"；先按大组绝对坐标排序（上→下、左→右），
//       再在每个大组内按卡片绝对坐标排序（上→下、左→右）。
// 这样保证"跑完 A 大组的全部卡，才去跑 B 大组"，不会跨组交错。
// ===== 按布局层级收集商品卡：自动布局保留子项顺序，自由布局按位置 =====
function getProductCards(nodes) {
  const roots = Array.from(new Set(Array.isArray(nodes) ? nodes : [nodes]));
  const selected = new Set(roots);
  const ordered = [];
  const seen = new Set();
  const childOrder = new Map();

  const orderedChildren = (parent) => {
    if (childOrder.has(parent)) return childOrder.get(parent);
    const children = Array.from(parent.children || []);
    // 自动布局（含换行）以 children 的逻辑顺序为准，不受卡片高度、
    // 对齐、旋转或反向堆叠的绘制顺序影响。
    if (!parent.layoutMode || parent.layoutMode === 'NONE') {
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
  // 多选顺序由共同祖先的布局决定，避免受用户点击次序影响。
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
    if (isCard(node)) {
      ordered.push(node);
      return; // 一张商品卡只占一行，不把内部嵌套实例再当成商品卡。
    }
    for (const child of orderedChildren(node)) walk(child);
  };
  roots.filter(node => {
    for (let parent = node.parent; parent; parent = parent.parent) {
      if (selected.has(parent)) return false;
    }
    return true;
  }).sort(compareRoots).forEach(walk);
  return ordered;
}

// ===== 处理单个商品卡实例（切变体 + 更新文案 + 换图片）=====
function processSingleCard(_x8, _x9) {
  return _processSingleCard.apply(this, arguments);
} // ===== 处理单个商品卡（主代码直接下载图片并应用，保留PNG）=====
function _processSingleCard() {
  _processSingleCard = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee6(card, product) {
    var switched, textUpdated, imgUpdated;
    return _regenerator().w(function (_context7) {
      while (1) switch (_context7.n) {
        case 0:
          _context7.n = 1;
          return switchVariant(card, product);
        case 1:
          switched = _context7.v;
          _context7.n = 2;
          return updateTextContent(card, product);
        case 2:
          textUpdated = _context7.v;
          _context7.n = 3;
          return updateProductImage(card, product);
        case 3:
          imgUpdated = _context7.v;
          return _context7.a(2, {
            switched: switched,
            textUpdated: textUpdated,
            imgUpdated: imgUpdated
          });
      }
    }, _callee6);
  }));
  return _processSingleCard.apply(this, arguments);
}
function processSingleCardWithImage(_x0, _x1) {
  return _processSingleCardWithImage.apply(this, arguments);
} // ===== 处理单个产品（用户选了具体位置）=====
function _processSingleCardWithImage() {
  _processSingleCardWithImage = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee7(card, product) {
    var switched, textUpdated, imgUpdated, bytes, imgSnapshot;
    return _regenerator().w(function (_context8) {
      while (1) switch (_context8.n) {
        case 0:
          // 切变体前记下当前产品图，切完恢复（否则会被重置成变体默认图）
          imgSnapshot = snapshotImageFills(card);
          _context8.n = 1;
          return switchVariant(card, product);
        case 1:
          switched = _context8.v;
          if (switched) restoreImageFills(card, imgSnapshot);
          _context8.n = 2;
          return updateTextContent(card, product);
        case 2:
          textUpdated = _context8.v;
          // 图片：主代码 fetch 下载为 Uint8Array，再应用到 #商品图（不转JPG，保留PNG透明）
          imgUpdated = 0;
          // 只跑价格/文案模式：不下载、不替换产品图
          if (SKIP_IMAGE || !product.imageUrl) {
            _context8.n = 4;
            break;
          }
          _context8.n = 3;
          return downloadImageBytes(product.imageUrl);
        case 3:
          bytes = _context8.v;
          if (bytes) {
            // 变体切换可能替换了节点，重新在 card 内查找 #商品图 应用
            imgUpdated = applyImageBytes(card, bytes);
            if (imgUpdated === 0) console.error('找到图片但应用失败, url:', product.imageUrl);
          } else {
            console.error('图片下载失败(字节为空), url:', product.imageUrl);
          }
        case 4:
          return _context8.a(2, {
            switched: switched,
            textUpdated: textUpdated,
            imgUpdated: imgUpdated
          });
      }
    }, _callee7);
  }));
  return _processSingleCardWithImage.apply(this, arguments);
}
function processProduct(_x10) {
  return _processProduct.apply(this, arguments);
} // ===== 按 Excel 顺序依次更新跑价格组里的所有商品卡 =====
function _processProduct() {
  _processProduct = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee8(product) {
    var selection, node, result;
    return _regenerator().w(function (_context9) {
      while (1) switch (_context9.n) {
        case 0:
          selection = figma.currentPage.selection;
          if (!(selection.length === 0)) {
            _context9.n = 1;
            break;
          }
          figma.notify('请先在 Figma 选中要处理的产品卡');
          return _context9.a(2, {
            switched: 0,
            textUpdated: 0,
            imgUpdated: 0,
            error: '请先在 Figma 中选中要处理的商品卡，再点击应用'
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
} // ===== 消息处理 =====
function _processAllInOrder() {
  _processAllInOrder = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee9(products) {
    var selection, cards, count, totalSwitched, totalText, totalImg, i, result, summary;
    return _regenerator().w(function (_context0) {
      while (1) switch (_context0.n) {
        case 0:
          selection = figma.currentPage.selection;
          if (!(selection.length === 0)) {
            _context0.n = 1;
            break;
          }
          figma.notify('请先选中包含商品卡的"跑价格"组');
          figma.ui.postMessage({
            type: 'error',
            message: '请先在 Figma 中选中包含商品卡的"跑价格"组，再点击批量处理'
          });
          return _context0.a(2);
        case 1:
          // 支持多选：把选中范围内所有"画板/自动布局"分组里的商品卡一并收集，按绝对坐标排序
          cards = getProductCards(selection);
          if (!(cards.length === 0)) {
            _context0.n = 2;
            break;
          }
          figma.notify('未找到"新的商品卡"实例，请选中"跑价格"组');
          figma.ui.postMessage({
            type: 'error',
            message: '选中范围内没有找到"新的商品卡"实例，请确认选中的是"跑价格"组'
          });
          return _context0.a(2);
        case 2:
          if (cards.length !== products.length) {
            figma.notify("\u6CE8\u610F\uFF1A\u627E\u5230 ".concat(cards.length, " \u4E2A\u5546\u54C1\u5361\uFF0C\u8868\u683C\u6709 ").concat(products.length, " \u884C\uFF0C\u5C06\u6309\u4E24\u8005\u8F83\u5C0F\u503C ").concat(Math.min(cards.length, products.length), " \u5904\u7406"));
          }
          count = Math.min(cards.length, products.length);
          figma.notify("\u627E\u5230 ".concat(cards.length, " \u4E2A\u5546\u54C1\u5361\uFF0C\u5F00\u59CB\u6309\u987A\u5E8F\u66F4\u65B0 ").concat(count, " \u4E2A..."));
          totalSwitched = 0, totalText = 0, totalImg = 0;
          i = 0;
        case 3:
          if (!(i < count)) {
            _context0.n = 6;
            break;
          }
          figma.ui.postMessage({
            type: 'progress',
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
          summary = "已处理 ".concat(count, " 个商品卡（变体×").concat(totalSwitched, ", 文案×").concat(totalText, SKIP_IMAGE ? "，未处理产品图）" : ", 图×".concat(totalImg, "）"));
          figma.notify(summary);
          figma.ui.postMessage({
            type: 'result',
            message: summary
          });
        case 7:
          return _context0.a(2);
      }
    }, _callee9);
  }));
  return _processAllInOrder.apply(this, arguments);
}
figma.ui.onmessage = /*#__PURE__*/function () {
  var _ref = _asyncToGenerator(/*#__PURE__*/_regenerator().m(function _callee(msg) {
    var products, result, parts, m, _t;
    return _regenerator().w(function (_context) {
      while (1) switch (_context.p = _context.n) {
        case 0:
          _context.p = 0;
          if (!(msg.type === 'fetch-data')) {
            _context.n = 2;
            break;
          }
          _context.n = 1;
          return fetchProductData(msg.spreadsheetId, msg.apiKey);
        case 1:
          products = _context.v;
          figma.ui.postMessage({
            type: 'data-loaded',
            products: products
          });
          figma.notify("\u5DF2\u52A0\u8F7D ".concat(products.length, " \u4E2A\u5546\u54C1"));
          _context.n = 7;
          break;
        case 2:
          if (!(msg.type === 'process-product')) {
            _context.n = 4;
            break;
          }
          if (typeof msg.priceSymbol === 'boolean') PRICE_SYMBOL = msg.priceSymbol;
          SKIP_IMAGE = msg.skipImage === true;
          _context.n = 3;
          return processProduct(msg.product);
        case 3:
          result = _context.v;
          if (result && result.error) {
            figma.ui.postMessage({
              type: 'error',
              message: result.error
            });
            _context.n = 7;
            break;
          }
          parts = [];
          if (result.switched) parts.push("\u53D8\u4F53\xD7".concat(result.switched));
          if (result.textUpdated) parts.push("\u6587\u6848\xD7".concat(result.textUpdated));
          if (result.imgUpdated) parts.push("\u56FE\u7247\xD7".concat(result.imgUpdated));
          figma.notify(parts.length > 0 ? "\u5B8C\u6210: ".concat(parts.join(' / ')) : '未更新任何内容');
          figma.ui.postMessage({
            type: 'result',
            message: parts.length > 0 ? "\u5B8C\u6210\uFF1A".concat(parts.join(' / ')) : '未更新任何内容：请检查选中的商品卡和表格数据'
          });
          _context.n = 7;
          break;
        case 4:
          if (!(msg.type === 'process-all-products')) {
            _context.n = 6;
            break;
          }
          // 读取 UI 传来的「大组名称关键字」，用于分组（默认 '商品排墙'）
          if (msg.wallMarker !== undefined && msg.wallMarker !== null) {
            m = String(msg.wallMarker).trim();
            if (m) WALL_MARKER = m;
          }
          if (typeof msg.priceSymbol === 'boolean') PRICE_SYMBOL = msg.priceSymbol;
          SKIP_IMAGE = msg.skipImage === true;
          _context.n = 5;
          return processAllInOrder(msg.products);
        case 5:
          _context.n = 7;
          break;
        case 6:
          if (msg.type === 'cancel') {
            figma.closePlugin();
          }
        case 7:
          _context.n = 9;
          break;
        case 8:
          _context.p = 8;
          _t = _context.v;
          console.error('Plugin error:', _t);
          figma.ui.postMessage({
            type: 'error',
            message: _t.message
          });
        case 9:
          return _context.a(2);
      }
    }, _callee, null, [[0, 8]]);
  }));
  return function (_x12) {
    return _ref.apply(this, arguments);
  };
}();
figma.ui.postMessage({
  type: 'ready',
  version: PLUGIN_VERSION
});
/******/ })()
;