# 图解 · Codex 多项目进度

性质：与首版实现对齐的功能切片；契约见 [设计](../Codex多项目进度-设计.md)，操作见 [指南](../../guides/Codex项目进度-指南.md)。
验证与限制见 `.claude/plan/codex-project-progress.md`；图中的 Codex 是执行收尾协议的助手，不是后台聊天监听服务。

## 架构切片：在哪

从 [运行时总图](../运行时架构-数据流.md) 切出浏览器与本机后端，新增边只触及项目原记录、生成快照与每日计划。

```mermaid
flowchart LR
  classDef new fill:#dbeafe,stroke:#2563eb,stroke-width:2px
  U[用户浏览器] --> F[projects.js 今日与项目总览及项目Tab]:::new
  F -->|GET 两个只读接口| B[server.py 本机后端]
  F -->|手势复制 不启动执行| X[接续指令与原项目内位置]:::new
  B --> R[projects.py 格式与来源校验]:::new
  R --> S[各项目Markdown或JSON原记录与快照]:::new
  R --> P[工作台每日草案与确认计划]:::new
  C[Codex 收尾与每日规划]:::new --> L[project_progress CLI]:::new
  C -->|按项目规则维护| S
  L -->|原子写 锁与版本检查| S
  L -->|用户确认后保存| P
```

## 实现原理：谁先做什么

```mermaid
sequenceDiagram
  participant U as 用户
  participant C as Codex与本地CLI
  participant S as 原记录与快照
  participant B as 工作台后端
  participant F as 浏览器
  C->>S: 原记录更新后校验并原子保存快照
  U->>C: 安排今天
  C->>S: 读取快照与原文
  C-->>U: 按目标 期限 阻塞 时间建议
  C->>S: 保存草案
  U->>C: 明确确认
  C->>S: 校验日期 来源 版本 保存确认计划
  F->>B: GET /api/projects 与 /api/daily-plan
  B->>S: 只读文件 核对哈希
  B-->>F: 项目 计划 日期 同步状态
  Note over F: 后端断开时显示最后缓存与获取时间
  U->>F: 选择项目Tab
  F-->>U: 本项目行动 阻塞 交付与来源
  U->>F: 复制接续指令或原记录位置
  F-->>U: 写入剪贴板 失败可手动复制
```

## 业务流程：失败时怎么走

```mermaid
flowchart TD
  A[Codex 实质工作收尾] --> B[更新项目原记录]
  B --> C[inspect 取得来源与目标版本]
  C --> D[整理带来源的快照输入]
  D --> E{来源和目标版本仍一致?}
  E -- 否 --> F[拒绝保存 重新读原件]
  E -- 是 --> G[原子保存本地快照]
  G --> H[总览与独立项目Tab只读展示]
  H --> T[选择项目 展开行动与来源]
  T --> Q[手势复制 接续到原项目]
  H --> I{来源哈希一致?}
  I -- 否 --> J[待同步及具体原因]
  I -- 是 --> K[可用于每日规划]
  K --> L[Codex 询问缺失目标与时间 提议排序]
  L --> M[保存草案]
  M --> N{用户明确确认?}
  N -- 否 --> O[保留草案及旧确认计划]
  N -- 是 --> P[复核版本和当天日期后保存确认计划]
```

## 实测边界

- 浏览器只读；每日确认只由本地 CLI 执行，是否获得用户授权由共享指南约束。
- 原文哈希和目标版本保护时效与并发，不能证明摘要语义正确或用户已验收。
- 无 Git 项目也可接入；原记录已交付但未验收时，快照保持 delivered。
- 后端不可用时浏览器展示最后缓存与获取时间；旧日计划保留日期并提示重排。
- 现接三个项目；小红书原进度JSON仍作真源，首四个实际使用日与真实视频交付待验证。
