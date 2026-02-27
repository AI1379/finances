# 支付宝导入指南

使用Polars支持的灵活数据处理器，将支付宝交易转换为hledger日志。

## 核心设计

✨ **保留原始数据** - 分类、账户名保留支付宝原始值，不强制映射  
✨ **特殊情况处理** - 智能识别余额宝收益（转为收入）、花呗、转账红包等  
✨ **格式解耦** - 支持CSV、XLSX等任意Polars支持格式  
✨ **灵活处理** - 在Polars DataFrame中进行数据清理、过滤、转换  

## 快速开始

### 方式1：最简单（推荐新手）

```bash
cd scripts
python alipay_import.py
```

或从项目根目录：

```bash
python -m scripts.core.alipay_import
```

### 方式2：命令行参数

支持多个命令行选项来自定义导入行为：

```bash
# 指定输入文件（必需）
python -m scripts.core.alipay_import --csv-file path/to/alipay.csv

# 指定输出文件
python -m scripts.core.alipay_import --csv-file data.csv --output output.journal

# 追加到现有journal文件（而非覆盖）
python -m scripts.core.alipay_import --csv-file data.csv --append main.journal

# 跳过验证以提高速度
python -m scripts.core.alipay_import --csv-file data.csv --no-validate

# 静默模式（抑制输出）
python -m scripts.core.alipay_import --csv-file data.csv --quiet

# 组合使用
python -m scripts.core.alipay_import --csv-file data.csv --output output.journal --no-validate --quiet
```

**命令行选项说明：**

| 选项 | 短选项 | 说明 | 必需 |
|------|--------|------|------|
| `--csv-file` | `-i` | 输入CSV文件路径 | 是 |
| `--output` | `-o` | 输出journal文件路径 | 否 |
| `--append` | `-a` | 追加到现有journal文件 | 否 |
| `--no-validate` | - | 跳过交易验证 | 否 |
| `--quiet` | `-q` | 静默模式 | 否 |

### 方式3：DataFrame处理（推荐复杂场景）

```python
import polars as pl
from alipay_csv_parser import parse_alipay_dataframe
from hledger_bridge import write_journal_file

# 读取数据
df = pl.read_csv("支付宝交易明细.csv", encoding="utf-8")

# 可选：数据清理/过滤
df = df.filter(pl.col("金额") > 0)

# 转换和导出
transactions = parse_alipay_dataframe(df)
write_journal_file(transactions, "output.journal")
```

### 方式3：XLSX支持

```python
from alipay_csv_parser import parse_alipay_xlsx

# 需要: pip install openpyxl
transactions = parse_alipay_xlsx("支付宝交易明细.xlsx", sheet_name="Sheet1")
```

## 安装

```bash
# 基础依赖
pip install polars pydantic

# XLSX支持（可选）
pip install openpyxl
```

## 特殊情况处理

Parser自动检测并处理以下特殊情况：

### 余额宝收益/利息

支付宝显示为 "不计收支" 的余额宝收益，自动识别为 **收入**：

```
原始：不计收支，分类：投资理财，金额：0.01
      描述：余额宝-2025.10.11-收益发放
      
转换：自动检测到"余额宝"、"收益"关键词
结果：TransactionType=INCOME，Category=余额宝
```

### 花呗交易

识别蚂蚁花呗账户和相关交易：

```
花呗分期：Category = 花呗分期（支出）
花呗还款：Category = 花呗还款（可选转为转账）
花呗账单：Category = 花呗
```

### 其他特殊账户

- 转账红包：Category = 转账红包
- 活期宝收益：自动识别为收入

## 数据保留原则

**本Parser保留支付宝原始数据，不进行强制映射**

| 字段 | 处理方式 | 示例 |
|------|---------|------|
| Category | 原始支付宝分类 | 日用百货、文化休闲、投资理财 |
| Account | 原始支付方式 | 中国银行储蓄卡(8017)、余额宝、花呗 |
| Description | 交易对方 + 商品说明 | 浙江大学紫金港蓝田店: 消费 |

**优点：**

- ✓ 避免信息丢失
- ✓ 可日后在hledger中自定义分类
- ✓ 完整保留原始上下文
- ✓ 支持多种场景灵活处理

## API 参考

### 便捷函数

```python
# CSV文件
from alipay_csv_parser import parse_alipay_csv
transactions = parse_alipay_csv("file.csv")

# XLSX文件
from alipay_csv_parser import parse_alipay_xlsx
transactions = parse_alipay_xlsx("file.xlsx", sheet_name="Sheet1")

# Polars DataFrame
from alipay_csv_parser import parse_alipay_dataframe
transactions = parse_alipay_dataframe(polars_df)
```

### Parser类

```python
from alipay_csv_parser import AlipayCSVParser

parser = AlipayCSVParser()
transactions = parser.parse_csv("file.csv")
transactions = parser.parse_xlsx("file.xlsx")
transactions = parser.parse_dataframe(df)
```

## Polars 数据处理

### 过滤

```python
import polars as pl
from alipay_csv_parser import parse_alipay_dataframe

df = pl.read_csv("支付宝交易明细.csv", encoding="utf-8")

# 只保留支出
df = df.filter(pl.col("收/支") == "支出")
transactions = parse_alipay_dataframe(df)

# 金额范围
df = df.filter((pl.col("金额") >= 10) & (pl.col("金额") <= 1000))

# 日期范围
df = df.filter(
    (pl.col("交易时间") >= "2025-10-01") &
    (pl.col("交易时间") <= "2025-10-31")
)
```

### 合并多个文件

```python
from pathlib import Path
import polars as pl
from alipay_csv_parser import parse_alipay_dataframe

# 读取多个CSV
csv_files = list(Path(".").glob("alipay*.csv"))
dfs = [pl.read_csv(f, encoding="utf-8") for f in csv_files]

# 合并
merged = pl.concat(dfs)
transactions = parse_alipay_dataframe(merged)
```

### 数据分析

```python
import polars as pl

df = pl.read_csv("支付宝交易明细.csv", encoding="utf-8")

# 按分类统计
stats = df.group_by("交易分类").agg(
    pl.col("金额").sum().alias("总计"),
    pl.col("金额").count().alias("笔数"),
).sort("总计", descending=True)
print(stats)

# 按支付方式统计
method_stats = df.group_by("收/付款方式").agg(
    pl.col("金额").sum()
)
```

### 数据清理管道

```python
import polars as pl
from alipay_csv_parser import parse_alipay_dataframe

df = (
    pl.read_csv("支付宝交易明细.csv", encoding="utf-8")
    .filter(pl.col("金额") > 0)                    # 移除零金额
    .with_columns(pl.col("金额").cast(pl.Float64)) # 转换类型
    .with_columns(
        pl.col("交易时间").str.slice(0, 10).alias("日期")
    )
)

transactions = parse_alipay_dataframe(df)
```

## hledger 日志格式

生成的日志采用标准hledger格式，使用原始分类和账户：

```
2025-10-12 [订单号] 浙江大学紫金港蓝田店: 消费
    Expenses:日用百货                   2.90 CNY
    Assets:中国银行储蓄卡(8017)        -2.90 CNY

2025-10-12 [订单号] 国寿安保基金管理有限责任公司: 余额宝收益
    Assets:余额宝                       0.01 CNY
    Income:余额宝                      -0.01 CNY
```

## 高级使用

### 按时间段分别导出

```python
import polars as pl
from alipay_csv_parser import parse_alipay_dataframe
from hledger_bridge import write_journal_file

df = pl.read_csv("支付宝交易明细.csv", encoding="utf-8")

# 按月份分组导出
for month in df.select(
    pl.col("交易时间").str.slice(0, 7).unique().sort()
).to_series():
    month_df = df.filter(pl.col("交易时间").str.contains(month))
    transactions = parse_alipay_dataframe(month_df)
    write_journal_file(transactions, f"alipay_{month}.journal")
```

### 大文件流式处理

```python
import polars as pl
from alipay_csv_parser import parse_alipay_dataframe

# 逐块读取大文件
for df_chunk in pl.scan_csv("large_file.csv").collect_batches():
    transactions = parse_alipay_dataframe(df_chunk)
    # 处理或写入
```

### 自定义特殊情况处理

需要添加自定义特殊情况？修改 `AlipayCSVParser._detect_special_cases()` 方法，例如：

```python
def _detect_special_cases(self, income_expense, category, product_desc, counterparty):
    # ... 现有代码 ...
    
    # 你的自定义规则
    if "你的关键词" in product_desc:
        return "修改后的收支状态", "修改后的分类"
    
    # 保留原始状态
    return income_expense, category
```

## 数据模型

```python
class Transaction(BaseModel):
    timestamp: str              # ISO 8601 时间
    description: str            # 交易描述
    details: str | None         # 额外细节
    counterparty: str           # 交易对方
    amount: float              # 金额
    currency: Currency         # 货币 (默认 CNY)
    trans_type: TransactionType # 类型: income/expense/transfer
    category: str              # 支付宝原始分类
    account: str               # 支付宝原始支付方式
    transaction_id: str        # 支付宝订单号
```

## 常见问题

**Q: 为什么不做分类映射了？**

A: 保留原始数据，允许在hledger中灵活处理。这样避免信息丢失，也支持多种使用场景。

**Q: 如何在hledger中使用原始分类？**

A: hledger会自动使用category（如"Expenses:日用百货"）。可在journal文件中进一步处理。

**Q: 余额宝收益为什么认识为收入？**

A: 支付宝的"不计收支"不反映真实情况。收益发放实际上是收入，Parser自动纠正这个问题。

**Q: 如何处理花呗交易？**

A: Parser自动识别花呗相关词汇，设置Category=花呗/花呗分期/花呗还款。

**Q: 如何添加自己的特殊情况处理？**

A: 修改 `_detect_special_cases()` 方法，添加自己的关键词检测规则。

## 示例脚本

查看 `scripts/polars_examples.py` 了解：

- DataFrame处理9个实用示例
- 数据过滤和分组
- hledger集成完整工作流
