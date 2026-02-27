"""
Example usage of WeChat Pay CSV parser
Demonstrates how to parse WeChat Pay transaction data and work with it
"""

from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.wx_csv_parser import parse_wechat_csv, WechatPayCSVParser
from core.data_models import TransactionType


def example_basic_parsing():
    """Basic example: Parse WeChat Pay CSV file"""
    print("=" * 70)
    print("Example 1: Basic CSV Parsing")
    print("=" * 70)
    
    csv_file = Path(__file__).parent.parent.parent / "微信支付账单流水文件(20251001-20251008)——【解压密码可在微信支付公众号查看】.csv"
    
    if not csv_file.exists():
        print(f"File not found: {csv_file}")
        return
    
    print(f"\nParsing: {csv_file.name}\n")
    
    # Parse CSV
    transactions = parse_wechat_csv(csv_file)
    
    print(f"Total transactions: {len(transactions)}\n")
    
    # Show first 3 transactions
    print("First 3 transactions:")
    print("-" * 70)
    for i, tx in enumerate(transactions[:3], 1):
        print(f"\n{i}. {tx.description}")
        print(f"   Timestamp:   {tx.timestamp}")
        print(f"   Amount:      ¥{tx.amount} ({tx.trans_type.value})")
        print(f"   Category:    {tx.category}")
        print(f"   Account:     {tx.account}")
        print(f"   Counterparty: {tx.counterparty}")
        if tx.details:
            print(f"   Details:     {tx.details}")


def example_transaction_filtering():
    """Example: Filter transactions by type"""
    print("\n" + "=" * 70)
    print("Example 2: Transaction Filtering & Statistics")
    print("=" * 70)
    
    csv_file = Path(__file__).parent.parent.parent / "微信支付账单流水文件(20251001-20251008)——【解压密码可在微信支付公众号查看】.csv"
    
    if not csv_file.exists():
        print(f"File not found: {csv_file}")
        return
    
    transactions = parse_wechat_csv(csv_file)
    
    # Filter by transaction type
    expenses = [tx for tx in transactions if tx.trans_type == TransactionType.EXPENSE]
    incomes = [tx for tx in transactions if tx.trans_type == TransactionType.INCOME]
    transfers = [tx for tx in transactions if tx.trans_type == TransactionType.TRANSFER]
    
    print(f"\nTransaction Summary:")
    print(f"  Total:     {len(transactions)} transactions")
    print(f"  Expenses:  {len(expenses)} transactions")
    print(f"  Incomes:   {len(incomes)} transactions")
    print(f"  Transfers: {len(transfers)} transactions")
    
    # Calculate totals
    total_expense = sum(tx.amount for tx in expenses)
    total_income = sum(tx.amount for tx in incomes)
    
    print(f"\nFinancial Summary:")
    print(f"  Total Expenses: ¥{total_expense:.2f}")
    print(f"  Total Incomes:  ¥{total_income:.2f}")
    print(f"  Net:            ¥{total_income - total_expense:.2f}")


def example_category_analysis():
    """Example: Analyze transactions by category"""
    print("\n" + "=" * 70)
    print("Example 3: Category Analysis")
    print("=" * 70)
    
    csv_file = Path(__file__).parent.parent.parent / "微信支付账单流水文件(20251001-20251008)——【解压密码可在微信支付公众号查看】.csv"
    
    if not csv_file.exists():
        print(f"File not found: {csv_file}")
        return
    
    transactions = parse_wechat_csv(csv_file)
    
    # Group by category
    categories = {}
    for tx in transactions:
        if tx.category not in categories:
            categories[tx.category] = []
        categories[tx.category].append(tx)
    
    print(f"\nTransaction Categories ({len(categories)} total):")
    print("-" * 70)
    
    for category, txs in sorted(categories.items(), key=lambda x: len(x[1]), reverse=True):
        total = sum(tx.amount for tx in txs)
        print(f"  {category:20s}: {len(txs):3d} transactions, ¥{total:8.2f}")


def example_payment_method_analysis():
    """Example: Analyze transactions by payment method"""
    print("\n" + "=" * 70)
    print("Example 4: Payment Method Analysis")
    print("=" * 70)
    
    csv_file = Path(__file__).parent.parent.parent / "微信支付账单流水文件(20251001-20251008)——【解压密码可在微信支付公众号查看】.csv"
    
    if not csv_file.exists():
        print(f"File not found: {csv_file}")
        return
    
    transactions = parse_wechat_csv(csv_file)
    
    # Group by account (payment method)
    accounts = {}
    for tx in transactions:
        if tx.account not in accounts:
            accounts[tx.account] = []
        accounts[tx.account].append(tx)
    
    print(f"\nPayment Methods ({len(accounts)} total):")
    print("-" * 70)
    
    for account, txs in sorted(accounts.items(), key=lambda x: len(x[1]), reverse=True):
        total = sum(tx.amount for tx in txs)
        print(f"  {account:20s}: {len(txs):3d} transactions, ¥{total:8.2f}")


def example_transaction_details():
    """Example: Show detailed transaction information"""
    print("\n" + "=" * 70)
    print("Example 5: Detailed Transaction Information")
    print("=" * 70)
    
    csv_file = Path(__file__).parent.parent.parent / "微信支付账单流水文件(20251001-20251008)——【解压密码可在微信支付公众号查看】.csv"
    
    if not csv_file.exists():
        print(f"File not found: {csv_file}")
        return
    
    transactions = parse_wechat_csv(csv_file)
    
    # Show expenses only
    expenses = [tx for tx in transactions if tx.trans_type == TransactionType.EXPENSE]
    
    if expenses:
        print(f"\nShowing {min(5, len(expenses))} expense transactions:\n")
        for i, tx in enumerate(expenses[:5], 1):
            print(f"{i}. {tx.description}")
            print(f"   Amount:      ¥{tx.amount}")
            print(f"   Time:        {tx.timestamp}")
            print(f"   Category:    {tx.category}")
            print(f"   Account:     {tx.account}")
            print(f"   Counterparty: {tx.counterparty}")
            print(f"   ID:          {tx.transaction_id}")
            print()


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("WeChat Pay CSV Parser Examples")
    print("=" * 70 + "\n")
    
    try:
        example_basic_parsing()
        example_transaction_filtering()
        example_category_analysis()
        example_payment_method_analysis()
        example_transaction_details()
        
        print("\n" + "=" * 70)
        print("All examples completed successfully!")
        print("=" * 70 + "\n")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
