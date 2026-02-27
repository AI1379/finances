# Finances

我的账本和一些相关脚本。账本使用 `hledger` 管理。

## 账本约定

冒号分割账本层级，最高一级永远使用英文，其他部分不做要求。

- `Expenses`: 支出
- `Income`: 收入
- `Assets`: 个人账户
- `Liability`: 负债（信用卡，花呗等）

## 快速开始

### 项目结构

本项目包含多个支付平台的解析器和核心功能模块，详见 [项目结构说明](PROJECT_STRUCTURE.md)。

```
scripts/
├── core/          # 核心功能 (Alipay/WeChat Pay解析、hledger转换)
└── examples/      # 示例代码 (Polars、Alipay、WeChat Pay等)
```

### 导入支付宝交易

支付宝CSV/XLSX导出转换为hledger日志格式。**保留原始分类和账户，并自动处理特殊情况**（如余额宝收益识别为收入）。

```bash
# 指定输入CSV文件
python -m scripts.core.alipay_import --csv-file path/to/alipay.csv

# 显示所有可用选项
python -m scripts.core.alipay_import --help
```

详见 [支付宝导入指南](ALIPAY_IMPORT.md)。

### 导入微信支付交易 ✓ NEW

微信支付CSV导出转换为hledger日志格式。**自动跳过元数据，保留原始分类和账户，并智能处理特殊情况**（如充值/提现归类为转账）。

```bash
# 指定输入CSV文件
python -m scripts.core.wx_import --csv-file path/to/wechat.csv

# 显示所有可用选项
python -m scripts.core.wx_import --help
```

详见 [微信支付导入指南](WECHAT_IMPORT.md)。

#### 核心特性

✨ **保留原始数据** - 分类、账户名保留支付宝原始值  
✨ **特殊情况处理** - 自动识别余额宝收益、花呗、转账等  
✨ **格式解耦** - 支持CSV、XLSX、自定义DataFrame  
✨ **灵活Polars处理** - 在DataFrame中进行数据清理和转换

#### 示例用法

```python
import polars as pl
from scripts.core import parse_alipay_dataframe, transactions_to_journal, write_journal_file

# 读取数据
df = pl.read_csv("支付宝交易明细.csv", encoding="utf-8")

# 清理和转换
df = df.filter(pl.col("金额") > 0)
transactions = parse_alipay_dataframe(df)

# 导出
journal_content = transactions_to_journal(transactions)
write_journal_file("output.journal", journal_content)
```

更多示例见 `scripts/polars_examples.py`。

## 目录结构

```
├── main.journal                # 主日志文件
├── alipay_import.journal       # Alipay导入结果
├── wechat_import.journal       # WeChat Pay导入结果 ✓
├── ALIPAY_IMPORT.md            # Alipay导入使用指南
├── WECHAT_IMPORT.md            # WeChat Pay导入使用指南 ✓
├── BRIDGE_USAGE.md             # hledger桥接文档
├── PROJECT_STRUCTURE.md        # 项目结构详细说明
└── scripts/
    ├── core/
    │   ├── data_models.py                # Pydantic数据模型
    │   ├── alipay_csv_parser.py          # Alipay解析器
    │   ├── wx_csv_parser.py              # WeChat Pay解析器 ✓
    │   ├── hledger_bridge.py             # hledger导出工具
    │   ├── alipay_import.py              # Alipay导入脚本
    │   └── wx_import.py                  # WeChat Pay导入脚本 ✓
    └── examples/
        ├── alipay_examples.py            # Alipay使用示例 (10个)
        ├── wx_examples.py                # WeChat Pay使用示例 (5个) ✓
        ├── polars_examples.py            # Polars DataFrame示例 (9个)
        └── example_usage.py              # 基本使用示例
```

## 文档

- [支付宝导入指南](ALIPAY_IMPORT.md) - 使用Polars的导入器，保留原始数据 + 特殊情况处理
- [微信支付导入指南](WECHAT_IMPORT.md) - 自动跳过元数据，支持多种支付方式 ✓
- [hledger桥接说明](BRIDGE_USAGE.md) - hledger集成文档

## 主要特性

### Alipay导入器

- ✨ **保留原始数据** - 分类、账户名保留支付宝值，无强制映射
- 🧠 **特殊情况处理** - 自动识别并处理：
  - 余额宝收益 → 转为收入
  - 花呗账户 → 特殊识别
  - 转账红包 → 特殊识别
- 🔄 **格式解耦** - CSV、XLSX、自定义DataFrame均支持
- 📊 **Polars集成** - 在DataFrame中进行灵活的数据处理

### WeChat Pay导入器 ✓ NEW

- ✨ **自动清理** - 自动跳过CSV元数据头，自动识别XLSX表头位置 ✓
- 🧠 **特殊情况处理** - 自动识别并处理：
  - 充值/提现/零钱通 → 归类为转账
  - 转账/红包 → 特殊识别
  - 支付方式智能映射 → 零钱、零钱通、银行卡等
- 💾 **格式支持** - 同时支持CSV和XLSX格式 ✓
- 📊 **一致模型** - 与Alipay使用相同的Transaction数据模型
- 💱 **多账户支持** - 支持零钱、零钱通、银行卡等多种支付方式

## 示例

### 支付宝导入

```python
from scripts.core import parse_alipay_csv
transactions = parse_alipay_csv("alipay.csv")
```

### 微信支付导入 ✓ NEW

```python
from scripts.core import parse_wechat_csv, parse_wechat_xlsx

# Parse CSV
transactions = parse_wechat_csv("wechat_export.csv")

# Or parse XLSX ✓ NEW
transactions = parse_wechat_xlsx("wechat_export.xlsx")
```

### 高级用法：多文件合并和处理

```python
from pathlib import Path
import polars as pl
from scripts.core import parse_alipay_dataframe

dfs = [pl.read_csv(f) for f in Path(".").glob("*.csv")]
merged = pl.concat(dfs)
transactions = parse_alipay_dataframe(merged)
```

## 依赖

```bash
# 基础
pip install polars pydantic hledger

# XLSX支持
pip install openpyxl
```
