// Exercise retained news rendering and history switching through public entry points.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';

const read = path => readFile(new URL('../' + path, import.meta.url), 'utf8');
const util = await read('js/core/util.js');
const feeds = await read('js/core/feeds.js');
const info = await read('js/views/info.js');
const hosts = {};
const context = {
  window: {}, document: { getElementById: id => hosts[id] },
  localStorage: { getItem: () => null },
  isFav: url => url === 'https://example.com/today',
  mountInfoSearch() {},
};
const plain = source => source.replace(/^import .*;\r?\n/gm, '').replace(/\bexport /g, '');
vm.createContext(context);
vm.runInContext(plain(util.slice(0, util.indexOf('// ---------- 自定义弹窗'))), context);
vm.runInContext(plain(feeds), context);
vm.runInContext(plain(info), context);
for (const id of ['news', 'dnews', 'hnews', 'gt', 'ph', 'sspai', 'x']) {
  hosts[id + 'Block'] = { innerHTML: '' };
  hosts[id + 'Body'] = { innerHTML: '' };
}
const current = { date: '2026-10-28', count: 1, sections: [{ label: '今日', items: [{
  title: '<今日新闻>', url: 'https://example.com/today', aiSummary: '保留摘要', aiTags: ['工具'],
}] }] };
const past = { date: '2026-10-27', count: 1, sections: [{ label: '昨天', items: [{
  title: '昨日新闻', url: 'https://example.com/yesterday', summary: '历史摘要',
}] }] };
context.renderInfo({ aiDaily: { ...current, history: [current, past] } });
assert.match(hosts.newsBlock.innerHTML, /2026-10-27/);
assert.match(hosts.newsBody.innerHTML, /&lt;今日新闻&gt;/);
assert.match(hosts.newsBody.innerHTML, /保留摘要/);
assert.match(hosts.newsBody.innerHTML, /info-tag/);
assert.match(hosts.newsBody.innerHTML, /https:\/\/example.com\/today/);
assert.match(hosts.newsBody.innerHTML, /fav-btn on/);
hosts.newsSel = { value: past.date };
context.window.feedDateChanged('news');
assert.match(hosts.newsBody.innerHTML, /昨日新闻/);
assert.doesNotMatch(hosts.newsBody.innerHTML, /今日新闻/);
hosts.newsSel.value = 'missing';
context.window.feedDateChanged('news');
assert.match(hosts.newsBody.innerHTML, /今日新闻/);
for (const host of Object.values(hosts)) {
  assert.doesNotMatch(host.innerHTML || '', /newsExplain|feedAsk|distill|kbSave|存知识库|讲解|提炼/);
}
const html = await read('index.html');
assert.doesNotMatch(html, /closeModelModal|model-modal|view-(inbox|kb|distill|ai|models)/);
console.log('News rendering, history fallback, source/favorite links and retired controls: passed');
