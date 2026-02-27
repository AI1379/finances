# 重复交易过滤功能

## 功能概述

在导入新的交易记录时，通过检查 journal 文件中已存在的 transaction IDs，自动跳过重复的交易。这样可以安全地多次运行导入脚本，而不担心重复。

## 实现方式

使用**文本搜索**而非复杂的 hledger 解析：

- 在 journal 文件中搜索 `[transaction-id]` 格式的 ID
- 通过正则表达式提取所有存在的 ID
- 对比待导入的交易 ID，过滤掉重复的

## 使用方法

### 基本用法

```bash
# 追加模式指定 --skip-duplicates 标志
python -m scripts.core.wx_import --csv-file wechat.csv --append main.journal --skip-duplicates
```

### 参数说明

```
--skip-duplicates     Skip transactions that already exist in the journal (by transaction ID)
```

### 工作流程示例

**第一次导入：**

```bash
python -m scripts.core.alipay_import --csv-file alipay.csv --append main.journal --skip-duplicates
# 结果：所有 100 笔交易都被导入（没有重复）
```

**第二次导入相同的 CSV：**

```bash
python -m scripts.core.alipay_import --csv-file alipay.csv --append main.journal --skip-duplicates
# 结果：检测到 100 个重复，1 笔都没有被导入
```

**导入包含新交易和重复交易的 CSV：**

```bash
python -m scripts.core.alipay_import --csv-file alipay_updated.csv --append main.journal --skip-duplicates
# 结果：跳过已存在的 100 笔，导入 20 笔新交易
```

## 技术细节

### 新增函数

#### `get_existing_transaction_ids(journal_path)`

从 journal 文件中提取已存在的 transaction IDs。

```python
from scripts.core.hledger_bridge import get_existing_transaction_ids

# 获取 journal 中所有的 transaction ID
existing_ids = get_existing_transaction_ids("main.journal")
# 返回: {'txn-001', 'txn-002', 'txn-003', ...}
```

#### `filter_duplicate_transactions(transactions, journal_path=None, existing_ids=None)`

过滤掉重复的交易。

```python
from scripts.core.hledger_bridge import filter_duplicate_transactions

# 方法 1：直接指定 journal 路径
filtered, dup_count = filter_duplicate_transactions(
    new_transactions,
    journal_path="main.journal"
)

# 方法 2：使用预加载的 ID 集合（更高效）
existing_ids = get_existing_transaction_ids("main.journal")
filtered, dup_count = filter_duplicate_transactions(
    new_transactions,
    existing_ids=existing_ids
)

print(f"保留: {len(filtered)} 笔新交易")
print(f"跳过: {dup_count} 笔重复交易")
```

### Transaction ID 生成

默认情况下，每个 Transaction 都有一个唯一的 UUID：

```python
from scripts.core.data_models import Transaction
import uuid

txn = Transaction(
    timestamp="2025-10-01T10:00:00",
    description="Example",
    amount=100.0,
    trans_type=TransactionType.EXPENSE,
)
print(txn.transaction_id)  # 自动生成的 UUID，如: 'a1b2c3d4-e5f6-...'
```

CSV 解析器可以为来自支付平台的交易生成一致的 ID：

```python
# 从 WeChat/Alipay 的交易流水号生成 transaction_id
transaction_id = f"wechat-{row['流水号']}"  # 确保一致性
```

## 限制和注意

### ✅ 支持的模式

- **追加模式**（`--append`）：完全支持，过滤掉已存在的交易
- **使用 JSON 格式的 ID**：任何 `[...]` 格式的 ID 都能被识别

### ⚠️ 限制

- **新建模式**（无 `--append`）：`--skip-duplicates` 会被忽略，因为没有既有文件
- **依赖 transaction_id 一致性**：如果同一笔交易每次导入都生成不同的 ID，无法识别为重复
- **文本匹配**：搜索任何 `[任何内容]` 格式的内容（理论上可能误匹配其他内容，但 hledger 标准格式应该没问题）

## 工作原理图

```
导入 CSV
    ↓
解析交易 → 为每笔交易生成/保留 transaction_id
    ↓
用户指定 --skip-duplicates？
    ├─ 否 → 直接导入所有交易
    └─ 是且追加模式
        ├─ 读取 journal 文件
        ├─ 提取现有 transaction IDs
        ├─ 过滤重复的交易
        └─ 导入新交易
    └─ 是但新建模式
        └─ 警告：忽略 --skip-duplicates 参数
```

## 测试验证

已通过以下测试：

- ✓ 从 journal 文件中正确提取 transaction IDs
- ✓ 准确识别重复的交易
- ✓ 保留所有新交易
- ✓ 命令行参数正确解析

## 示例场景

### 场景 1：定期导入支付宝账单

```bash
# 每天晚上自动运行
python -m scripts.core.alipay_import \
    --csv-file ~/Downloads/alipay_export.csv \
    --append ~/Documents/finances/main.journal \
    --skip-duplicates \
    --quiet  # 静默模式
```

支付宝导出的是当月所有交易，使用此命令多次运行也不会导致重复。

### 场景 2：合并多个账户的交易

```bash
# 导入微信支付
python -m scripts.core.wx_import \
    --csv-file ~/Downloads/wechat.csv \
    --append main.journal \
    --skip-duplicates

# 导入支付宝
python -m scripts.core.alipay_import \
    --csv-file ~/Downloads/alipay.csv \
    --append main.journal \
    --skip-duplicates
```

## 总结

- 通过简单的**文本搜索**实现去重，无需复杂的 hledger 解析
- **可选参数**：`--skip-duplicates`，只在追加模式下有效
- **安全可靠**：基于 transaction ID 的精确匹配
- **高效透明**：显示跳过的重复数量
