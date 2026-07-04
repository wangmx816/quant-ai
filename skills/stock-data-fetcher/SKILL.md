---
name: stock-data-fetcher
description: >-
  按 specs/stock-data-fetch.spec.yaml 规范化拉取 A 股/港股行情与财务数据，
  落盘至 data/stocks/ 并写 manifest。Use when fetching stock quotes, financial
  statements, company profiles, or when the user mentions 取数、akshare、中芯国际、
  比亚迪、长江电力、港股行情、stock-data-fetch。
---

# Stock Data Fetcher

## 快速开始

1. 读取 Spec：`specs/stock-data-fetch.spec.yaml`
2. 确定市场与标的（A 股默认 `is_primary: true`；港股需显式指定 `market: HK`）
3. 按 workflow 顺序取数 → 落盘 → 写 manifest → 验收

Spec 是唯一真相来源；本技能只描述执行要点，细节见 [reference.md](reference.md)。

## 工作流清单

```
- [ ] 1. 加载 Spec，确认 spec.version
- [ ] 2. 预检：akshare、pandas、网络
- [ ] 3. 解析 securities（filter: is_primary / market / security id）
- [ ] 4. company_profile
- [ ] 5. daily_quotes（记录 start/end、adjust 类型）
- [ ] 6. financial_statements（三大报表，A 股）
- [ ] 7. financial_indicators（复用 industry_analysis）
- [ ] 8. 落盘至 data/stocks/{security_id}/
- [ ] 9. 写 _manifest/{run_id}.json
- [ ] 10. post_fetch 校验
```

## 市场选择

| 场景 | 操作 |
|------|------|
| A 股（默认） | `filter.is_primary: true`，用 `akshare_symbol`（如 SH688981） |
| 港股 | 指定 `listings.market: HK`，代码如中芯国际 `0981` |
| 仅行情/技术指标 | 至少拉 `daily_quotes`；财务域可跳过 |

**中芯国际港股示例**：`security_id: smic`，`symbol: "0981"`，`market: HK`，`currency: HKD`。

## 数据源

- **主源**：akshare（与 `industry_analysis.py` 一致）
- **备选**：yfinance（A 股有限）、东方财富 Web API
- **限速**：每次请求间隔 ≥ 500ms；失败重试 3 次（2s / 5s / 10s）

### 常用 akshare 映射

| 数据域 | A 股 | 港股 |
|--------|------|------|
| 日行情 | `stock_zh_a_hist` | `stock_hk_hist` |
| 公司信息 | `stock_individual_info_em` | `stock_hk_company_profile_em` 等 |
| 资产负债表 | `stock_balance_sheet_by_report_em` | 通常不适用，跳过 |
| 财务指标 | `industry_analysis.get_company_financial_indicators_akshare` | 跳过或换数据源 |

港股接口名随 akshare 版本可能变化；执行前用 `help(ak)` 或官方文档核对。

## 落盘规范

根目录：`data/stocks/`（可用环境变量 `STOCK_DATA_ROOT` 覆盖）

```
data/stocks/
├── smic/
│   ├── profile.csv
│   ├── daily_quotes_{start}_{end}.csv
│   ├── indicators_{year}.csv          # A 股财务
│   ├── technical_{start}_{end}.csv    # 技术指标（若已计算）
│   └── raw/*.parquet
└── _manifest/{run_id}.json
```

- CSV：`utf-8-sig`
- 原始宽表：`parquet`
- 每次运行必须写 manifest（含 row_counts、errors、data_source）

## 财务指标派生

A 股财务指标优先复用现有模块，勿重写：

```python
from industry_analysis import get_company_financial_indicators_akshare
data = get_company_financial_indicators_akshare("688981", year=2024)
```

## 技术指标（仅行情场景）

用户要求 RSI、MACD、布林带、ATR 等技术分析时：

1. 先完成 `daily_quotes` 取数（OHLCV 齐全）
2. 指标含义与默认参数见 [technical-indicators.md](technical-indicators.md)
3. **未明确要求前不要实现计算脚本**；说明指标含义即可

默认参数（行业惯例）：RSI(14)、MACD(12,26,9)、布林带(20,2)、ATR(14)。

## 验收

**预检**：依赖已安装、symbol 格式合法、网络可用

**后检**：
- `daily_quotes` 行数 ≥ 200（或 lookback 实际交易日数）
- `trade_date` 无重复
- 收盘价与数据源 spot check（可选）

失败时写 partial manifest，记录 errors，不静默丢弃部分结果。

## 扩展 Spec

新增标的或数据域时，**只改** `specs/stock-data-fetch.spec.yaml`，再按本工作流执行。不要在技能里硬编码标的列表。

## 参考

- [reference.md](reference.md) — Spec 摘要、Schema、环境变量
- [technical-indicators.md](technical-indicators.md) — RSI / MACD / 布林带 / ATR
- 项目 Spec：`specs/stock-data-fetch.spec.yaml`
