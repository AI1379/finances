# 微信支付解析器 - 快速开始指南

## 概述 ✓

已成功完成微信支付CSV解析器的实现，仿照支付宝解析器的架构。解析器可以：

- ✓ 自动跳过微信支付CSV的元数据头（共18行）
- ✓ 解析25笔微信交易记录
- ✓ 自动识别交易类型和支付方式
- ✓ 转换为hledger日志格式

## 文件结构

### 新增文件

```
scripts/core/
├── wx_csv_parser.py         # 微信支付解析器主文件 (341行)
├── wx_import.py             # 微信支付导入脚本入口

scripts/examples/
└── wx_examples.py           # 5个微信支付使用示例

根目录/
├── WECHAT_IMPORT.md         # 详细使用指南
├── wechat_import.journal    # 生成的hledger日志
```

## 核心类

### WechatPayCSVParser

```python
from scripts.core import WechatPayCSVParser, parse_wechat_csv, parse_wechat_xlsx

# 方式1：使用便捷函数（CSV）
transactions = parse_wechat_csv("微信支付账单流水文件.csv")

# 方式2：使用便捷函数（XLSX） ✓ NEW
transactions = parse_wechat_xlsx("微信支付账单流水文件.xlsx")

# 方式3：使用解析器类
parser = WechatPayCSVParser()
transactions = parser.parse_csv("微信支付账单流水文件.csv")
transactions = parser.parse_xlsx("微信支付账单流水文件.xlsx")

# 方式4：从Polars DataFrame解析
import polars as pl
df = pl.read_csv("wechat_export.csv")
transactions = parser.parse_dataframe(df)
```

## 主要特性

### 自动元数据跳过
- 检测"交易时间"列标题位置
- 自动skip相应行数
- 无需手动处理

### 类型推断
- 大数字ID作为Utf8字符串处理
- 金额自动去除¥符号
- 支付方式自动映射到标准账户名

### 特殊情况处理
```
充值/提现/零钱通  → TRANSFER (转账)
转账/红包        → TRANSFER
商户消费         → EXPENSE
支付宝转账       → INCOME
```

### 支付方式映射
```
零钱/余额     → 微信零钱
零钱通        → 理财账户
银行卡        → 银行卡
其他/空       → WeChat
```

## 使用示例

### 基础使用
```bash
# 一键导入
python -m scripts.core.wx_import

# 运行示例
python -m scripts.examples.wx_examples
```

### Python代码示例

```python
# 示例1: 基本解析
from scripts.core import parse_wechat_csv
transactions = parse_wechat_csv("wechat.csv")
print(f"Parsed {len(transactions)} transactions")

# 示例2: 类型统计
from scripts.core import TransactionType
expenses = [t for t in transactions if t.trans_type == TransactionType.EXPENSE]
print(f"Total expenses: ¥{sum(t.amount for t in expenses):.2f}")

# 示例3: 按分类分析
categories = {}
for tx in transactions:
    if tx.category not in categories:
        categories[tx.category] = []
    categories[tx.category].append(tx)

for cat, txs in categories.items():
    total = sum(tx.amount for tx in txs)
    print(f"{cat}: {len(txs)} transactions, ¥{total:.2f}")

# 示例4: 生成journal
from scripts.core import transactions_to_journal, write_journal_file
journal_content = transactions_to_journal(transactions)
write_journal_file(transactions, "output.journal")
```

## 解析结果统计

从示例文件解析结果：
- **总交易数**: 25笔
- **支出**: 22笔 ¥518.26
- **收入**: 2笔 ¥680.00
- **转账**: 1笔 ¥200.00 (中性交易)
- **净额**: +¥161.74

### 按分类统计
```
商户消费    : 20笔  ¥437.26
转账       : 2笔  ¥678.00
账户操作    : 1笔  ¥200.00
扫二维码付款 : 1笔  ¥3.00
微信红包    : 1笔  ¥80.00
```

### 按支付方式统计
```
微信零钱   : 23笔  ¥718.26
(其他)    : 2笔  ¥680.00
```

## 与支付宝解析器的对比

| 特性 | Alipay | WeChat |
|------|--------|--------|
| CSV解析 | ✓ | ✓ |
| XLSX解析 | ✓ | ✓ NEW |
| 元数据处理 | 无 | 自动跳过 ✓ |
| 特殊情况 | 余额宝、花呗 | 账户操作、转账 |
| 数据模型 | Transaction | Transaction (相同) |
| hledger转换 | ✓ | ✓ |

## API参考

### WechatPayCSVParser 类方法

```python
class WechatPayCSVParser:
    def parse_csv(csv_path: str | Path) -> List[Transaction]
    def parse_xlsx(xlsx_path: str | Path, sheet_name: Optional[str | int] = None) -> List[Transaction]
    def parse_dataframe(df: pl.DataFrame) -> List[Transaction]
    def get_transactions() -> List[Transaction]
```

### 便捷函数

```python
def parse_wechat_csv(csv_path: str | Path) -> List[Transaction]
def parse_wechat_xlsx(xlsx_path: str | Path, sheet_name: Optional[str | int] = None) -> List[Transaction]
def parse_wechat_dataframe(df: pl.DataFrame) -> List[Transaction]
```

## 完整导入流程

```
微信支付CSV
    ↓
自动跳过元数据 (18行)
    ↓
WechatPayCSVParser
    ↓
Polars DataFrame读取
    ↓
逐行转换为Transaction对象
    ↓
特殊情况检测
    ↓
25个Transaction对象列表
    ↓
transactions_to_journal()
    ↓
hledger日志格式
    ↓
write_journal_file()
    ↓
wechat_import.journal (99行)
```

## 文档

详细文档请查看：
- [微信支付导入详细指南](WECHAT_IMPORT.md) - 完整参考
- [项目结构说明](PROJECT_STRUCTURE.md) - 整体架构
- [支付宝导入指南](ALIPAY_IMPORT.md) - 类似的导入指南

## 下一步

1. 可以将wechat_import.journal合并到main.journal
2. 实现多月份数据的自动导入
3. 添加重复交易检测
4. 支持自定义分类映射规则

---

完成日期: 2025-02-27
✓ 新增XLSX支持 (2025-02-27)
