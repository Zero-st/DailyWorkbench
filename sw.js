// 个人工作台 Service Worker - 离线可开、可安装到主屏幕
const CACHE = "workbench-92bea509";
const FILES = [
  "./index.html",
  "./css/styles.css?v=5780a20b",
  "./js/app.js?v=4c45da18",
  "./js/core/util.js",
  "./js/core/feeds.js",
  "./js/core/state.js",
  "./js/core/usage.js",
  "./js/core/net.js",
  "./js/views/info.js",
  "./js/views/dash.js",
  "./js/views/progress.js",
  "./js/views/projects.js",
  "./js/features/infosearch.js",
  "./js/features/favs.js",
  "./js/features/notes.js",
  "./js/features/todos.js",
  "./manifest.json",
  "./icons/icon.svg",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/icon-maskable-512.png"
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches
      .open(CACHE)
      .then((c) => c.addAll(FILES))
      .then(() => self.skipWaiting())
  );
});
// 保留最近成功的资讯数据；旧版本资产全部移除，新版本使用 install 已完成的预缓存。
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.match("data.json")
      .then((data) => caches.open(CACHE).then((c) => data ? c.put("data.json", data) : undefined))
      .then(() => caches.keys())
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  // /api/* 网络唯一：不缓存接口响应，离线返回 503
  if (url.pathname.startsWith("/api/")) {
    e.respondWith(fetch(e.request).catch(() => new Response('{"error":"offline"}', { status: 503, headers: { "Content-Type": "application/json" } })));
    return;
  }
  // data.json：网络优先，离线时回退最近一次成功缓存（断网也能看上次数据）
  if (url.pathname.endsWith("data.json")) {
    e.respondWith(
      fetch(e.request)
        .then(function (resp) {
          if (resp && resp.ok) {
            var copy = resp.clone();
            caches.open(CACHE).then(function (c) { c.put("data.json", copy); });
          }
          return resp;
        })
        .catch(function () { return caches.match("data.json"); })
    );
    return;
  }
  // 其余资源：网络优先（保证每次拿到最新），离线 fallback 缓存
  e.respondWith(
    fetch(e.request)
      .then((resp) => {
        if (resp.ok) {
          const copy = resp.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy));
        }
        return resp;
      })
      .catch(() =>
        caches.match(e.request).then((cached) =>
          cached || (e.request.mode === "navigate" ? caches.match("./index.html") : null)
        )
      )
  );
});
