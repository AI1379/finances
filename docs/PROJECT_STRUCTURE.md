# 项目结构说明 (Project Structure)

## 概览 (Overview)

本项目已重组为模块化结构，分离核心功能和示例代码。

```
finances/
├── scripts/
│   ├── core/                      # 核心功能模块
│   │   ├── __init__.py           # 包初始化，导出公共API
│   │   ├── data_models.py        # Pydantic数据模型 (Transaction, TransactionType, Currency)
│   │   ├── alipay_csv_parser.py  # Alipay CSV/XLSX解析器
│   │   ├── wx_csv_parser.py      # WeChat Pay CSV解析器 ✓
│   │   ├── hledger_bridge.py     # hledger日志转换
│   │   ├── alipay_import.py      # Alipay导入入口脚本
│   │   └── wx_import.py          # WeChat Pay导入入口脚本 ✓
│   │
│   └── examples/                  # 示例和参考代码
│       ├── __init__.py           # 包初始化
│       ├── alipay_examples.py    # Alipay使用示例 (10个示例函数)
│       ├── wx_examples.py        # WeChat Pay使用示例 (5个示例函数) ✓
│       ├── example_usage.py      # 基本使用示例
│       └── polars_examples.py    # Polars DataFrame示例 (9个示例)
│
├── pyproject.toml                 # Python项目配置
├── main.journal                   # 主账簿日志
├── README.md                      # 项目说明
├── ALIPAY_IMPORT.md              # Alipay导入使用指南
├── WECHAT_IMPORT.md              # WeChat Pay导入使用指南 ✓
├── BRIDGE_USAGE.md               # hledger桥接使用指南
├── PROJECT_STRUCTURE.md           # 本文件
├── 支付宝交易明细(20250912-20251012).csv              # 支付宝输入数据
└── 微信支付账单流水文件(20251001-20251008).csv       # 微信支付输入数据
```

## 核心模块 (Core Module)

### 使用方式 (Usage)

作为Python包导入：

```python
from scripts.core import (
    # Alipay解析
    AlipayCSVParser,
    parse_alipay_csv,
    parse_alipay_xlsx,
    parse_alipay_dataframe,
    # WeChat Pay解析
    WechatPayCSVParser,
    parse_wechat_csv,
    parse_wechat_dataframe,
    # 通用数据模型和转换
    Transaction,
    TransactionType,
    Currency,
    transactions_to_journal,
    write_journal_file,
)
```

或从项目根目录运行脚本：

```bash
cd d:\Projects\finances

# 解析Alipay
python -m scripts.core.alipay_import

# 解析WeChat Pay
python -m scripts.core.wx_import
```

### 核心类和函数 (Classes and Functions)

#### data_models.py
- **Transaction**: Pydantic模型，包含交易信息
  - 字段: timestamp, description, details, counterparty, amount, currency, trans_type, category, account, transaction_id
- **TransactionType**: 枚举 (INCOME, EXPENSE, TRANSFER)
- **Currency**: 枚举 (CNY, USD, EUR, HKD, JPY等)

#### alipay_csv_parser.py
- **AlipayCSVParser**: 支付宝解析器主类
  - 方法: `parse_csv()`, `parse_xlsx()`, `parse_dataframe()`
- **parse_alipay_csv()**: 便捷函数，直接从CSV文件解析
- **parse_alipay_xlsx()**: 便捷函数，从XLSX文件解析
- **parse_alipay_dataframe()**: 便捷函数，从Polars DataFrame解析

**特殊情况处理 (Special Cases)**：
- 余额宝收益/利息/理财产品 → 分类为INCOME，category="余额宝"
- 花呗/蚂蚁花呗/花呗分期 → 自动识别
- 转账红包 → 特殊处理

#### wx_csv_parser.py ✓ NEW
- **WechatPayCSVParser**: 微信支付解析器主类
  - 方法: `parse_csv()`, `parse_xlsx()`, `parse_dataframe()` ✓
  - 自动跳过CSV元数据头
  - XLSX格式自动识别表头位置 ✓ NEW
- **parse_wechat_csv()**: 便捷函数，直接从CSV文件解析
- **parse_wechat_xlsx()**: 便捷函数，从XLSX文件解析 ✓ NEW
- **parse_wechat_dataframe()**: 便捷函数，从Polars DataFrame解析

**特殊情况处理 (Special Cases)**：
- 充值/提现/零钱通/理财通 → TRANSFER, category="账户操作"
- 转账/红包 → 保留原始classifier as TRANSFER
- 自动识别与映射支付方式

#### hledger_bridge.py
- **data_model_to_hledger()**: 将Transaction转换为hledger格式
- **transactions_to_journal()**: 将交易列表转换为日志内容
- **write_journal_file()**: 写入新的日志文件
- **append_journal_file()**: 追加到现有日志文件
- **validate_transaction_for_hledger()**: 验证交易有效性
- **read_journal_file()**: 读取现有日志文件

#### alipay_import.py
- **main()**: 从支付宝CSV读取并导出到hledger

#### wx_import.py ✓ NEW
- **main()**: 从微信支付CSV读取并导出到hledger

## 示例模块 (Examples Module)

### alipay_examples.py
提供10个Alipay特定使用示例：
1. 基本使用
2. 按类型过滤
3. 按日期范围过滤
4. 自定义处理
5. 修改后导出
6. 使用高级解析器
7. DataFrame转换
8. 验证交易
9. 多条交易生成多个日志
10. 从XLSX导入

### wx_examples.py ✓ NEW
提供5个WeChat Pay使用示例：
1. 基本CSV解析和交易显示
2. 按类型过滤和财务统计
3. 按分类分析交易
4. 按支付方式分析交易
5. 详细交易信息展示

### polars_examples.py
提供9个Polars DataFrame处理示例：
1. 简单CSV读取
2. DataFrame过滤
3. 数据分组和聚合
4. 缺失值处理
5. 数据清理
6. 合并多个文件
7. 条件选择
8. 流式处理大文件
9. 完整工作流

### example_usage.py
基本使用示例，展示如何创建和导出交易。

## 导入约定 (Import Conventions)

### 从项目根目录导入核心模块
```python
from scripts.core import AlipayCSVParser, Transaction
```

### 从示例中导入
```python
from scripts.examples import alipay_examples
alipay_examples.example1_simple_usage()
```

### 运行脚本
```bash
# 作为模块运行alipay导入器
python -m scripts.core.alipay_import

# 作为模块运行示例
python -m scripts.examples.alipay_examples
python -m scripts.examples.polars_examples
```

## 数据流 (Data Flow)

```
CSV/XLSX → AlipayCSVParser → Polars DataFrame → Transaction列表 
→ Validation → hledger_bridge → Journal文件
```

## 关键设计决策 (Design Decisions)

1. **无强制映射 (No Forced Mapping)**
   - 原始Alipay分类和账户名称被保留
   - 特殊情况通过关键字匹配自动检测
   - 用户可以在生成的Transaction对象中修改字段

2. **Polars优先 (Polars-First)**
   - 所有CSV/XLSX处理通过Polars DataFrame
   - CSV和XLSX是实现细节，不影响核心逻辑
   - 支持自定义DataFrame处理

3. **Pydantic验证 (Pydantic Validation)**
   - 所有交易通过Pydantic模型验证
   - 确保类型安全和数据完整性

4. **双分类账 (Double-Entry Accounting)**
   - hledger格式遵循标准会计规则
   - 每项交易包含两个分录

## 常见任务 (Common Tasks)

### 解析Alipay CSV
```python
from scripts.core import parse_alipay_csv

transactions = parse_alipay_csv("支付宝交易明细.csv")
```

### 解析WeChat Pay CSV ✓ NEW
```python
from scripts.core import parse_wechat_csv

transactions = parse_wechat_csv("微信支付账单流水文件.csv")
```

### 过滤特定类型的交易
```python
from scripts.core import TransactionType

income_txns = [t for t in transactions if t.trans_type == TransactionType.INCOME]
```

### 导出到hledger
```python
from scripts.core import transactions_to_journal, write_journal_file

journal_content = transactions_to_journal(transactions)
write_journal_file("output.journal", journal_content)
```

### 追加到现有日志
```python
from scripts.core import append_journal_file

append_journal_file("main.journal", journal_content)
```

## 下一步 (Next Steps)

1. **集成测试**: 为重组的模块编写集成测试
2. **CI/CD**: 配置自动化测试和部署
3. **文档**: 为每个模块添加详细的API文档
4. **Web界面**: 考虑添加Web前端
5. **多账户支持**: 支持同时管理Alipay和WeChat Pay账户

---

最后更新 (Last Updated): 2025-02-27 ✓ WeChat Pay解析器完成
