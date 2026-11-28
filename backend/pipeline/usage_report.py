# -*- coding: utf-8 -*-
"""使用量报表：把「这工具到底有没有在被用」打成一张能贴进自评卡的表。

纯只读、只打印，**绝不自动写任何 docs 文件**——自动生成的复盘等于没有复盘，
人必须自己手写结论句（见 docs/guides/项目自评打分-指南.md §5）。

当前数据源：
  usage.local.jsonl  人的手势（ADR 0015）
  data.json.sync + local_refresh.log  同步是否还活着
同步读取既有数据与日志；复盘和进度打开按真实手势统计。退役内容工具不再作为当前考核项。

第五源 `git log` 回答的是另一个问题：**注意力花在哪了**。一人项目最稀缺的
资源不是工时是注意力，所以「成本管理」这一格量元工作占比，不做人天估算。
见 docs/guides/项目管理-操作指南.md。

用法：python -m backend.pipeline.usage_report [--since YYYY-MM-DD] [--days 30] [--no-mix]
"""
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta

from backend.core.paths import ROOT      # 仓库根的单一真源，别再自己 dirname 数层数
from backend.clients import usage
COLS = [("app_use", "打开"), ("review_save", "复盘"), ("note_add", "速记"),
        ("todo_add", "代办"), ("progress_open", "进度页")]

# 元工作＝围着「项目本身」转的提交（文档/治理/搬运/换皮），对照 feat/fix 这类
# 围着「产品」转的。心法 §5 那条「连续几周动作全在工程层要警惕」的量化版。
META_TYPES = ("docs", "chore", "refactor", "style", "ci", "build", "test")
META_WARN_RATIO = 0.5
TYPE_RE = re.compile(r"^[a-z][a-z0-9-]{0,14}$")


def _load_json(p, default):
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default




def _sync_health(since):
    d = _load_json(os.path.join(ROOT, "data.json"), {})
    s = (d.get("sync") or {})
    last, hours = s.get("lastRun"), None
    if last:
        try:
            hours = (datetime.now() - datetime.strptime(last.replace(" ", "T"), "%Y-%m-%dT%H:%M:%S")).total_seconds() / 3600
        except Exception:
            pass
    runs = 0
    log = os.path.join(ROOT, "backend", "pipeline", "local_refresh.log")
    if os.path.isfile(log):
        with open(log, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                # 收尾行形如：[2026-09-20 15:03:44] ===== local refresh end (ok=True) =====
                if line.startswith("[") and "local refresh end (ok=True)" in line and line[1:11] >= since:
                    runs += 1
    return last, hours, runs


def _max_window(days_with, span=7):
    """任一 span 天窗口里「有该动作的天数」的最大值——自评卡 #4 的问法。"""
    if not days_with:
        return 0
    ds = sorted(datetime.strptime(x, "%Y-%m-%d") for x in days_with)
    best = 0
    for i, d0 in enumerate(ds):
        best = max(best, sum(1 for d in ds[i:] if (d - d0).days < span))
    return best


def classify_commits(subjects):
    """把 Conventional Commits 的标题行归到 type 上。识别不出的一律记「其它」。

    认得 `feat: x` / `feat(scope): x` / `chore(skills)!: x` 三种写法；没有冒号的
    （如最早那条 upstream 快照）不硬猜。

    type 允许字母开头 + 数字/连字符——`i18n` 这类真实用过的 type 不能因为带
    数字就被扫进「其它」（本仓 09-14 那两条就是这么丢的）。"""
    counts = defaultdict(int)
    for s in subjects:
        s = (s or "").strip()
        if not s:
            continue
        head = s.split(":", 1)[0] if ":" in s else ""
        t = re.split(r"[(!]", head, maxsplit=1)[0].strip().lower()
        counts[t if TYPE_RE.match(t) else "其它"] += 1
    return dict(counts)


def meta_ratio(counts):
    """元工作占比。区间内 0 条提交时返回 (0, 0, None)——不是 0%，是「没得算」。"""
    total = sum(counts.values())
    meta = sum(n for t, n in counts.items() if t in META_TYPES)
    return total, meta, (meta / total if total else None)


def _git_subjects(since):
    """区间内的提交标题。拿不到 git（非仓库/无 git/超时）就返回 None，不让报表挂掉。"""
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "--since=" + since, "--no-merges", "--pretty=%s"],
                             capture_output=True, text=True, timeout=10)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    return out.stdout.splitlines()


def format_mix(counts, since):
    """只打印、只提示，**不判红**——判红会变成新的假绿动力（同宪章禁 `|| true`）。"""
    total, meta, ratio = meta_ratio(counts)
    lines = ["", "### 工作构成 · %s 起（注意力花在哪）" % since, ""]
    if not total:
        return lines + ["- 区间内没有提交。", ""]
    order = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    lines.append("- 共 **%d** 条提交：" % total + " · ".join("%s %d" % (t, n) for t, n in order))
    lines.append("- 元工作（%s）占比 **%d%%** %s" % (
        "/".join(META_TYPES[:4]), round(ratio * 100),
        "⚠ 过半——周五第 4 问要写一句为什么" if ratio > META_WARN_RATIO else "✓ 未过半"))
    lines.append("")
    return lines


def metrics(since):
    """把自评卡 §5 那几条算成**数据**（不是字符串）。

    CLI 报表与工作台进度视图必须吃同一份数字——两处各算一遍就会分叉，
    而"页面数字与真源不一致"正是进度视图预注册的放弃线之一（ADR 0016）。
    """
    evs = usage.read_events(since)
    per = defaultdict(lambda: defaultdict(int))
    for e in evs:
        # 历史日志保留原件；退役事件不再参与当前指标或有交互天数。
        if e.get("ev") not in usage.EVENTS:
            continue
        per[e.get("day")][e.get("ev")] += 1

    # 有交互 = 当天有任何真实手势；report_run 是我自己跑报表，不算"在用工具"
    used_days = [d for d in per if any(k != "report_run" and v for k, v in per[d].items())]
    review_days = [d for d in per if per[d].get("review_save")]
    last, hours, runs = _sync_health(since)
    try:
        span = (datetime.now() - datetime.strptime(since, "%Y-%m-%d")).days + 1
    except Exception:
        span = 0
    return {
        "since": since,
        "spanDays": span,
        "perDay": {d: dict(v) for d, v in per.items()},
        "usedDays": len(used_days),
        "syncLast": last,
        "syncHours": hours,
        "syncRuns": runs,
        "reviewWindow": _max_window(review_days),
        "reportRuns": sum(v.get("report_run", 0) for v in per.values()),
        "progressOpens": sum(v.get("progress_open", 0) for v in per.values()),
    }


def report(since, mix=True):
    m = metrics(since)
    per = m["perDay"]

    lines = ["", "## 使用量 · %s 起" % since, "",
             "| 日期 | " + " | ".join(c[1] for c in COLS) + " |",
             "|---" * (len(COLS) + 1) + "|"]
    for day in sorted(per):
        row = per[day]
        lines.append("| %s | " % day + " | ".join(str(row.get(k, 0) or "·") for k, _ in COLS) + " |")
    if not per:
        lines.append("| （区间内没有任何手势） |" + " |" * len(COLS))

    lines += ["", "### 当前使用与同步", "",
              "- 有交互天数：**%d** 天（区间 %d 天）" % (m["usedDays"], m["spanDays"]),
              "- 同步：上次 %s · 区间内成功 **%d** 次" % (m["syncLast"] or "（无记录）", m["syncRuns"]),
              "- 复盘：任一 7 天窗口最多 **%d** 天有复盘" % m["reviewWindow"],
              ""]

    if mix:
        subjects = _git_subjects(since)
        if subjects is None:
            lines += ["", "### 工作构成 · %s 起（注意力花在哪）" % since, "",
                      "- 读不到 git 历史，本段跳过。", ""]
        else:
            lines += format_mix(classify_commits(subjects), since)

    lines += ["> 结论句要人自己写：下一个功能是 X，因为摩擦 Y 出现 N 次且过了心法 §4 三门。", ""]
    return "\n".join(lines)


def main():
    since = None
    argv = sys.argv[1:]
    if "--since" in argv:
        since = argv[argv.index("--since") + 1]
    days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 30
    since = since or (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    print(report(since, mix="--no-mix" not in argv))
    usage.track({"ev": "report_run", "cid": "cli"})   # 尺子自己也要被量
    return 0


if __name__ == "__main__":
    sys.exit(main())
