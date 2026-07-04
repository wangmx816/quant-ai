# 股票技术指标交互分析工具 — 产品设计文档

| 项目 | 内容 |
|------|------|
| 产品代号 | Stock Technical Analyzer (STA) |
| 版本 | v0.1 设计稿 |
| 日期 | 2026-07-04 |
| 状态 | 规划阶段，未开发 |
| 关联 Spec | `specs/stock-data-fetch.spec.yaml`、`specs/stock-technical-notebook.spec.yaml` |

---

## 1. 产品概述

### 1.1 背景

当前仓库已具备：

- 规范化取数流水线（`stock-data-fetcher` 技能 + Spec）
- Python 指标计算模块（`scripts/stock_fetch/indicators.py`）
- Notebook 分步展示（`notebooks/smic_hk_technical_analysis.ipynb`）
- 静态 PNG 图表（`plot_stock_technical.py`）

上述能力偏**批处理 / 研究**，缺少**交互式、可参数调节、可即时重算**的轻量工具。本产品旨在填补这一 gap。

### 1.2 产品定位

**单页 HTML 交互工具**（Phase 1 可纯前端 + 预置/拉取数据；Phase 2 可接 Python API），面向：

- 自己快速切换标的、调参、看指标变化
- 向他人演示「参数如何影响指标形态」
- 与 Notebook 互补：Notebook 讲过程，HTML 讲交互

### 1.3 核心价值

| 用户诉求 | 产品能力 |
|----------|----------|
| 换股票看指标 | 标的下拉 / 搜索，A 股 + 港股 |
| 调 RSI 周期等参数 | 每指标独立参数面板，改完即重算 |
| 对比感受 | K 线 + 四指标联动副图 |
| 可复现 | 参数写入 URL / 导出 JSON |

### 1.4 非目标（Phase 1 不做）

- 实盘交易、下单、预警推送
- 用户账号与云端保存（可 Phase 2）
- 分钟级 /  tick 级行情
- 超过四种指标的可插拔指标商店

---

## 2. 用户与场景

### 2.1 目标用户

| 角色 | 典型场景 |
|------|----------|
| 个人研究者 | 看中芯国际港股 RSI(14) vs RSI(21) 的差异 |
| 内部分享 | 演示 MACD 参数对金叉位置的影响 |
| 开发/数据同事 | 验证 pipeline 计算与 UI 结果一致 |

### 2.2 核心用户故事

1. **作为用户**，我选择「中芯国际 · 港股 0981」，加载近一年日 K，看到默认 RSI/MACD/布林带/ATR 图表。
2. **作为用户**，我将 RSI 周期从 14 改为 21，点击「重算」，RSI 副图即时更新，摘要区显示最新数值。
3. **作为用户**，我切换至「比亚迪 · A 股 002594」，参数面板保持上次设置或恢复默认（可配置）。
4. **作为用户**，我导出当前参数与结果 CSV，便于与 Notebook 对照。

---

## 3. 功能范围

### 3.1 功能清单（MoSCoW）

| 优先级 | 功能 | 说明 |
|--------|------|------|
| **Must** | 标的选择 | 从 Spec 标的池选择，含市场标识 |
| **Must** | 日 K 加载 | OHLCV，支持缓存 CSV 或 API 拉取 |
| **Must** | 四指标计算 | RSI、MACD、布林带、ATR |
| **Must** | 参数调节 + 重算 | 各指标独立参数，手动或防抖自动重算 |
| **Must** | 五层图表 | K 线 + 四副图，共享时间轴 |
| **Should** | 参数预设 | 默认 / 保守 / 激进 三套 |
| **Should** | 最新指标摘要卡 | 数值 + 规则化文字提示 |
| **Should** | 导出 PNG / CSV | 与现有落盘格式兼容 |
| **Could** | URL 分享参数 | query string 编码 security + params |
| **Could** | 与 pipeline CSV  diff | 开发模式校验一致性 |
| **Won't** | 多标的同屏对比 | 留 Phase 2 |

### 3.2 指标与可调参数

| 指标 | 参数 | 类型 | 默认值 | 合法范围 |
|------|------|------|--------|----------|
| RSI | period | int | 14 | 2–100 |
| MACD | fast | int | 12 | 2–50 |
| MACD | slow | int | 26 | 5–100 |
| MACD | signal | int | 9 | 2–50 |
| 布林带 | period | int | 20 | 5–100 |
| 布林带 | std_dev | float | 2.0 | 0.5–4.0 |
| ATR | period | int | 14 | 2–100 |

**约束**：MACD `fast < slow`；所有 period ≤ 数据条数 − 1。

### 3.3 标的与数据源

继承 `stock-data-fetch.spec.yaml` 标的池，Phase 1 建议：

| security_id | 名称 | 默认市场 | 代码 |
|-------------|------|----------|------|
| smic | 中芯国际 | HK | 0981 |
| byd | 比亚迪 | A | 002594 |
| cypp | 长江电力 | A | 600900 |

数据源策略与现有 pipeline 一致：**akshare 优先 → 港股腾讯 fallback → 本地 CSV 兜底**。

---

## 4. 信息架构

```
┌─────────────────────────────────────────────────────────────┐
│  顶栏：产品名 · 当前标的 · 数据区间 · [重算] [导出] [重置]    │
├──────────────┬──────────────────────────────────────────────┤
│  左侧控制区   │  主图表区（五层）                              │
│  · 标的选择   │  · K 线                                      │
│  · 市场/复权  │  · RSI                                       │
│  · 日期范围   │  · MACD                                      │
│  · 指标参数   │  · 布林带                                     │
│    - RSI     │  · ATR                                       │
│    - MACD    │                                              │
│    - BB      │                                              │
│    - ATR     │                                              │
├──────────────┴──────────────────────────────────────────────┤
│  底栏：最新指标摘要 · 数据源 · 计算耗时 · 免责声明            │
└─────────────────────────────────────────────────────────────┘
```

---

## 5. 交互设计

### 5.1 主流程

```mermaid
flowchart LR
    A[选择标的] --> B[加载 OHLCV]
    B --> C[默认参数计算]
    C --> D[渲染五层图]
    D --> E{用户调参?}
    E -->|是| F[点击重算 / 防抖自动]
    F --> G[前端或 API 计算]
    G --> D
    E -->|否| H[导出 / 切换标的]
    H --> A
```

### 5.2 重算策略

| 模式 | 行为 | 推荐 |
|------|------|------|
| 手动重算 | 改参后不计算，点「重算」按钮 | Phase 1 默认 |
| 防抖自动 | 停止输入 500ms 后自动重算 | Phase 1 可选开关 |
| 切换标的 | 询问是否保留参数 | 默认保留 |

### 5.3 状态与反馈

- **加载中**：图表区 skeleton + 顶栏 spinner
- **数据不足**：如 period > 可用 K 线数，参数输入框红框 + 提示
- **计算完成**：底栏更新「最后重算时间」与摘要卡
- **错误**：toast 提示（网络失败、无数据等）

### 5.4 图表交互（Should）

- 五层图 **共享 X 轴缩放/平移**（brush 或 drag）
- Hover 十字线联动，显示同一交易日 OHLC + 四指标值
- 红涨绿跌（A 股/港股习惯），与 `plot_stock_technical.py` 一致

---

## 6. 技术方案（规划，非实施）

### 6.1 架构选项

| 方案 | 描述 | 优点 | 缺点 |
|------|------|------|------|
| **A. 纯静态 HTML + JS** | 指标在 JS 实现，数据预置 JSON/CSV | 零后端、易部署 | 需重写指标逻辑；在线取数受 CORS 限制 |
| **B. HTML + Python API**（推荐） | FastAPI/Flask 复用 `stock_fetch` | 计算与 pipeline 100% 一致 | 需本地起服务 |
| **C. Streamlit / Dash** | 快速原型 | 开发快 | 定制 UI 弱，不像「HTML 工具」 |

**推荐路径**：Phase 1 用 **方案 B** 的 UI 稿 + mock 数据做界面验证；Phase 1 交付 **静态 HTML 原型 + API 契约**；Phase 2 联调 API。

### 6.2 API 契约（草案）

```
GET  /api/securities              → 标的列表
GET  /api/quotes?security_id&market&start&end&adjust
POST /api/indicators              → body: { quotes, params }
GET  /api/indicators/presets      → 参数预设
POST /api/export/png              → 返回图表 PNG
```

计算逻辑**必须**调用 `scripts/stock_fetch/indicators.py`，禁止前端单独维护公式副本（或 JS 实现需与 Python  golden test 对齐）。

### 6.3 前端技术选型（建议）

| 层级 | 选型 | 理由 |
|------|------|------|
| 结构 | 原生 HTML + 少量 Vue/React 或 Alpine | 轻量、易嵌入 |
| 样式 | CSS Variables + 深色/浅色主题 | 与现有图表配色统一 |
| 图表 | Lightweight Charts 或 ECharts | K 线 + 多 pane 成熟 |
| 构建 | 可选 Vite 单页 | 后期扩展 |

### 6.4 目录规划（未来开发）

```
web/stock-technical-analyzer/
├── index.html
├── css/
├── js/
│   ├── app.js
│   ├── charts.js
│   └── api-client.js
├── mock/                    # 原型阶段静态数据
└── README.md

api/                         # Phase 2
└── stock_analyzer_server.py
```

---

## 7. 视觉与界面规范

### 7.1 布局

- **桌面优先**：左侧栏固定宽 320px，右侧图表自适应
- **最小宽度**：1280px；小于 1024px 时左侧栏可折叠为抽屉

### 7.2 色彩（与现有 pipeline 对齐）

| 用途 | 色值 |
|------|------|
| 上涨 K 线 | `#e53935` |
| 下跌 K 线 | `#00897b` |
| 主色 / 强调 | `#3949ab` |
| 背景 | `#f5f7fa`（浅） / `#1a1d23`（深，可选） |
| 卡片 | `#ffffff` + 轻阴影 |
| 边框 | `#e0e4ea` |

### 7.3 组件

- **标的选择器**：下拉 + 搜索，展示「名称 · 代码 · 市场」
- **参数卡片**：每指标一张，含折叠说明、输入框、恢复默认
- **摘要卡**：最新交易日 4 指标数值 + 一行解读
- **主按钮**：「重算」主色；「重置参数」次要线框

### 7.4 界面参考

静态可交互原型（仅 UI，计算为 mock）：

**`docs/stock-technical-analyzer/mockup.html`**

在浏览器中直接打开即可预览布局与控件。

---

## 8. 数据模型

### 8.1 前端状态（Store）

```typescript
interface AppState {
  security: { id: string; market: "A" | "HK"; symbol: string; name_zh: string };
  dateRange: { start: string; end: string };
  adjust: "qfq" | "hfq" | "none";
  params: {
    rsi: { period: number };
    macd: { fast: number; slow: number; signal: number };
    bollinger: { period: number; std_dev: number };
    atr: { period: number };
  };
  quotes: OHLCVRow[];
  technical: TechnicalRow[];
  meta: { data_source: string; last_calc_at: string };
}
```

### 8.2 与现有 CSV 对齐

输出列与 `technical_*.csv` 一致，便于导出后与 Notebook / pipeline 对比。

---

## 9. 验收标准（开发阶段使用）

| ID | 标准 |
|----|------|
| AC-1 | 切换三只 Spec 标的均可加载并出图 |
| AC-2 | 修改任一参数并重算后，RSI/MACD/BB/ATR 副图变化可见 |
| AC-3 | 默认参数下结果与 `technical_*.csv` 数值一致（误差 < 1e-6） |
| AC-4 | MACD fast ≥ slow 时阻止重算并提示 |
| AC-5 | 导出 PNG 布局与 `plot_stock_technical.py` 五层结构一致 |
| AC-6 | 页面含免责声明，无「投资建议」导向文案 |

---

## 10. 里程碑

| 阶段 | 交付物 | 工期估算 |
|------|--------|----------|
| **M0 设计** | 本文档 + mockup.html | ✅ 当前 |
| **M1 原型** | 静态 UI + mock 数据联动 | 3–5 天 |
| **M2 API** | FastAPI 封装 indicators + quotes | 3–5 天 |
| **M3 联调** | 真实取数、重算、导出 | 5–7 天 |
| **M4  polish** | 主题、URL 分享、校验模式 | 可选 |

---

## 11. 风险与对策

| 风险 | 对策 |
|------|------|
| 东方财富 / akshare 不可用 | 与 pipeline 相同 fallback；优先读本地 CSV |
| 前后端指标不一致 | 仅 Python 计算，或 golden test 对齐 |
| 参数组合导致 NaN 过多 | 预热期灰色显示；摘要仅取 last valid |
| CORS 限制纯前端取数 | Phase 1 走 API 或静态 mock |

---

## 12. 附录

### 12.1 参考文件

- `specs/stock-data-fetch.spec.yaml`
- `specs/stock-technical-notebook.spec.yaml`
- `scripts/stock_fetch/indicators.py`
- `scripts/plot_stock_technical.py`
- `.cursor/skills/stock-data-fetcher/technical-indicators.md`

### 12.2 参数预设（建议）

| 预设名 | RSI | MACD | BB | ATR |
|--------|-----|------|----|-----|
| 默认 | 14 | 12/26/9 | 20/2 | 14 |
| 短周期 | 7 | 6/13/5 | 10/1.5 | 7 |
| 长周期 | 21 | 19/39/9 | 30/2.5 | 21 |

---

**文档维护**：开发启动前需 Review 本 PRD；API 定稿后补充 OpenAPI 片段至 `specs/stock-technical-analyzer.api.yaml`（待建）。
