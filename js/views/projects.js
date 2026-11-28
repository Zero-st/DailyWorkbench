// Multi-project read models (ADR 0017). All writes and AI decisions stay in Codex.
import { esc, escAttr, ic } from "../core/util.js";

var pending = {};
var lastDay = "";
var CACHE_PREFIX = "wb_project_progress_v1:";
var projectResult = null;
var selectedProject = "";
var paintedHost = null;
var paintedContent = "";
var readingPositions = {};
var disclosureState = {};

function dayInShanghai() {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit"
  }).format(new Date());
}

function stamp(value) {
  if (!value || isNaN(new Date(value).getTime())) return "未记录";
  return new Date(value).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai", hour12: false });
}

function badge(text, kind) {
  return '<span class="pg-st ' + (kind || "wait") + '">' + esc(text) + "</span>";
}

function card(title, content, extra) {
  return '<article class="card pg-projects"><h2><span class="ic">' + ic("clipboard") + "</span>" +
    esc(title) + (extra || "") + "</h2>" + content + "</article>";
}

function refreshButton() {
  return '<button type="button" class="btn-sm" onclick="wbProjectsRefresh()">刷新进度</button>';
}

function planningButton() {
  var prompt = "安排今天：读取已接入项目的最新进度与原记录，先确认缺失的本周主目标和今日可用时间。" +
    "按主目标、截止日期、阻塞和可用时间建议 1 件主任务及最多 2 件备选，说明理由。保存为草案，等我明确确认后再保存确认计划。";
  return '<button type="button" class="button ghost" data-cmd="' + escAttr(prompt) +
    '" onclick="wbPlanningCopy(this)">复制规划指令</button>';
}

function issueText(issue) {
  if (issue.indexOf("source_changed:") === 0) return "原记录已变化：" + issue.slice(15).trim();
  if (issue.indexOf("source_unavailable:") === 0) return "原记录无法读取：" + issue.slice(19).trim();
  if (issue === "snapshot_missing") return "还没有进度快照，请在项目收尾时同步。";
  if (issue === "invalid_json") return "进度快照格式损坏，请回原项目核对后重新生成。";
  if (issue === "plan_date_outdated") return "这是其他日期的确认计划，请在 Codex 中安排今天。";
  if (issue === "draft_date_outdated") return "草案日期已过，请重新安排。";
  if (issue.indexOf("plan_reference_changed:") === 0) return "确认计划引用的项目进度已变化，请重新核对：" + issue.split(":").slice(1).join(":").trim();
  if (issue.indexOf("draft_reference_changed:") === 0) return "草案引用的项目进度已变化：" + issue.split(":").slice(1).join(":").trim();
  return "记录需要检查（" + issue + "）";
}

function issues(items) {
  if (!items || !items.length) return "";
  return '<ul class="pg-dim">' + items.map(function (x) { return "<li>" + esc(issueText(x)) + "</li>"; }).join("") + "</ul>";
}

function get(path) {
  if (pending[path]) return pending[path];
  var controller = new AbortController();
  var timer = setTimeout(function () { controller.abort(); }, 5000);
  pending[path] = fetch(path, { cache: "no-store", signal: controller.signal }).then(function (response) {
    if (!response.ok) throw new Error("backend unavailable");
    return response.json();
  }).then(function (data) {
    if (!data || !data.ok || !data.fetchedAt) throw new Error("invalid response");
    if (path === "/api/projects" && !Array.isArray(data.projects)) throw new Error("invalid projects");
    try { localStorage.setItem(CACHE_PREFIX + path, JSON.stringify(data)); } catch (e) { /* caching is optional */ }
    return { data: data, offline: false };
  }).catch(function () {
    try {
      var cached = JSON.parse(localStorage.getItem(CACHE_PREFIX + path) || "null");
      if (cached && cached.ok && cached.fetchedAt) return { data: cached, offline: true };
    } catch (e) { /* corrupt cache is not usable */ }
    return { data: null, offline: true };
  }).finally(function () { clearTimeout(timer); delete pending[path]; });
  return pending[path];
}

function freshness(result) {
  if (!result.data) return '<p class="pg-dim">暂时连接不到本地工作台后端，且没有可用缓存。启动后端后刷新即可。</p>';
  return '<p class="pg-dim">' + (result.offline ? "后端不可用 · 显示最后成功缓存 · 无法核对当前来源 · " : "最近读取：") +
    esc(stamp(result.data.fetchedAt)) + "</p>";
}

function nextAction(action, primary) {
  var title = esc(action.title);
  return "<p>" + (primary ? "<b>" + title + "</b>" : title) + " " +
    badge(action.state === "confirmed" ? "已确认" : "建议", action.state === "confirmed" ? "doing" : "wait") +
    (action.deadline ? " · 截止 " + esc(action.deadline) : "") +
    (action.minutes ? " · 预计 " + esc(action.minutes) + " 分钟" : "") + "</p>";
}

function projectStatus(project, offline) {
  var states = { fresh: ["快照与原记录一致", "wait"], stale: ["待同步", "warn"], missing: ["尚未同步", "wait"], error: ["记录异常", "bad"] };
  var status = offline ? ["缓存 · 待核对", "warn"] : (states[project.status] || states.error);
  return badge(status[0], status[1]);
}

function projectIcon(project) {
  return ic({ "research-capture": "database", "xiaohongshu-research": "fileText", dailyworkbench: "barChart2" }[project.id] || "clipboard");
}

function selectButton(project, label) {
  return '<button type="button" class="btn-sm pg-open-project" data-project="' + escAttr(project.id) +
    '" onclick="wbProjectSelect(this.dataset.project)">' + esc(label) + ' <span aria-hidden="true">→</span></button>';
}

function summaryCard(project, offline) {
  var snap = project.snapshot;
  var action = snap && snap.nextActions[0];
  return '<article class="card pg-projects pg-summary"><div class="pg-project-name"><span class="ic">' + projectIcon(project) +
    '</span><h3>' + esc(project.name) + '</h3></div>' + projectStatus(project, offline) + issues(project.issues) +
    '<div class="pg-summary-stage"><span class="pg-caption">当前阶段</span><p class="pg-clamp" title="' + escAttr(snap && snap.phase || "未记录") + '">' +
    esc(snap && snap.phase || "未记录") + '</p></div><div class="pg-summary-action"><div class="pg-section-label">下一行动' +
    (action ? badge(action.state === "confirmed" ? "已确认" : "建议", action.state === "confirmed" ? "doing" : "wait") : '') + '</div>' +
    (action ? '<p><b>' + esc(action.title) + '</b></p>' : '<p class="pg-dim">下一行动尚未明确。</p>') + '</div><div class="pg-summary-blocker"><span class="pg-caption">' +
    ic(snap && snap.blockers.length ? "alertTriangle" : "info") + ' 阻塞与依赖</span><p class="pg-clamp">' +
    esc(snap && snap.blockers.length ? snap.blockers[0].text : "未记录阻塞；以原记录为准。") + '</p>' +
    (snap && snap.blockers.length > 1 ? '<span class="pg-dim">另有 ' + (snap.blockers.length - 1) + ' 项，进入项目查看</span>' : '') +
    '</div><div class="pg-summary-footer"><span class="pg-dim">快照更新：' + esc(stamp(snap && snap.generatedAt)) + '</span>' +
    selectButton(project, "查看项目") + '</div></article>';
}

function projectDetail(project, offline) {
  var snap = project.snapshot;
  var head = '<article class="card pg-projects pg-project-heading"><div class="pg-project-name"><span class="ic">' + projectIcon(project) +
    '</span><h2>' + esc(project.name) + '</h2>' + projectStatus(project, offline) + '</div>' + issues(project.issues);
  if (!snap) return head + '<p class="pg-dim">当前没有可用的项目快照，请回原项目核对后同步。</p></article>';
  head += '<p class="pg-clamp">当前阶段 · ' + esc(snap.phase || "未记录") + '</p><p class="pg-dim">快照更新：' + esc(stamp(snap.generatedAt)) + '</p>' +
    '<details data-reading="goal"><summary>目标与阶段原文</summary><p><b>目标</b> · ' + esc(snap.goal || "待明确") + '</p><p><b>阶段</b> · ' +
    esc(snap.phase || "未记录") + '</p></details></article>';
  var action = snap.nextActions[0];
  var next = '<h2><span class="ic">' + ic("play") + '</span>下一行动</h2>';
  if (action) {
    next += nextAction(action, true) + '<p class="pg-dim">从原项目继续阅读与判断，工作台不执行任务。</p>' +
      '<div class="pg-project-actions"><button type="button" class="button sm" onclick="wbProjectCopy(this,\'resume\')">' + ic("copy") +
      ' 复制接续指令</button><button type="button" class="btn-sm" onclick="wbProjectCopy(this,\'source\')">' + ic("fileText") + ' 复制原记录位置</button></div>' +
      '<p id="pgCopyHint" class="pg-dim" role="status"></p>';
    if (snap.nextActions.length > 1) next += '<details data-reading="actions"><summary>其余行动（' + (snap.nextActions.length - 1) + '）</summary>' +
      snap.nextActions.slice(1).map(function (a) { return nextAction(a, false); }).join("") + '</details>';
  } else next += '<p class="pg-dim">下一行动尚未明确。</p>';
  var blockers = '<h2><span class="ic">' + ic("alertTriangle") + '</span>阻塞与依赖</h2>' +
    (snap.blockers.length ? '<ul class="pg-blockers">' + snap.blockers.map(function (b) { return '<li>' + esc(b.text) + '</li>'; }).join("") + '</ul>' :
      '<p class="pg-dim">未记录阻塞；以原记录为准。</p>');
  var evidence = '<details data-reading="deliveries"><summary>交付与验证</summary>' +
    (snap.deliveries.length ? snap.deliveries.map(function (d) {
      return '<p><b>' + esc(d.title) + '</b> ' + badge(d.state === "verified" ? "已验收" : "已交付", d.state === "verified" ? "ok" : "doing") +
        '</p><p class="pg-dim">' + esc(d.verification || "验证情况未记录") + '</p>';
    }).join("") : '<p class="pg-dim">尚未记录交付。</p>') + '</details>';
  if (snap.completion) evidence += '<p class="pg-dim">' + esc(snap.completion.basis) + ' · ' + snap.completion.done + '/' + snap.completion.total + '</p>';
  evidence += '<details data-reading="sources"><summary>来源文件（' + snap.sources.length + '）</summary><ul class="pg-dim">' +
    snap.sources.map(function (s) { return '<li>' + esc(s.path) + '</li>'; }).join("") + '</ul></details>' +
    '<p class="pg-dim">主来源：' + esc(snap.sources[0] && snap.sources[0].path || "未记录") + '</p>';
  return head + '<div class="pg-project-columns"><article class="card pg-projects pg-next-action">' + next +
    '</article><article class="card pg-projects">' + blockers + '</article></div><article class="card pg-projects pg-evidence">' + evidence + '</article>';
}

function progressVisible() {
  var view = document.getElementById("view-progress");
  return !view || view.classList.contains("active");
}

export function rememberProjectPosition() {
  if (!progressVisible()) return;
  readingPositions[selectedProject] = window.scrollY || 0;
  var host = document.getElementById("projectsOverview");
  if (host && host.querySelectorAll) {
    disclosureState[selectedProject] = Array.from(host.querySelectorAll("details[data-reading][open]")).map(function (el) { return el.dataset.reading; });
  }
}

function paintProjects(restorePosition) {
  var host = document.getElementById("projectsOverview");
  if (!host || !projectResult) return;
  var data = projectResult.data;
  // Match the approved preview: content projects first, the workbench itself last.
  // This changes presentation only; registration and each project's source/action order stay intact.
  var rows = data ? data.projects.filter(function (p) { return p.id !== "dailyworkbench"; }).concat(
    data.projects.filter(function (p) { return p.id === "dailyworkbench"; })) : [];
  if (data && !rows.some(function (p) { return p.id === selectedProject; })) selectedProject = "";
  var selected = rows.find(function (p) { return p.id === selectedProject; });
  var history = document.getElementById("progressHistory");
  if (history) history.hidden = !selected || selected.id !== "dailyworkbench";
  var fingerprint = JSON.stringify([rows, data && data.errors, projectResult.offline, selectedProject]);
  if (paintedHost !== host || paintedContent !== fingerprint) {
    var tab = function (id, name, extra) {
      var active = id === selectedProject;
      return '<button type="button" role="tab" id="pg-tab-' + escAttr(id || "overview") + '" aria-controls="pg-project-panel" aria-selected="' + active +
        '" tabindex="' + (active ? 0 : -1) + '" data-project="' + escAttr(id) + '" onclick="wbProjectSelect(this.dataset.project)">' + esc(name) + (extra || "") + '</button>';
    };
    var nav = '<div class="pg-project-tabs" role="tablist" aria-label="项目进度" onkeydown="wbProjectKey(event)">' + tab("", "总览") +
      rows.map(function (p) { return tab(p.id, p.name, p.status !== "fresh" || projectResult.offline ? projectStatus(p, projectResult.offline) : ""); }).join("") + '</div>';
    var body = selected ? projectDetail(selected, projectResult.offline) :
      (rows.length ? '<div class="pg-overview-intro"><h2>项目总览</h2><p class="pg-dim">查看当前阶段、下一行动与阻塞</p></div><div class="pg-project-grid">' +
        rows.map(function (p) { return summaryCard(p, projectResult.offline); }).join("") + '</div><p class="pg-project-note">' + ic("info") +
        ' 项目执行与记录更新仍在原项目完成</p>' : (data ? card("尚未接入项目", '<p class="pg-dim">在 Codex 中登记项目后，这里会显示各项目的目标、下一步和阻塞。</p>') : ""));
    host.innerHTML = '<div class="pg-browser"><div class="pg-project-toolbar"><div id="pgFreshness">' + freshness(projectResult) + '</div>' + refreshButton() + '</div>' + nav +
      '<section role="tabpanel" id="pg-project-panel" aria-labelledby="pg-tab-' + escAttr(selectedProject || "overview") + '">' +
      (data ? issues(data.errors) : "") + body + '</section></div>';
    paintedHost = host;
    paintedContent = fingerprint;
    if (host.querySelectorAll) host.querySelectorAll("details[data-reading]").forEach(function (el) {
      el.open = (disclosureState[selectedProject] || []).indexOf(el.dataset.reading) >= 0;
    });
  }
  var fresh = document.getElementById("pgFreshness");
  if (fresh) fresh.innerHTML = freshness(projectResult);
  if (restorePosition && progressVisible() && window.scrollTo) window.scrollTo(0, readingPositions[selectedProject] || 0);
}

function selectProject(id) {
  if (!projectResult || !projectResult.data || (id && !projectResult.data.projects.some(function (p) { return p.id === id; }))) return;
  rememberProjectPosition();
  selectedProject = id;
  paintProjects(true);
  var button = document.getElementById("pg-tab-" + (id || "overview"));
  if (button) button.focus({ preventScroll: true });
}

function projectKey(event) {
  var tabs = Array.from(event.currentTarget.querySelectorAll('[role="tab"]'));
  var index = tabs.indexOf(event.target);
  if (index < 0) return;
  var next = { ArrowRight: (index + 1) % tabs.length, ArrowLeft: (index + tabs.length - 1) % tabs.length, Home: 0, End: tabs.length - 1 }[event.key];
  if (next === undefined) return;
  event.preventDefault();
  var id = tabs[next].dataset.project;
  selectProject(id);
}

function copyProject(button, kind) {
  var project = projectResult && projectResult.data && projectResult.data.projects.find(function (p) { return p.id === selectedProject; });
  var snap = project && project.snapshot;
  var action = snap && snap.nextActions[0];
  if (!action) return;
  var source = action.source || (snap.sources[0] && snap.sources[0].path);
  if (!source) return;
  var text = kind === "source" ? source :
    '继续项目“' + project.name + '”（' + project.id + '）。\n先读取原项目约定与原记录：' + source +
    '\n快照更新：' + stamp(snap.generatedAt) + '；' + (projectResult.offline ? '缓存，当前来源未核对' : project.status === "fresh" ? '快照与登记原记录一致' : '来源待核对') +
    '\n首项行动：' + action.title + '（' + (action.state === "confirmed" ? '已确认' : '建议，尚未确认') + '）。' +
    '\n请先核对最新原文、相关材料和阻塞，再说明接续步骤；建议不等于实施授权，不自动执行任务或改写进度。';
  window.robustCopy(text, "pgCopyHint", kind === "source" ? "已复制原项目内相对位置" : "已复制，回原项目粘贴后发送", "复制被拦截，请从下方文本手动复制", button);
  // Native readonly input also provides a usable fallback when clipboard access is denied.
  var hint = document.getElementById("pgCopyFallback");
  if (hint) hint.remove();
  var status = document.getElementById("pgCopyHint");
  if (status) status.insertAdjacentHTML("afterend", '<details id="pgCopyFallback" data-reading="copy"><summary>查看复制内容</summary><textarea readonly aria-label="复制内容">' + esc(text) + '</textarea></details>');
}

export function renderProjectsOverview(restorePosition) {
  var host = document.getElementById("projectsOverview");
  if (!host) return;
  return get("/api/projects").then(function (result) {
    if (document.getElementById("projectsOverview") !== host) return;
    if (!restorePosition) rememberProjectPosition();
    projectResult = result;
    paintProjects(restorePosition);
  });
}

function planAction(action, title) {
  return "<h3>" + esc(title) + " · " + esc(action.title) + '</h3><p class="pg-dim">' + esc(action.projectName) +
    (action.minutes ? " · 预计 " + esc(action.minutes) + " 分钟" : " · 用时待估") +
    "</p><p>排序理由：" + esc(action.reason) + "</p>";
}

var dailyResult = null;
var dailyHost = null;
var dailyFingerprint = "";
export function renderDailyPlan() {
  var host = document.getElementById("dailyPlan");
  if (!host) return;
  return get("/api/daily-plan").then(function (result) {
    if (document.getElementById("dailyPlan") !== host) return;
    dailyResult = result;
    var data = result.data;
    var today = dayInShanghai();
    var alerts = data ? (data.issues || []).slice() : [];
    if (data && data.plan && data.plan.date !== today && alerts.indexOf("plan_date_outdated") < 0) alerts.push("plan_date_outdated");
    if (data && data.draft && data.draft.date !== today && alerts.indexOf("draft_date_outdated") < 0) alerts.push("draft_date_outdated");
    var fingerprint = JSON.stringify([data && data.plan, data && data.draft, alerts, result.offline, today]);
    if (dailyHost === host && dailyFingerprint === fingerprint) {
      var readTime = host.querySelector && host.querySelector(".today-read-time");
      if (readTime) readTime.innerHTML = freshness(result);
      lastDay = today;
      return;
    }
    var plan = data && data.plan;
    var needsReview = result.offline || alerts.length > 0;
    var warning = (result.offline ? freshness(result) : "") + issues(alerts);
    var out = warning ? '<div class="today-warning">' + warning + '</div>' : "";
    if (plan) {
      var current = plan.date === today;
      out += '<article class="card today-lead"><div class="today-eyebrow">' + ic("sun") +
        (current ? '今日主任务' : '上次主任务') + '<span class="today-status">' +
        (current && !needsReview ? '已确认' : '待核对') + ' · ' + esc(plan.date) + '</span></div><h2>' + esc(plan.main.title) +
        '</h2><div class="today-meta"><span>' + esc(plan.main.projectName) + '</span><span>' +
        (plan.main.minutes ? '预计 ' + esc(plan.main.minutes) + ' 分钟' : '用时待估') + '</span><span>今日可用 ' + esc(plan.availableMinutes) +
        ' 分钟</span></div><div class="today-lead-actions"><button type="button" class="button" onclick="wbDailyCopy(this)">' + ic("copy") +
        (needsReview ? ' 复制核对指令' : ' 复制接续指令') + '</button></div><details class="today-context"><summary>安排详情</summary><p><b>本周目标</b> · ' +
        esc(plan.weeklyGoal) + '</p><p>排序理由：' + esc(plan.main.reason) + '</p><div class="today-read-time">' + freshness(result) + '</div>';
      if (plan.alternatives.length) out += '<details class="today-backup"><summary>备选 · 有余力再做，不计入今天承诺</summary>' +
        plan.alternatives.map(function (a, i) { return planAction(a, "备选 " + (i + 1)); }).join("") + '</details>';
      out += planningButton() + '</details><p id="dailyCopyHint" class="today-copy-hint" role="status"></p><div id="dailyCopyFallback"></div></article>';
    } else {
      out += '<article class="card today-lead empty"><span class="today-empty-mark">' + ic("clipboard") +
        '</span><div class="today-empty-copy"><h2>今天的安排，还没定</h2><p>在 Codex 中说“安排今天”，确认后会显示在这里。</p></div>' + planningButton() + '</article>';
    }
    if (data && data.draft) out += '<details class="card today-draft"><summary>待确认草案 · ' + esc(data.draft.date) + '</summary><p><b>本周目标</b> · ' +
      esc(data.draft.weeklyGoal) + '</p>' + planAction(data.draft.main, '建议主任务') + data.draft.alternatives.map(function (a, i) {
        return planAction(a, '建议备选 ' + (i + 1));
      }).join('') + '<p>请回 Codex 明确确认；现有确认计划保留。</p></details>';
    // Preserve reading disclosures when updated data really requires a repaint.
    var open = host.querySelectorAll ? Array.from(host.querySelectorAll('details[open]')).map(function (el) { return el.className; }) : [];
    host.innerHTML = out;
    if (host.querySelectorAll) host.querySelectorAll('details').forEach(function (el) { if (open.indexOf(el.className) >= 0) el.open = true; });
    dailyHost = host; dailyFingerprint = fingerprint; lastDay = today;
  });
}
function copyDaily(button) {
  var data = dailyResult && dailyResult.data;
  if (!data || !data.plan) return;
  var plan = data.plan;
  var text = '接续每日安排（' + plan.date + '）：' + plan.main.projectName + ' / ' + plan.main.projectId +
    '，行动ID：' + plan.main.actionId + '。\n主任务：' + plan.main.title + '。\n本周目标：' + plan.weeklyGoal +
    '。\n请先读取该项目最新快照和原任务，核对日期、来源、材料与阻塞；该安排可能已过期或需核对。先说明接续步骤，不自动执行任务或改写进度。';
  window.robustCopy(text, 'dailyCopyHint', '已复制，回原项目粘贴后发送', '复制被拦截，请从下方文本手动复制', button);
  var fallback = document.getElementById('dailyCopyFallback');
  if (fallback) fallback.innerHTML = '<details class="today-context"><summary>查看复制内容</summary><textarea class="sf" readonly aria-label="每日安排复制内容">' + esc(text) + '</textarea></details>';
}
window.wbDailyCopy = copyDaily;
window.wbDailyRefresh = renderDailyPlan;

function refreshProjects() {
  return Promise.all([renderDailyPlan(), renderProjectsOverview()]);
}

window.wbProjectsRefresh = refreshProjects;
window.wbProjectSelect = selectProject;
window.wbProjectKey = projectKey;
window.wbProjectCopy = copyProject;
window.addEventListener("focus", refreshProjects);
document.addEventListener("visibilitychange", function () { if (!document.hidden) refreshProjects(); });
setInterval(function () {
  if (!document.hidden && lastDay && lastDay !== dayInShanghai()) refreshProjects();
}, 60000);

window.wbPlanningCopy = function (button) {
  var text = button.getAttribute("data-cmd");
  var host = document.getElementById("dailyCopyFallback");
  if (!host) {
    var daily = document.getElementById("dailyPlan");
    if (daily) daily.insertAdjacentHTML("beforeend", '<p id="dailyCopyHint" class="today-copy-hint" role="status"></p><div id="dailyCopyFallback"></div>');
    host = document.getElementById("dailyCopyFallback");
  }
  window.robustCopy(text, "dailyCopyHint", "已复制，到 Codex 粘贴后发送", "复制被拦截，请手动复制", button);
  if (host) host.innerHTML = '<details class="today-context"><summary>查看规划指令</summary><textarea class="sf" readonly aria-label="规划指令">' + esc(text) + '</textarea></details>';
};
