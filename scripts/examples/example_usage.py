"""
Example usage of the finances tracking system
"""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.data_models import Transaction, TransactionType, Currency
from core.hledger_bridge import (
    data_model_to_hledger,
    transactions_to_journal,
    write_journal_file,
    validate_transaction_for_hledger,
)


def main():
    # Create some sample transactions
    transactions = [
        Transaction(
            timestamp="2024-02-25T09:30:00",
            description="Monthly Salary",
            amount=5000.00,
            currency=Currency.CNY,
            trans_type=TransactionType.INCOME,
            category="Salary",
            account="Bank",
            transaction_id="TX001",
        ),
        Transaction(
            timestamp="2024-02-26T14:15:00",
            description="Grocery Shopping",
            details="Fruits and vegetables",
            amount=120.50,
            currency=Currency.CNY,
            trans_type=TransactionType.EXPENSE,
            category="Food",
            account="Bank",
            transaction_id="TX002",
        ),
        Transaction(
            timestamp="2024-02-27T10:00:00",
            description="Transfer to Savings",
            counterparty="Savings",
            amount=1000.00,
            currency=Currency.CNY,
            trans_type=TransactionType.TRANSFER,
            account="Bank",
            transaction_id="TX003",
        ),
        Transaction(
            timestamp="2024-02-27T15:30:00",
            description="International Payment",
            amount=100.00,
            currency=Currency.USD,
            trans_type=TransactionType.EXPENSE,
            category="Services",
            account="Bank",
            transaction_id="TX004",
        ),
    ]

    # Validate transactions
    print("Validating transactions...")
    for i, tx in enumerate(transactions):
        is_valid, error = validate_transaction_for_hledger(tx)
        status = "✓" if is_valid else "✗"
        print(f"  {status} Transaction {i+1}: {tx.description}")
        if error:
            print(f"    Error: {error}")

    print("\n" + "=" * 60)
    print("Generated hledger entries:")
    print("=" * 60 + "\n")

    # Convert to hledger format
    for tx in transactions:
        entry = data_model_to_hledger(tx)
        print(entry)
        print()

    # Write to file
    print("=" * 60)
    output_file = "example_journal.journal"
    try:
        write_journal_file(transactions, output_file)
        print(f"\n✓ Successfully wrote {len(transactions)} transactions to {output_file}")
        print(f"\nFile content:")
        print("-" * 60)
        with open(output_file, "r", encoding="utf-8") as f:
            print(f.read())
    except Exception as e:
        print(f"\n✗ Error writing journal: {e}")


if __name__ == "__main__":
    main()
