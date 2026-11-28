// 共享应用状态（ES Module）：数据快照 __data 与当前视图 __view 的唯一真源。
// 原为 app.js 私有闭包变量，抽出后可被各视图模块 import 共享。
//
// 状态仅由本模块写入，window 镜像保留给既有跨模块处理器。
/** @typedef {import("./net.js").WBData} WBData */
/** @type {WBData|null} */
var _data = null;
/** @type {string} */
var _view = "home";
window.__view = _view; // 初值镜像，供经典脚本守卫读取

/** @returns {WBData|null} 当前数据快照 */
export function getData() { return _data; }
/** @param {WBData} d @returns {WBData} 设置并镜像到 window.__data */
export function setData(d) { _data = d; window.__data = d; return d; }
/** @returns {string} 当前视图 id */
export function getView() { return _view; }
/** @param {string} v @returns {string} 设置并镜像到 window.__view */
export function setView(v) { _view = v; window.__view = v; return v; }
