"""
Python代码示例：如何在自己的代码中使用Alipay CSV解析器
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.alipay_csv_parser import parse_alipay_csv, AlipayCSVParser
from core.data_models import TransactionType
from core.hledger_bridge import (
    data_model_to_hledger,
    transactions_to_journal,
    write_journal_file,
)


# ============================================================================
# 示例1：最简单的用法 - 解析CSV并写入日志
# ============================================================================
def simple_usage():
    """最简单的用法示例"""
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    
    # 一行代码解析CSV
    transactions = parse_alipay_csv(csv_file)
    
    # 生成hledger日志
    write_journal_file(transactions, "my_journal.journal")
    
    print(f"✓ 成功导入 {len(transactions)} 条交易")


# ============================================================================
# 示例2：过滤特定类型的交易
# ============================================================================
def filter_by_type():
    """只处理特定类型的交易"""
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    # 只处理支出
    expenses = [t for t in transactions if t.trans_type == TransactionType.EXPENSE]
    print(f"支出交易: {len(expenses)} 条")
    
    # 总支出
    total = sum(t.amount for t in expenses)
    print(f"总支出: {total:.2f} CNY")
    
    # 按分类统计
    by_category = {}
    for t in expenses:
        by_category[t.category] = by_category.get(t.category, 0) + t.amount
    
    print("\n按分类统计:")
    for category, amount in sorted(by_category.items(), key=lambda x: -x[1]):
        print(f"  {category}: {amount:.2f} CNY")


# ============================================================================
# 示例3：过滤特定日期范围的交易
# ============================================================================
def filter_by_date():
    """只处理特定日期范围的交易"""
    from datetime import datetime
    
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    # 获取10月份的交易
    start_date = datetime(2025, 10, 1)
    end_date = datetime(2025, 10, 31)
    
    october_transactions = [
        t for t in transactions
        if start_date <= datetime.fromisoformat(t.timestamp) <= end_date
    ]
    
    print(f"10月份交易: {len(october_transactions)} 条")


# ============================================================================
# 示例4：自定义处理每条交易
# ============================================================================
def custom_processing():
    """对每条交易进行自定义处理"""
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    for transaction in transactions[:5]:
        # 自定义处理
        print(f"{transaction.timestamp} | "
              f"{transaction.description:<30} | "
              f"{transaction.amount:>7.2f} | "
              f"{transaction.category}")


# ============================================================================
# 示例5：修改分类后导出
# ============================================================================
def modify_and_export():
    """修改交易数据后导出"""
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    # 修改特定交易的分类
    for transaction in transactions:
        # 例如：将所有罗森店的消费改为FastFood分类
        if "罗森" in transaction.description:
            transaction.category = "FastFood"
        
        # 例如：添加前缀到所有备注
        # transaction.details = f"[Alipay] {transaction.details}"
    
    write_journal_file(transactions, "modified_journal.journal")


# ============================================================================
# 示例6：使用AlipayCSVParser类的高级方法
# ============================================================================
def advanced_parser_usage():
    """使用AlipayCSVParser类的更多功能"""
    parser = AlipayCSVParser()
    
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parser.parse_csv(csv_file)
    
    # 获取解析后的交易列表
    print(f"总交易数: {len(parser.get_transactions())}")
    
    # 统计各账户的交易
    accounts = {}
    for t in transactions:
        if t.account not in accounts:
            accounts[t.account] = {"count": 0, "total": 0}
        accounts[t.account]["count"] += 1
        accounts[t.account]["total"] += t.amount
    
    print("\n账户统计:")
    for account, data in accounts.items():
        print(f"  {account}: {data['count']}笔交易, 总额{data['total']:.2f} CNY")


# ============================================================================
# 示例7：转换为hledger字符串 (不写入文件)
# ============================================================================
def convert_to_hledger_string():
    """将交易转换为hledger格式的字符串"""
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    # 获取hledger格式的字符串
    journal_string = transactions_to_journal(transactions[:3])
    
    print("前3条交易的hledger格式:")
    print("=" * 60)
    print(journal_string)


# ============================================================================
# 示例8：单条交易转换为hledger
# ============================================================================
def single_transaction_to_hledger():
    """将单条交易转换为hledger格式"""
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    # 获取第一条交易
    first_transaction = transactions[0]
    
    # 转换为hledger格式
    hledger_entry = data_model_to_hledger(first_transaction)
    
    print("第一条交易的hledger格式:")
    print(hledger_entry)


# ============================================================================
# 示例9：追加到现有日志而不覆盖
# ============================================================================
def append_to_journal():
    """追加新交易到现有日志"""
    from hledger_bridge import append_journal_file
    
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    # 追加到main.journal而不覆盖
    journal_file = Path("main.journal")
    if journal_file.exists():
        append_journal_file(transactions, journal_file, validate=True)
        print("✓ 成功追加到main.journal")


# ============================================================================
# 示例10：生成多个时期的日志
# ============================================================================
def generate_multiple_journals():
    """为不同时期生成不同的日志文件"""
    from datetime import datetime
    
    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)
    
    # 按月份分组
    by_month = {}
    for t in transactions:
        month = datetime.fromisoformat(t.timestamp).strftime("%Y-%m")
        if month not in by_month:
            by_month[month] = []
        by_month[month].append(t)
    
    # 为每个月生成单独的日志
    for month, month_transactions in sorted(by_month.items()):
        filename = f"alipay_{month}.journal"
        write_journal_file(month_transactions, filename)
        print(f"✓ {filename}: {len(month_transactions)} 条交易")


# ============================================================================
# 运行示例
# ============================================================================
if __name__ == "__main__":
    print("Alipay CSV解析器 - Python代码示例")
    print("=" * 60)
    print()
    
    # 取消注释要运行的示例
    # simple_usage()
    # filter_by_type()
    # filter_by_date()
    print("示例4: 自定义处理每条交易")
    print("-" * 60)
    custom_processing()
    
    # 更多示例...
    # modify_and_export()
    # advanced_parser_usage()
    # convert_to_hledger_string()
    # single_transaction_to_hledger()
    # append_to_journal()
    # generate_multiple_journals()
