# 统一导入器架构

## 概述

由于两个支付导入器（WeChat 和 Alipay）有大量重复代码，我们创建了一个 `UnifiedImporter` 基类来抽象共同的逻辑，并让具体的导入器使用这个基类。

## 架构

```text
base_importer.py
├── UnifiedImporter 类
│   ├── __init__(csv_parser, import_type, default_filename)
│   ├── setup_argparse() - 通用的命令行参数设置
│   ├── main(args) - 通用的主逻辑
│   └── 辅助方法：
│       ├── _display_sample_transactions()
│       ├── _validate_transactions()
│       └── _print() - 条件输出

wx_import.py
├── 创建 UnifiedImporter 实例 (parse_wechat_csv)
├── setup_argparse = _importer.setup_argparse
└── main = _importer.main

alipay_import.py
├── 创建 UnifiedImporter 实例 (parse_alipay_csv)
├── setup_argparse = _importer.setup_argparse
├── main = _importer.main
└── append_to_existing_journal() - 特殊功能
```

## 优势

1. **代码减少**: 两个导入器文件从 ~170-210 行减少到 ~20 行
2. **易于维护**: 共同逻辑集中在一个地方
3. **一致性**: 两个导入器行为完全一致
4. **可扩展性**: 添加新的支付源只需创建新的 CSV 解析器和导入器实例
5. **向后兼容**: 公共接口（`setup_argparse` 和 `main`）保持不变

## 抽象的共同逻辑

- ✅ 参数解析（命令行接口）
- ✅ CSV 文件验证
- ✅ 样本交易显示
- ✅ 交易验证
- ✅ 输出文件处理（新建或追加）
- ✅ 错误处理和日志输出

## 差异化部分

保持在具体的导入器中或 CSV 解析器中：

- CSV 解析逻辑（`parse_wechat_csv`, `parse_alipay_csv`）
- 默认输出文件名
- 特殊功能（如 `append_to_existing_journal()`）

## 使用示例

### 添加新的支付源（如 PayPal）

```python
# paypal_import.py
from .paypal_csv_parser import parse_paypal_csv
from .base_importer import UnifiedImporter

_importer = UnifiedImporter(
    csv_parser=parse_paypal_csv,
    import_type="PayPal",
    default_filename="paypal_import.journal",
)

setup_argparse = _importer.setup_argparse
main = _importer.main

if __name__ == "__main__":
    parser = setup_argparse()
    args = parser.parse_args()
    success = main(args)
    exit(0 if success else 1)
```

## 测试

两个导入器的功能完全相同，可用相同的命令行参数使用：

```bash
# WeChat 导入
python -m scripts.core.wx_import --csv-file path/to/wechat.csv

# Alipay 导入
python -m scripts.core.alipay_import --csv-file path/to/alipay.csv

# 追加到现有日志
python -m scripts.core.wx_import --csv-file path/to/wechat.csv --append main.journal

# 指定输出文件
python -m scripts.core.alipay_import --csv-file path/to/alipay.csv --output output.journal
```
