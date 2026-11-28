// Today's local review: keep the editor draft across feed/plan refreshes.
import { track } from "../core/usage.js";
var loadedKey = "";
var savedText = "";
function reviewKey() {
  return "wb_review_" + new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit"
  }).format(new Date());
}
function reviewChanged() {
  var input = document.getElementById("reviewInput");
  var status = document.getElementById("reviewStatus");
  if (!input || !status) return;
  var dirty = input.value !== savedText;
  status.textContent = dirty ? "有未保存的内容" : savedText ? "已保存 · " + loadedKey.slice(10) : "收工时，记下一点收获";
  if (dirty && loadedKey !== reviewKey()) status.textContent += " · " + loadedKey.slice(10);
}
export function renderTodayReview() {
  var input = document.getElementById("reviewInput");
  if (!input) return;
  var key = reviewKey();
  if (!loadedKey || (loadedKey !== key && input.value === savedText)) {
    loadedKey = key;
    try { savedText = localStorage.getItem(key) || ""; }
    catch (e) { savedText = ""; }
    input.value = savedText;
  }
  reviewChanged();
}
function saveReview() {
  var input = document.getElementById("reviewInput");
  var hint = document.getElementById("reviewHint");
  if (!input) return;
  if (!loadedKey) loadedKey = reviewKey();
  try {
    localStorage.setItem(loadedKey, input.value);
    savedText = input.value;
    if (hint) hint.textContent = "已保存（" + loadedKey.slice(10) + "）";
    reviewChanged();
    track("review_save");
  } catch (e) {
    if (hint) hint.textContent = "保存失败，内容仍保留在输入框，请重试或复制保存。";
  }
}
window.reviewChanged = reviewChanged;
window.saveReview = saveReview;
