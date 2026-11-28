# -*- coding: utf-8 -*-
"""本地工作台服务器：静态文件 + JSON API（路线 A 纯本地方案）。

用法：
    python server.py [端口]     # 默认 8080
    浏览器打开 http://localhost:8080

为什么不用 python -m http.server：
  纯静态服务无法执行脚本，页面上的「同步数据」按钮会退化成重读旧文件。
  本服务在静态能力之外提供 POST /api/refresh —— 后台运行 local_refresh.py，
  点按钮即可真正重抓资讯并重建 data.json。
仅监听 127.0.0.1，不暴露到局域网。

分层（高内聚，2026-08 重构）：
  server.py       —— 仅 HTTP 路由 + 请求/响应；用路由表分派，不再一长串 if
  wb_config       —— 环境绑定配置解析
"""
import json
import os
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote, parse_qs

from backend.core import config as wb_config
from backend.core.paths import ROOT
from backend.clients import usage
from backend.clients import progress
from backend.clients import projects

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

_lock = threading.Lock()
_running = {"on": False}


def _do_refresh():
    """后台执行 local_refresh.py；已在跑则返回 running=True 让前端提示用户。"""
    with _lock:
        if _running["on"]:
            _running["queued_yes"] = True  # 仅作提示标志，不影响主流程
            return "running"
        _running["on"] = True
    state = "started"
    try:
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        subprocess.run(
            [PY, "-m", "backend.pipeline.local_refresh"],
            cwd=ROOT, env=env, timeout=600,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        sys.stderr.write("[refresh] %s\n" % e)
        state = "error: %s" % e
    finally:
        _running["on"] = False
    return state




class Handler(SimpleHTTPRequestHandler):
    # 路由表：路径 -> 处理方法名（替代原先一长串 if path==）
    GET_ROUTES = {
        "/api/progress": "_get_progress",
        "/api/projects": "_get_projects",
        "/api/daily-plan": "_get_daily_plan",
    }
    POST_ROUTES = {
        "/api/refresh": "_post_refresh",
        "/api/info/search": "_post_info_search",
        "/api/usage": "_post_usage",
        "/api/progress/deviation": "_post_progress_deviation",
        "/api/progress/risk": "_post_progress_risk",
    }

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def end_headers(self):
        # data.json 永不缓存：前端 30s 轮询才能拿到新数据
        path = urlparse(self.path).path
        if path.endswith("data.json"):
            self.send_header("Cache-Control", "no-store, max-age=0")
        # ESM children use stable URLs. Revalidate HTTP cache; explicit SW
        # CacheStorage remains available as the offline fallback.
        elif path == "/" or path.endswith((".js", ".css", ".html")):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    # ---------- 响应/请求小工具 ----------
    def _json(self, status, obj):
        self._raw(status, json.dumps(obj).encode("utf-8"))

    def _raw(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw else {}

    # ---------- 路由分派 ----------
    def send_head(self):
        # Local configuration and generated progress are served only through the
        # constrained APIs. This also covers HEAD and percent-encoded filenames.
        name = os.path.basename(unquote(urlparse(self.path).path).replace("\\", "/")).lower()
        if (name.endswith((".local.json", ".local.json.lock"))
                or (name.startswith(".project-progress-") and name.endswith(".tmp"))):
            self.send_error(403, "Private local file")
            return None
        return super().send_head()

    def do_GET(self):
        fn = self.GET_ROUTES.get(self.path.split("?")[0])
        if fn:
            getattr(self, fn)()
            return
        super().do_GET()  # 其余静态文件交给父类

    def do_POST(self):
        fn = self.POST_ROUTES.get(self.path.split("?")[0])
        if fn:
            getattr(self, fn)()
            return
        self.send_error(404)

    # ---------- GET 端点 ----------
    def _private_progress_json(self, status, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _get_local_progress(self, reader):
        try:
            host = urlparse("http://" + self.headers.get("Host", ""))
            allowed = (host.hostname in ("127.0.0.1", "localhost")
                       and (host.port or 80) == self.server.server_port
                       and not host.username and not host.password)
            origin_text = self.headers.get("Origin")
            if origin_text:
                origin = urlparse(origin_text)
                allowed = (allowed and origin.scheme == "http" and origin.hostname == host.hostname
                           and (origin.port or 80) == self.server.server_port
                           and not origin.username and not origin.password and not origin.path
                           and not origin.query and not origin.fragment)
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                allowed = False
        except ValueError:
            allowed = False
        if not allowed:
            self._private_progress_json(403, {"ok": False, "error": "forbidden origin or host"})
            return
        if urlparse(self.path).query:
            self._private_progress_json(400, {"ok": False, "error": "query parameters are not supported"})
            return
        try:
            self._private_progress_json(200, reader())
        except Exception:
            self._private_progress_json(500, {"ok": False, "error": "progress read failed"})

    def _get_projects(self):
        self._get_local_progress(projects.get_projects)

    def _get_daily_plan(self):
        self._get_local_progress(projects.get_daily_plan)






    # ---------- POST 端点 ----------



    # ---------- 既有进度写端点来源校验 ----------
    def _origin_ok(self):
        """写端点来源校验。

        现后端对 JSON 响应统一放 ACAO:*，若不校验来源，任意网页都能用简单请求
        （text/plain，无预检）写本地 API。放行：无 Origin(curl/本地脚本)、
        本机工作台自身。其余 403。
        本机工作台同源请求无需 OPTIONS 分支。
        """
        origin = self.headers.get("Origin")
        if not origin:
            return True  # curl / 本地脚本 / 同源无 Origin 的请求
        try:
            u = urlparse(origin)
        except Exception:
            return False
        return u.scheme in ("http", "https") and u.hostname in ("127.0.0.1", "localhost")

    def _guard_origin(self):
        """校验失败时回 403 并返回 True（调用方据此提前 return）。"""
        if self._origin_ok():
            return False
        self._json(403, {"ok": False, "error": "forbidden origin"})
        return True



    def _post_progress_deviation(self):
        """§⑤ 偏离记录追加一行。**页面唯一被允许的两种写之一**（另一个是风险状态）。

        刻意**不开** §②③ 的勾选：指南 §3 要求勾 `[x]` 前过 DoD 四款，一键勾选会
        把它架空，而"计划宣称完成、无人逐条对过"正是这套机制要治的病（ADR 0016）。
        """
        if self._guard_origin():
            return
        try:
            b = self._body() or {}
            res = progress.add_deviation(b.get("what"), b.get("why"), b.get("hash"))
            self._json(200 if res.get("ok") else (409 if res.get("error") == "stale" else 400), res)
        except Exception as e:
            sys.stderr.write("[progress-deviation] %s\n" % e)
            self._json(500, {"ok": False, "error": "internal error"})

    def _post_progress_risk(self):
        """§④ 风险登记册改一格状态（白名单内）。"""
        if self._guard_origin():
            return
        try:
            b = self._body() or {}
            res = progress.set_risk_status(b.get("id"), b.get("status"), b.get("hash"))
            self._json(200 if res.get("ok") else (409 if res.get("error") == "stale" else 400), res)
        except Exception as e:
            sys.stderr.write("[progress-risk] %s\n" % e)
            self._json(500, {"ok": False, "error": "internal error"})

    def _get_progress(self):
        """项目进度：计划两层 + 完成度三层 + 放弃线现状。**只读，零写入。**

        使用量那几个数刻意复用 pipeline 的 usage_report.metrics()，不在这里重算——
        页面与 CLI 报表两处各算一遍就会分叉，而"页面数字与真源不一致"正是本视图
        预注册的放弃线之一（ADR 0016）。
        """
        try:
            q = parse_qs(urlparse(self.path).query)
            days = int((q.get("days") or ["30"])[0])
        except Exception:
            days = 30
        try:
            from datetime import datetime as _dt, timedelta as _td
            from backend.pipeline import usage_report
            since = (_dt.now() - _td(days=max(days, 1))).strftime("%Y-%m-%d")
            snap = progress.snapshot()
            snap["hash"] = progress.board_hash()
            try:
                snap["usage"] = usage_report.metrics(since)
                subs = usage_report._git_subjects(since)
                if subs is not None:
                    counts = usage_report.classify_commits(subs)
                    total, meta, ratio = usage_report.meta_ratio(counts)
                    snap["mix"] = {"counts": counts, "total": total, "meta": meta,
                                   "ratio": ratio, "warn": bool(ratio and ratio > usage_report.META_WARN_RATIO)}
            except Exception as e:
                # 埋点/ git 拿不到不该拖垮整页——计划与门禁仍然可读
                sys.stderr.write("[progress] usage part failed: %s\n" % e)
                snap["usage"], snap["mix"] = None, None
            self._json(200, {"ok": True, **snap})
        except Exception as e:
            sys.stderr.write("[progress] %s\n" % e)
            self._json(500, {"ok": False, "error": "internal error"})


    def _post_usage(self):
        # 使用量埋点（ADR 0015）。必须过 _guard_origin：否则任意网页都能往日志灌数，
        # 那样这份数据就不能用来回答「我到底有没有在用」了。
        if self._guard_origin():
            return
        try:
            res = usage.track(self._body())
            self._json(200 if res.get("ok") else 400, res)
        except Exception as e:
            sys.stderr.write("[usage] %s\n" % e)
            self._json(500, {"ok": False, "error": "internal error"})



    def _post_refresh(self):
        # 后台线程启动刷新，最多等 200ms 看是否秒返回「已在跑」
        container = {"r": None}

        def runner():
            container["r"] = _do_refresh()

        t = threading.Thread(target=runner, daemon=True)
        t.start()
        t.join(timeout=0.2)
        result = {"ok": True, "msg": "refresh started"}
        if container["r"] == "running":
            result["running"] = True
            result["msg"] = "已有任务在跑，本轮跳过"
        self._json(200, result)

    def _post_info_search(self):
        """资讯语义检索：embed(查询) -> Zilliz 近邻搜索 -> 返回排序卡片。

        Zilliz token / embedding key 只在后端（wb_config），绝不下放浏览器（安全边界）。
        未配置 -> {configured:false}，前端据此隐藏语义搜索、只留客户端关键词/标签筛选。见 ADR 0011。
        """
        try:
            from backend.clients import llm
            from backend.clients import zilliz
            body = self._body()
            q = (body.get("q") or "").strip()
            base_e, model_e, key_e, _dim = wb_config.enrich_embedding()
            if not (base_e and model_e and key_e and zilliz.configured()):
                self._json(200, {"configured": False, "results": []})
                return
            if not q:
                self._json(200, {"configured": True, "results": [], "q": q})
                return
            try:  # 非数字 topk 不该落 500，兜底默认 20（见 code-review F5）
                topk = int(body.get("topk") or 20)
            except (TypeError, ValueError):
                topk = 20
            vecs = llm.embed(base_e, model_e, key_e, [q])
            if not vecs or not vecs[0]:
                self._json(200, {"configured": True, "results": [], "q": q, "error": "embed failed"})
                return
            ok, hits = zilliz.search(vecs[0], topk=max(1, min(topk, 50)))
            if not ok:
                self._json(200, {"configured": True, "results": [], "q": q, "error": str(hits)[:200]})
                return
            self._json(200, {"configured": True, "results": hits, "q": q})
        except Exception as e:
            sys.stderr.write("[info-search] %s\n" % e)
            self._json(500, {"configured": True, "results": [], "error": "internal error"})


    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("Workbench: http://localhost:%d  (Ctrl+C stop)" % port)
    print("POST /api/refresh -> local_refresh.py")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
