# WeChat Pay CSV Import Guide

This guide explains how to parse WeChat Pay (微信支付) transaction exports and convert them to hledger journal format.

## Overview

The WeChat Pay CSV parser (`wx_csv_parser.py`) is built following the same architecture as the Alipay parser, providing a consistent way to import WeChat Pay transactions.

### Key Features

- **Automatic metadata skipping**: WeChat Pay CSV files contain metadata headers that are automatically skipped
- **Type-safe parsing**: Uses Polars for efficient DataFrame operations
- **Special case handling**: Recognizes account operations (充值, 提现) and other special transaction types
- **Consistent data model**: Returns standardized `Transaction` objects compatible with hledger

## File Format

WeChat Pay CSV exports contain the following structure:

```
微信支付账单明细
微信昵称：[Your Name]
起始时间：[Start Date] 终止时间：[End Date]
导出类型：[Export Type]
导出时间：[Export Time]

共X笔记录
收入：X笔 ¥X.XX元
支出：X笔 ¥X.XX元
中性交易：X笔 ¥X.XX元

... (metadata and notes)

交易时间,交易类型,交易对方,商品,收/支,金额(元),支付方式,当前状态,交易单号,商户单号,备注
2025-10-08 17:58:53,商户消费,京东,京东-订单编号xxx,支出,¥22.50,零钱,支付成功,4200002828xxx,6183432510xxx,/
...
```

The parser automatically detects where the actual transaction data begins and skips all metadata.

### Expected Columns

| Column | Description | Example |
|--------|-------------|---------|
| 交易时间 | Transaction timestamp | 2025-10-08 17:58:53 |
| 交易类型 | Type of transaction | 商户消费, 转账, 红包 |
| 交易对方 | Counterparty/Merchant | 京东, 可口可乐 |
| 商品 | Product/Item description | 京东-订单编号xxx |
| 收/支 | Income/Expense indicator | 收入, 支出, 中性交易 |
| 金额(元) | Amount (with optional ¥ prefix) | ¥22.50, 2.50 |
| 支付方式 | Payment method | 零钱, 零钱通, 银行卡 |
| 当前状态 | Transaction status | 支付成功 |
| 交易单号 | Transaction ID | 4200002828xxx |
| 商户单号 | Merchant ID | 6183432510xxx |
| 备注 | Remarks/Notes | / |

## 快速开始

### 命令行方式（推荐）

最简单的方式是使用命令行工具：

```bash
# 指定输入文件（必需）
python -m scripts.core.wx_import --csv-file path/to/wechat.csv

# 指定输出文件
python -m scripts.core.wx_import --csv-file data.csv --output output.journal

# 追加到现有journal文件（而非覆盖）
python -m scripts.core.wx_import --csv-file data.csv --append main.journal

# 跳过验证以提高速度
python -m scripts.core.wx_import --csv-file data.csv --no-validate

# 静默模式（抑制输出）
python -m scripts.core.wx_import --csv-file data.csv --quiet

# 组合使用
python -m scripts.core.wx_import --csv-file data.csv --output output.journal --no-validate --quiet

# 显示帮助信息
python -m scripts.core.wx_import --help
```

**命令行选项说明：**

| 选项 | 短选项 | 说明 | 必需 |
|------|--------|------|------|
| `--csv-file` | `-i` | 输入CSV文件路径 | 是 |
| `--output` | `-o` | 输出journal文件路径 | 否 |
| `--append` | `-a` | 追加到现有journal文件 | 否 |
| `--no-validate` | - | 跳过交易验证 | 否 |
| `--quiet` | `-q` | 静默模式 | 否 |

## Usage Examples

### Basic CSV Parsing

```python
from scripts.core import parse_wechat_csv

# Parse CSV file
csv_path = "微信支付账单流水文件(20251001-20251008).csv"
transactions = parse_wechat_csv(csv_path)

print(f"Parsed {len(transactions)} transactions")
```

### Basic XLSX Parsing ✓ NEW

```python
from scripts.core import parse_wechat_xlsx

# Parse XLSX file
xlsx_path = "微信支付账单流水文件(20251001-20251008).xlsx"
transactions = parse_wechat_xlsx(xlsx_path)

print(f"Parsed {len(transactions)} transactions")
```

### Using the Parser Class

```python
from scripts.core import WechatPayCSVParser

parser = WechatPayCSVParser()

# Parse CSV
transactions = parser.parse_csv("your_wechat_export.csv")

# Or parse XLSX
transactions = parser.parse_xlsx("your_wechat_export.xlsx")

# Access parsed transactions
for tx in transactions:
    print(f"{tx.timestamp} | {tx.description} | ¥{tx.amount}")
```

### Transaction Filtering

```python
from scripts.core import parse_wechat_csv, TransactionType

transactions = parse_wechat_csv("wechat_export.csv")

# Filter by type
expenses = [tx for tx in transactions if tx.trans_type == TransactionType.EXPENSE]
incomes = [tx for tx in transactions if tx.trans_type == TransactionType.INCOME]
transfers = [tx for tx in transactions if tx.trans_type == TransactionType.TRANSFER]

# Calculate totals
total_expense = sum(tx.amount for tx in expenses)
total_income = sum(tx.amount for tx in incomes)

print(f"Total Expenses: ¥{total_expense:.2f}")
print(f"Total Incomes:  ¥{total_income:.2f}")
```

### Analyzing by Payment Method

```python
transactions = parse_wechat_csv("wechat_export.csv")

# Group by account (payment method)
by_account = {}
for tx in transactions:
    if tx.account not in by_account:
        by_account[tx.account] = []
    by_account[tx.account].append(tx)

for account, txs in by_account.items():
    total = sum(tx.amount for tx in txs)
    print(f"{account}: {len(txs)} transactions, ¥{total:.2f}")
```

## Special Case Handling

The parser recognizes and handles several special cases:

### Account Operations (中性交易)

Transactions like 充值 (top-up), 提现 (withdrawal), and 零钱通 operations are classified as `TRANSFER` type:

```python
adjusted_income_expense, adjusted_category = parser._detect_special_cases(
    income_expense="中性交易",
    trans_type="零钱通存入",
    product_desc="零钱通",
    counterparty="WeChat"
)
# Returns: ("中性交易", "账户操作")
```

### Transfer and Red Packet (转账/红包)

Transfers and red packets are recognized based on transaction type:

```python
# 转账红包 will be classified as TRANSFER type
tx.trans_type = TransactionType.TRANSFER
```

## Payment Method Mapping

WeChat Pay payment methods are automatically mapped to standardized account names:

| Original | Mapped |
|----------|--------|
| 零钱 | 微信零钱 |
| 余额 | 微信零钱 |
| 银行卡 | 银行卡 |
| 理财通 | 理财账户 |
| 零钱通 | 理财账户 |
| (empty) | WeChat |

## Converting to hledger Format

```python
from scripts.core import parse_wechat_csv, transactions_to_journal, write_journal_file
from pathlib import Path

# Parse CSV
transactions = parse_wechat_csv("wechat_export.csv")

# Convert to journal format
journal_entries = transactions_to_journal(transactions, source="WeChat Pay")

# Write to file
output_file = Path("wechat_import.journal")
write_journal_file(output_file, journal_entries)

print(f"Written {len(journal_entries)} entries to {output_file}")
```

## Running the Example

A complete example is provided in `scripts/core/wx_import.py`:

```bash
cd d:\Projects\finances
python -m scripts.core.wx_import
```

This will:
1. Parse the WeChat Pay CSV file
2. Display sample transactions
3. Validate all transactions
4. Generate and save journal entries

## Advanced Usage with Polars

You can also work directly with Polars DataFrames:

```python
import polars as pl
from scripts.core import parse_wechat_dataframe

# Load CSV with custom Polars options
df = pl.read_csv("wechat_export.csv", skip_rows=18, encoding="utf-8")

# Parse the DataFrame
parser = WechatPayCSVParser()
transactions = parser.parse_dataframe(df)
```

## Transaction Data Model

Each parsed transaction is a `Transaction` object with the following fields:

```python
@dataclass
class Transaction:
    timestamp: str              # ISO 8601 format
    description: str            # Human-readable description
    details: str | None         # Additional details
    counterparty: str           # Merchant or other party
    amount: float               # Transaction amount
    currency: Currency          # Currency (CNY by default)
    trans_type: TransactionType # income, expense, or transfer
    category: str               # Original category/type
    account: str                # Account name (payment method)
    transaction_id: str         # Unique transaction ID
```

## Troubleshooting

### CSV Parsing Errors

If you encounter parsing errors, check that:
1. The CSV file uses UTF-8 encoding
2. The CSV format matches WeChat Pay's standard export format
3. All required columns are present: 交易时间, 交易类型, 交易对方, 商品, 收/支, 金额(元), 支付方式, 当前状态, 交易单号, 商户单号, 备注

### Metadata Skipping

The parser automatically detects the header row by looking for "交易时间". If automatic detection fails, you can manually specify skip rows:

```python
parser = WechatPayCSVParser()
skip_rows = 18  # Adjust based on your CSV header position
df = pl.read_csv("wechat_export.csv", skip_rows=skip_rows, encoding="utf-8")
transactions = parser.parse_dataframe(df)
```

### Amount Parsing

Amounts with or without ¥ symbol are automatically handled:
- `¥22.50` → 22.5
- `22.50` → 22.5
- Empty amounts → 0.0

## Comparison with Alipay Parser

Both parsers follow a similar architecture:

| Feature | Alipay | WeChat |
|---------|--------|--------|
| CSV parsing | ✓ | ✓ |
| XLSX parsing | ✓ | ✓ NEW |
| Metadata handling | None | Automatic skip |
| Special cases | 余额宝, 花呗 | Account ops, Transfers |
| Payment methods | Multiple standard methods | 零钱, 零钱通, 银行卡 |
| Output format | Transaction models | Transaction models |

## See Also

- [Alipay Import Guide](ALIPAY_IMPORT.md)
- [hledger Bridge Documentation](../core/hledger_bridge.py)
- [Data Models](../core/data_models.py)
- [Project Structure](PROJECT_STRUCTURE.md)
