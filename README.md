# AI Quant Lab

股票数据规范化取数、技术指标计算与可视化实验项目。

基于 Spec 驱动的工作流，支持 A 股 / 港股日行情，计算 **RSI、MACD、布林带、ATR** 四项指标，并提供 CLI、Notebook 与 HTML 产品设计稿。

## 目录结构

```
ai-quant-lab/
├── specs/                  # 取数 & Notebook Spec（唯一真相来源）
├── scripts/                # CLI 与计算模块
│   └── stock_fetch/        # 取数、指标、流水线
├── notebooks/              # Jupyter 分步展示
├── docs/                   # 产品设计文档
├── web/                    # HTML 界面参考稿
├── skills/                 # Cursor Agent 技能
├── data/stocks/            # 样例数据与 manifest
└── requirements.txt
```

## 快速开始

```bash
cd ai-quant-lab
pip install -r requirements.txt

# 拉取中芯国际港股行情 + 四指标
python scripts/fetch_stock_data.py --securities smic --market HK

# 生成五层技术分析图
python scripts/plot_stock_technical.py \
  --input data/stocks/smic/technical_20250707_20260703.csv \
  --output data/stocks/smic/charts/smic_hk_technical.png

# 打开 Notebook（Run All）
jupyter notebook notebooks/smic_hk_technical_analysis.ipynb

# 预览 HTML 工具界面设计稿
# 浏览器打开 web/stock-technical-analyzer/mockup.html
```

## Spec 文件

| 文件 | 用途 |
|------|------|
| `specs/stock-data-fetch.spec.yaml` | 标的池、数据源、Schema、落盘规范 |
| `specs/stock-technical-notebook.spec.yaml` | Notebook 章节与验收标准 |

## 示例标的

| ID | 名称 | A 股 | 港股 |
|----|------|------|------|
| smic | 中芯国际 | 688981 | 0981 |
| byd | 比亚迪 | 002594 | 1211 |
| cypp | 长江电力 | 600900 | — |

## 数据源

- 主源：akshare（东方财富）
- 港股 fallback：腾讯财经
- 离线：读取 `data/stocks/` 本地 CSV

## 文档

- [HTML 工具 PRD](docs/stock-technical-analyzer/PRD.md)
- [Agent 技能说明](skills/stock-data-fetcher/SKILL.md)
- [技术指标参考](skills/stock-data-fetcher/technical-indicators.md)

## 免责声明

本项目仅供学习研究，指标与数据不构成任何投资建议。
