# 记账脚本系统文档

本项目实现了一个完整的个人财务记账系统，支持将交易数据转换为 hledger 格式。

## 系统架构

### 核心组件

#### 1. `data_models.py` - 数据模型
定义了交易数据的统一格式：

- **Transaction** - 交易记录
  - `timestamp`: ISO 8601 格式的日期时间
  - `description`: 交易描述
  - `details`: 额外详情
  - `counterparty`: 交易对方
  - `amount`: 交易金额
  - `trans_type`: 交易类型（收入/支出/转账）
  - `category`: 交易分类
  - `account`: 账户
  - `transaction_id`: 交易ID

- **TransactionType** - 交易类型枚举
  - `INCOME` - 收入
  - `EXPENSE` - 支出
  - `TRANSFER` - 转账

#### 2. `hledger_bridge.py` - 格式转换层
将 Transaction 模型转换为 hledger 日记格式。

**核心函数：**

- `data_model_to_hledger(transaction)` - 单个交易转换
  ```python
  from data_models import Transaction, TransactionType
  from hledger_bridge import data_model_to_hledger
  
  tx = Transaction(
      timestamp="2024-02-27T10:00:00",
      description="Salary",
      amount=5000.00,
      trans_type=TransactionType.INCOME,
      category="Salary",
      account="Assets:Bank",
      transaction_id="TX001"
  )
  
  entry = data_model_to_hledger(tx)
  print(entry)
  # 输出：
  # 2024-02-27 [TX001] Salary
  #     Assets:Bank                                   5000.00 CNY
  #     Income:Salary                                -5000.00 CNY
  ```

- `transactions_to_journal(transactions)` - 批量转换为完整日记

- `write_journal_file(transactions, output_path)` - 写入文件

- `append_journal_file(transactions, journal_path)` - 追加到文件

- `read_journal_file(journal_path)` - 读取文件内容

- `validate_transaction_for_hledger(transaction)` - 验证交易数据

## 使用示例

### 基本用法

```python
from data_models import Transaction, TransactionType
from hledger_bridge import data_model_to_hledger, write_journal_file

# 创建交易
transactions = [
    Transaction(
        timestamp="2024-02-25T09:30:00",
        description="Monthly Salary",
        amount=5000.00,
        trans_type=TransactionType.INCOME,
        category="Salary",
        account="Assets:Bank",
        transaction_id="TX001",
    ),
    Transaction(
        timestamp="2024-02-26T14:15:00",
        description="Grocery Shopping",
        details="Fruits and vegetables",
        amount=120.50,
        trans_type=TransactionType.EXPENSE,
        category="Food",
        account="Assets:Bank",
        transaction_id="TX002",
    ),
    Transaction(
        timestamp="2024-02-27T10:00:00",
        description="Transfer to Savings",
        counterparty="Savings",
        amount=1000.00,
        trans_type=TransactionType.TRANSFER,
        account="Assets:Bank",
        transaction_id="TX003",
    ),
]

# 验证
from hledger_bridge import validate_transaction_for_hledger
for tx in transactions:
    is_valid, error = validate_transaction_for_hledger(tx)
    if not is_valid:
        print(f"验证失败: {error}")

# 写入文件
write_journal_file(transactions, "my_journal.journal")
```

### 账户映射规则

系统自动根据交易类型和分类生成账户：

| 交易类型 | 分类 | 借方账户 | 贷方账户 |
|---------|------|--------|---------|
| INCOME | Salary | Assets:Bank | Income:Salary |
| EXPENSE | Food | Expenses:Food | Assets:Bank |
| TRANSFER | - | Assets:{counterparty} | Assets:Bank |

**自定义账户：**
- 设置 `transaction.account` 指定资产账户
- 设置 `transaction.category` 指定支出/收入分类
- 设置 `transaction.counterparty` 指定转账目标

## 输出格式

生成的 hledger 日记格式：

```
2024-02-27 [transaction-id] Description (details)
    Assets:Bank                                   100.00 CNY
    Income:Salary                                -100.00 CNY

2024-02-28 Description 2
    Expenses:Food                                  50.00 CNY
    Assets:Bank                                   -50.00 CNY
```

## 扩展功能

### 从 CSV 导入

`wx_csv.py` 可用于从微信或其他 CSV 源导入交易数据。

### 数据验证

在写入文件前自动验证交易数据：
- 检查必填字段（timestamp, description, amount）
- 验证 ISO 8601 格式的时间戳
- 检查金额非零

## 依赖

```toml
pydantic>=2.12.5  # 数据验证
polars>=1.38.1    # 数据处理
```

安装：
```bash
pip install pydantic polars
```

## 运行示例

```bash
python scripts/example_usage.py
```

## 未来改进方向

- [ ] CSV 导入功能（wx_csv.py）
- [ ] 费率管理
- [ ] 多币种支持
- [ ] 预算跟踪
- [ ] 数据统计和可视化
