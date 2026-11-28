// 功能：待办清单（可勾选，localStorage 纯前端）。从 app.js 剥出，行为不变。
// todosLoad/todosSave/renderTodos 供 app.js（boot/backup）与 dash 视图 import；
// addTodo/toggleTodo/delTodo/clearDone 挂 window 供内联 onclick。
import { esc, ic, undoSnack } from "../core/util.js";
import { track } from "../core/usage.js";

var TODO_KEY = "wb_todos";
export function todosLoad() {
  try { return JSON.parse(localStorage.getItem(TODO_KEY) || "[]"); } catch (e) { return []; }
}
export function todosSave(list) { try { localStorage.setItem(TODO_KEY, JSON.stringify(list)); } catch (e) {} }
export function renderTodos() {
  var ul = document.getElementById("todosList");
  if (!ul) return;
  var list = todosLoad();
  var done = list.filter(function (t) { return t.done; }).length;
  var prog = document.getElementById("todoProg");
  if (prog) prog.textContent = list.length ? done + " / " + list.length + " 已完成" : "从一件事开始";
  var row = function (t, i) {
    return '<li class="task-row' + (t.done ? " done" : "") + '"><label>' +
      '<input type="checkbox" ' + (t.done ? "checked" : "") + ' onchange="toggleTodo(' + i + ')">' +
      '<span class="task-text">' + esc(t.text) + '</span></label>' +
      '<button type="button" class="task-delete" onclick="delTodo(' + i + ')" aria-label="删除待办：' + esc(t.text) + '">' + ic("trash") + '</button></li>';
  };
  var active = [], completed = [];
  list.forEach(function (t, i) { (t.done ? completed : active).push(row(t, i)); });
  ul.innerHTML = active.length ? active.join("") : '<li class="task-empty"><span class="today-empty-mark">' + ic(done ? "check" : "plus") +
    '</span><div><strong>' + (done ? "待办都完成了，歇一会儿吧" : "先写一件，现在就能做的事") +
    '</strong><p>' + (done ? "可以写两句复盘，给今天收个尾。" : "不用列满一天，想到下一步就记下来。") + '</p></div></li>';
  var host = document.getElementById("todosCompleted");
  if (host) {
    var previous = host.querySelector && host.querySelector("details");
    var open = previous && previous.open;
    host.innerHTML = completed.length ? '<details class="task-completed"' + (open ? ' open' : '') + '><summary>已完成 · ' + done +
      ' 项</summary><ul class="task-list">' + completed.join("") + '</ul><button type="button" class="text-btn" onclick="clearDone()">清除已完成</button></details>' : "";
  }
}
function addTodo() {
  var ta = document.getElementById("todoInput");
  var t = (ta.value || "").trim();
  var h = document.getElementById("todosHint");
  if (!t) { if (h) h.textContent = "先写点内容"; return; }
  var list = todosLoad();
  list.unshift({ text: t, done: false, at: Date.now() });
  todosSave(list); ta.value = ""; if (h) h.textContent = "✓ 已添加";
  track("todo_add");
  renderTodos();
}
function toggleTodo(i) {
  var list = todosLoad();
  if (i < 0 || i >= list.length) return;
  list[i].done = !list[i].done;
  todosSave(list); renderTodos();
}
function delTodo(i) {
  var list = todosLoad();
  if (i < 0 || i >= list.length) return;
  var removed = list[i];
  list.splice(i, 1); todosSave(list); renderTodos();
  undoSnack("已删除待办", function () {
    var l = todosLoad(); l.splice(Math.min(i, l.length), 0, removed); todosSave(l); renderTodos();
  });
}
function clearDone() {
  var list = todosLoad().filter(function (t) { return !t.done; });
  todosSave(list); renderTodos();
  var h = document.getElementById("todosHint");
  if (h) h.textContent = "✓ 已清除已完成";
}

window.addTodo = addTodo;
window.toggleTodo = toggleTodo;
window.delTodo = delTodo;
window.clearDone = clearDone;
