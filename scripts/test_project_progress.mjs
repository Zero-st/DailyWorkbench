// Public rendering behavior with network/storage seams; no browser or dependencies needed.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';

// Exercise the actual public router with no data.json: project reads must still start.
const app = await readFile(new URL('../js/app.js', import.meta.url), 'utf8');
const routerSource = app.slice(app.indexOf('  var __inited = false;'), app.indexOf('  window.switchView = switchView;') + '  window.switchView = switchView;'.length);
let projectRenders = 0, dailyRenders = 0, selectedView = '';
const routerContext = {
  window: {}, document: { querySelectorAll: () => [], getElementById: () => null },
  localStorage: { setItem() {} }, setView: view => { selectedView = view; }, getData: () => null,
  renderProgress: () => projectRenders++, renderDailyPlan: () => dailyRenders++, renderTodayReview() {},
  renderActiveTab: () => assert.fail('null data must not enter feed renderer'), trackProgressOpen() {}
};
vm.runInNewContext(routerSource, routerContext);
routerContext.window.switchView('progress', true);
assert.equal(projectRenders, 1, 'offline project route must render without feed data');
routerContext.window.switchView('home', true);
assert.equal(dailyRenders, 1, 'offline daily plan must render without feed data');
for (const legacy of ['inbox', 'kb', 'distill', 'models', 'ai', 'unknown']) {
  routerContext.window.switchView(legacy, true);
  assert.equal(selectedView, 'home', 'retired or unknown routes must recover to today');
}

const util = await readFile(new URL('../js/core/util.js', import.meta.url), 'utf8');
const helpers = util.slice(0, util.indexOf('// ---------- 自定义弹窗'));
const helperUrl = 'data:text/javascript;base64,' + Buffer.from(helpers).toString('base64');
const source = (await readFile(new URL('../js/views/projects.js', import.meta.url), 'utf8'))
  .replace('"../core/util.js"', JSON.stringify(helperUrl));
const hosts = { dailyPlan: { innerHTML: '' }, projectsOverview: { innerHTML: '' }, progressHistory: { hidden: true } };
const storage = new Map();
globalThis.document = { getElementById: id => hosts[id], addEventListener() {}, hidden: false };
globalThis.window = { addEventListener() {} };
globalThis.localStorage = { setItem: (k, v) => storage.set(k, v), getItem: k => storage.get(k) };
const realSetInterval = globalThis.setInterval;
globalThis.setInterval = () => 0;
const ui = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
globalThis.setInterval = realSetInterval;
const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
const stamp = new Date().toISOString();
const action = { title: '<img src=x onerror=alert(1)>', projectName: '研究', reason: '<svg onload=bad()>', minutes: null };
const plan = { status: 'confirmed', date: today, weeklyGoal: '真实验证', availableMinutes: 60, main: action, alternatives: [action] };
const daily = { ok: true, fetchedAt: stamp, today, plan, draft: { ...plan, status: 'draft', weeklyGoal: '草案目标' }, issues: [] };
const project = { id: 'research', name: '<script>bad()</script>', status: 'fresh', issues: [], snapshot: {
  goal: '提炼知识', phase: '待真实验收', nextActions: [], blockers: [], completion: null, generatedAt: stamp,
  deliveries: [{ title: '接口', state: 'delivered', verification: '未验收', source: 'record.md' }], sources: [{ path: 'record.md' }]
}};
let calls = [];
globalThis.fetch = async (url, options) => {
  calls.push([url, options]);
  return { ok: true, json: async () => url === '/api/projects' ? { ok: true, fetchedAt: stamp, projects: [project], errors: [] } : daily };
};
await Promise.all([ui.renderDailyPlan(), ui.renderProjectsOverview()]);
assert.match(hosts.dailyPlan.innerHTML, /主任务/);
assert.match(hosts.dailyPlan.innerHTML, /today-lead/);
assert.match(hosts.dailyPlan.innerHTML, /安排详情/);
assert.match(hosts.dailyPlan.innerHTML, /复制接续指令/);
assert.match(hosts.dailyPlan.innerHTML, /待确认草案/);
assert.match(hosts.dailyPlan.innerHTML, /草案目标/);
assert.match(hosts.dailyPlan.innerHTML, /&lt;img/);
assert.doesNotMatch(hosts.dailyPlan.innerHTML, /<img|<svg onload/);
assert.match(hosts.projectsOverview.innerHTML, /&lt;script&gt;/);
assert.match(hosts.projectsOverview.innerHTML, /role="tablist"/);
assert.match(hosts.projectsOverview.innerHTML, /总览/);
assert.doesNotMatch(hosts.projectsOverview.innerHTML, /已交付|已验收/);
assert.ok(calls.every(([, options]) => !options.method || options.method === 'GET'));

// Today's refresh reads only its plan; copying never dispatches project work.
calls = [];
await window.wbDailyRefresh();
assert.deepEqual(calls.map(([url]) => url), ['/api/daily-plan']);
let dailyCopy = '';
window.robustCopy = text => { dailyCopy = text; };
window.wbDailyCopy({});
assert.match(dailyCopy, /接续每日安排/);
assert.match(dailyCopy, /不自动执行任务/);
assert.equal(calls.length, 1);
const unchangedDaily = hosts.dailyPlan.innerHTML;
await window.wbDailyRefresh();
assert.equal(hosts.dailyPlan.innerHTML, unchangedDaily, 'unchanged plans do not rebuild reading disclosures');

// Overview compares projects; a project tab shows only that project's details.
const pilot = { ...project, id: 'research-capture', name: '视频项目', snapshot: {
  ...project.snapshot, nextActions: [
    { title: '首项建议', state: 'suggested', source: 'plans/原任务.md#当前行动' },
    { title: '第二项已确认', state: 'confirmed', deadline: '2026-11-01', minutes: 20 },
    { title: '<img src=x onerror=bad()>第三项', state: 'suggested' }
  ], blockers: [{ text: '等待关闭浏览器时机' }, { text: '<script>第二条阻塞</script>' }],
  sources: [{ path: 'plans/项目进度.json' }, { path: 'plans/原任务.md' }]
}};
const workbench = { ...project, id: 'dailyworkbench', name: 'DailyWorkbench' };
let projectRows = [workbench, pilot, project];
globalThis.fetch = async (url, options) => {
  calls.push([url, options]);
  return { ok: true, json: async () => url === '/api/projects' ?
    { ok: true, fetchedAt: stamp, projects: projectRows, errors: [] } : daily };
};
await ui.renderProjectsOverview();
assert.equal(hosts.progressHistory.hidden, true);
assert.ok(hosts.projectsOverview.innerHTML.indexOf('id="pg-tab-research-capture"') < hosts.projectsOverview.innerHTML.indexOf('id="pg-tab-dailyworkbench"'));
assert.match(hosts.projectsOverview.innerHTML, /首项建议/);
assert.doesNotMatch(hosts.projectsOverview.innerHTML, /第二项已确认/);
window.wbProjectSelect('research-capture');
const pilotHtml = hosts.projectsOverview.innerHTML;
const unfolded = pilotHtml.replace(/<details\b[^>]*>[^]*?<\/details>/g, '');
assert.match(unfolded, /首项建议[^]*?建议/);
assert.doesNotMatch(unfolded, /第二项已确认|第三项/);
assert.match(unfolded, /等待关闭浏览器时机[^]*?&lt;script&gt;第二条阻塞/);
assert.match(unfolded, /plans\/项目进度.json/);
assert.match(unfolded, /快照更新/);
assert.match(pilotHtml, /其余行动（2）[^]*?第二项已确认[^]*?已确认[^]*?2026-11-01[^]*?20 分钟[^]*?第三项/);
assert.match(pilotHtml, /交付与验证[^]*?已交付/);
assert.doesNotMatch(pilotHtml, /<img|<script>|已验收/);
assert.match(pilotHtml, /aria-selected="true"[^>]*>[^]*?视频项目/);
const beforeCopy = calls.length;
let copied = '';
window.robustCopy = text => { copied = text; };
window.wbProjectCopy({}, 'resume');
assert.match(copied, /research-capture/);
assert.match(copied, /首项建议/);
assert.match(copied, /plans\/原任务.md#当前行动/);
assert.match(copied, /建议/);
window.wbProjectCopy({}, 'source');
assert.equal(copied, 'plans/原任务.md#当前行动');
assert.equal(calls.length, beforeCopy, 'copying and tab changes must not execute project work');
await ui.renderProjectsOverview();
assert.match(hosts.projectsOverview.innerHTML, /其余行动（2）/, 'refresh keeps the selected project');
window.wbProjectSelect('dailyworkbench');
assert.equal(hosts.progressHistory.hidden, false);
assert.doesNotMatch(hosts.projectsOverview.innerHTML, /首项建议/);
window.wbProjectSelect('research-capture');
assert.equal(hosts.progressHistory.hidden, true);
const selectedHtml = hosts.projectsOverview.innerHTML;
window.wbProjectSelect('unregistered');
assert.equal(hosts.projectsOverview.innerHTML, selectedHtml);

for (const [status, issues, snapshot, label] of [
  ['missing', ['snapshot_missing'], null, '尚未同步'],
  ['error', ['invalid_json'], null, '记录异常'],
  ['stale', ['source_changed: plans/项目进度.json'], pilot.snapshot, '待同步'],
  ['fresh', [], { ...pilot.snapshot, nextActions: [] }, '下一行动尚未明确']
]) {
  projectRows = [{ ...pilot, status, issues, snapshot }, project];
  await ui.renderProjectsOverview();
  assert.match(hosts.projectsOverview.innerHTML, new RegExp(label));
  assert.match(hosts.projectsOverview.innerHTML, /role="tablist"/, 'one bad project must not remove navigation');
  if (status === 'stale') assert.match(hosts.projectsOverview.innerHTML, /原记录已变化：plans\/项目进度.json/);
  if (status === 'error') assert.match(hosts.projectsOverview.innerHTML, /快照格式损坏/);
  if (!snapshot) assert.doesNotMatch(hosts.projectsOverview.innerHTML, /首项建议/);
}
projectRows = [pilot, project];
await ui.renderProjectsOverview();
calls = [];
await window.wbProjectsRefresh();
assert.deepEqual(calls.map(([url]) => url).sort(), ['/api/daily-plan', '/api/projects']);
assert.ok(calls.every(([, options]) => !options.method || options.method === 'GET'));

globalThis.fetch = async () => { throw new Error('offline'); };
// Simulate an old cached plan and a stale cached backend date.
const old = { ...daily, today: '2000-01-01', plan: { ...plan, date: '2000-01-01' }, draft: null };
storage.set('wb_project_progress_v1:/api/daily-plan', JSON.stringify(old));
await Promise.all([ui.renderDailyPlan(), ui.renderProjectsOverview()]);
assert.match(hosts.dailyPlan.innerHTML, /最后成功缓存/);
assert.match(hosts.dailyPlan.innerHTML, /其他日期的确认计划/);
assert.match(hosts.dailyPlan.innerHTML, /2000-01-01/);
assert.match(hosts.projectsOverview.innerHTML, /缓存 · 待核对/);
assert.doesNotMatch(hosts.projectsOverview.innerHTML, /缓存 · 已同步/);
assert.match(hosts.projectsOverview.innerHTML, /无法核对当前来源/);

storage.clear();
await ui.renderDailyPlan();
assert.match(hosts.dailyPlan.innerHTML, /没有可用缓存/);
await ui.renderProjectsOverview();
assert.match(hosts.projectsOverview.innerHTML, /没有可用缓存/);
storage.set('wb_project_progress_v1:/api/projects', '{broken');
await ui.renderProjectsOverview();
assert.match(hosts.projectsOverview.innerHTML, /没有可用缓存/);
console.log('project progress UI: overview/tabs/isolation, action order/copy/source, missing/corrupt/stale, readonly refresh, offline cache, cross-day and escaping passed');
