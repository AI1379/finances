"""
Alipay CSV to hledger journal file converter
Uses the unified importer for consistent import behavior
"""

from pathlib import Path
from .alipay_csv_parser import parse_alipay_csv
from .base_importer import UnifiedImporter
from .hledger_bridge import append_journal_file

# Create a unified importer instance for Alipay
_importer = UnifiedImporter(
    csv_parser=parse_alipay_csv,
    import_type="Alipay",
    default_filename="alipay_import.journal",
)

# Export the public interface
setup_argparse = _importer.setup_argparse
main = _importer.main


def append_to_existing_journal():
    """
    Example: Append Alipay transactions to existing journal file
    """
    csv_file = Path(__file__).parent.parent / "支付宝交易明细(20250912-20251012).csv"
    journal_file = Path(__file__).parent.parent / "main.journal"

    if not csv_file.exists():
        print(f"CSV file not found: {csv_file}")
        return

    if not journal_file.exists():
        print(f"Journal file not found: {journal_file}")
        return

    print(f"Appending Alipay transactions to {journal_file.name}")
    print("-" * 60)

    try:
        transactions = parse_alipay_csv(csv_file)
        append_journal_file(transactions, journal_file, validate=True)
        print(f"✓ Successfully appended {len(transactions)} transactions")
    except Exception as e:
        print(f"✗ Error: {e}")


if __name__ == "__main__":
    parser = setup_argparse()
    args = parser.parse_args()
    success = main(args)
    exit(0 if success else 1)
