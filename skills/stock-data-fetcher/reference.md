# Stock Data Fetcher — Reference

## Spec 位置

`specs/stock-data-fetch.spec.yaml`（当前版本 1.0.0）

## 示例标的

| security_id | 名称 | A 股 | 港股 | 风格 |
|-------------|------|------|------|------|
| smic | 中芯国际 | 688981 / SH688981 | 0981 | 科技制造 |
| byd | 比亚迪 | 002594 / SZ002594 | 1211 | 新能源制造 |
| cypp | 长江电力 | 600900 / SH600900 | — | 公用事业蓝筹 |

## 数据域

| 域 | 频率 | A 股 | 港股 |
|----|------|------|------|
| company_profile | 静态 | ✓ | ✓ |
| daily_quotes | 日 | ✓ | ✓ |
| financial_statements | 季/年 | ✓ | 通常跳过 |
| financial_indicators | 年 | ✓ | 通常跳过 |
| valuation_snapshot | 日 | ✓ | 可选 |

## daily_quotes_v1 Schema

| 列名 | 类型 | 说明 |
|------|------|------|
| security_id | string | smic / byd / cypp |
| trade_date | date | 交易日 |
| open, high, low, close | float | OHLC |
| volume | float | 成交量 |
| amount | float | 成交额（A 股 CNY，港股 HKD） |
| pct_change | float | 涨跌幅 % |
| adjust_type | string | qfq / hfq / none |

## manifest 字段

`run_id`, `spec_version`, `started_at`, `finished_at`, `securities`, `domains_fetched`, `row_counts`, `errors`, `data_source`

## 环境变量

| 变量 | 用途 |
|------|------|
| STOCK_DATA_ROOT | 覆盖 `data/stocks` |
| STOCK_FETCH_SLEEP_MS | 请求间隔 ms |
| TUSHARE_TOKEN | 备用 tushare Pro |
| FMP_API_KEY | 备用 FMP 对比 |

## 港股取数注意

- 计价货币：**HKD**
- 交易时段：港股通标的与本地港股日历一致；节假日与 A 股不同
- 中芯国际 A/H 同股不同价，**不可直接混用**收盘价做对比，需分别取数
- 半导体板块波动大，技术指标参数可保持不变，但解读需结合行业特性

## 与现有代码

- 财务指标：`industry_analysis.get_company_financial_indicators_akshare`
- 批量 A 股财务：`fetch_industry_data_from_web.py` 中的公司列表模式

## CLI

```bash
python scripts/fetch_stock_data.py \
  --spec specs/stock-data-fetch.spec.yaml \
  --securities smic \
  --market HK \
  --domains daily_quotes,technical_indicators \
  --lookback-days 365
```

港股 akshare 失败时自动降级至 **tencent_finance**。

## 可视化

```bash
python scripts/plot_stock_technical.py \
  --input data/stocks/smic/technical_20250707_20260703.csv \
  --output data/stocks/smic/charts/smic_hk_technical.png
```

输出：K 线 + RSI / MACD / 布林带 / ATR 五层副图 PNG。

## Notebook

路径：`notebooks/smic_hk_technical_analysis.ipynb`（Spec: `specs/stock-technical-notebook.spec.yaml`）

```bash
# 重新生成 notebook 结构
python scripts/scaffold_technical_notebook.py

# 在 Jupyter 中打开并 Run All
jupyter notebook notebooks/smic_hk_technical_analysis.ipynb
```
