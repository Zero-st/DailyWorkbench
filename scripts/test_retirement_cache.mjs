// Exercise the real worker lifecycle: keep data, replace assets, preserve offline reads.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';

const source = await readFile(new URL('../sw.js', import.meta.url), 'utf8');
const stores = new Map([['workbench-before-retirement', new Map([
  ['data.json', new Response('{"generatedAt":"previous-success"}')],
  ['./js/model-manager.js', new Response('retired asset')]
])]]);
const handlers = {};
let claimed = false;
const caches = {
  keys: async () => [...stores.keys()],
  delete: async name => stores.delete(name),
  match: async key => {
    for (const store of stores.values()) if (store.has(key)) return store.get(key).clone();
  },
  open: async name => {
    if (!stores.has(name)) stores.set(name, new Map());
    const store = stores.get(name);
    return {
      addAll: async files => { for (const file of files) store.set(file, new Response('current asset')); },
      put: async (key, response) => { store.set(key, response.clone()); }
    };
  }
};
vm.runInNewContext(source, {
  caches, URL, Response, fetch: async () => { throw new Error('offline'); },
  self: { addEventListener: (name, fn) => { handlers[name] = fn; },
    skipWaiting: async () => {}, clients: { claim: async () => { claimed = true; } } }
});
for (const event of ['install', 'activate']) {
  let pending;
  handlers[event]({ waitUntil: promise => { pending = promise; } });
  await pending;
}
assert.equal(stores.size, 1);
assert.equal(claimed, true);
assert.equal(await caches.match('./js/model-manager.js'), undefined);
assert.match(await (await caches.match('data.json')).text(), /previous-success/);
let response;
handlers.fetch({ request: { method: 'GET', url: 'http://127.0.0.1/data.json' },
  respondWith: promise => { response = promise; } });
assert.match(await (await response).text(), /previous-success/);
handlers.fetch({ request: { method: 'GET', url: 'http://127.0.0.1/api/projects' },
  respondWith: promise => { response = promise; } });
assert.equal((await response).status, 503);
console.log('worker retirement: old assets removed, last data retained, offline reads explicit');
