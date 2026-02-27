"""
Unified importer for payment CSV files to hledger journal format.
Provides a common base class for different payment sources (WeChat, Alipay, etc.)
"""

import argparse
from pathlib import Path
from typing import Callable, List
from .data_models import Transaction
from .hledger_bridge import (
    write_journal_file,
    append_journal_file,
    validate_transaction_for_hledger,
    filter_duplicate_transactions,
    get_existing_transaction_ids,
)


class UnifiedImporter:
    """
    Base importer class that handles common logic for CSV to hledger conversion.
    Subclasses or instances should specify the parser and import type.
    """

    def __init__(
        self,
        csv_parser: Callable[[Path], List[Transaction]],
        import_type: str,
        default_filename: str,
    ):
        """
        Initialize the importer.
        
        Args:
            csv_parser: Function that parses CSV file and returns list of Transactions
            import_type: Display name for this import type (e.g., "WeChat Pay", "Alipay")
            default_filename: Default output filename (e.g., "wechat_import.journal")
        """
        self.csv_parser = csv_parser
        self.import_type = import_type
        self.default_filename = default_filename

    def setup_argparse(self) -> argparse.ArgumentParser:
        """
        Setup argument parser for command line interface.
        """
        parser = argparse.ArgumentParser(
            description=f"Convert {self.import_type} CSV export to hledger journal format",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=f"""
Examples:
  python -m scripts.core.{self.import_type.lower().replace(' ', '_')}_import --csv-file path/to/csv
  python -m scripts.core.{self.import_type.lower().replace(' ', '_')}_import --csv-file path/to/csv --output output.journal
  python -m scripts.core.{self.import_type.lower().replace(' ', '_')}_import --csv-file path/to/csv --append main.journal
            """,
        )

        parser.add_argument(
            "--csv-file",
            "-i",
            type=str,
            required=True,
            help=f"Path to {self.import_type} CSV file (required)",
        )

        parser.add_argument(
            "--output",
            "-o",
            type=str,
            default=None,
            help=f"Output journal file path (default: {self.default_filename})",
        )

        parser.add_argument(
            "--append",
            "-a",
            type=str,
            default=None,
            help="Append transactions to existing journal file instead of overwriting",
        )

        parser.add_argument(
            "--no-validate",
            action="store_true",
            help="Skip transaction validation",
        )

        parser.add_argument(
            "--skip-duplicates",
            action="store_true",
            help="Skip transactions that already exist in the journal (by transaction ID)",
        )

        parser.add_argument(
            "--quiet",
            "-q",
            action="store_true",
            help="Suppress output",
        )

        return parser

    def _get_default_output_file(self) -> Path:
        """Get the default output file path."""
        return Path(__file__).parent.parent.parent / self.default_filename

    def _print(self, message: str, quiet: bool):
        """Print message if not in quiet mode."""
        if not quiet:
            print(message)

    def _display_sample_transactions(
        self, transactions: List[Transaction], quiet: bool, sample_count: int = 5
    ):
        """Display sample transactions."""
        self._print("Sample transactions:", quiet)
        self._print("-" * 60, quiet)
        for i, transaction in enumerate(transactions[:sample_count], 1):
            self._print(f"\nTransaction {i}:", quiet)
            self._print(f"  Date: {transaction.timestamp}", quiet)
            self._print(f"  Description: {transaction.description}", quiet)
            self._print(
                f"  Amount: {transaction.amount} {transaction.currency.value}", quiet
            )
            self._print(f"  Type: {transaction.trans_type.value}", quiet)
            self._print(f"  Category: {transaction.category}", quiet)
            self._print(f"  Account: {transaction.account}", quiet)
            if transaction.details:
                self._print(f"  Details: {transaction.details}", quiet)

    def _validate_transactions(
        self, transactions: List[Transaction], quiet: bool
    ) -> int:
        """
        Validate transactions and return count of invalid ones.
        """
        self._print(f"\nValidating {len(transactions)} transactions...", quiet)
        self._print("-" * 60, quiet)
        invalid_count = 0
        for i, transaction in enumerate(transactions):
            is_valid, error_msg = validate_transaction_for_hledger(transaction)
            if not is_valid:
                self._print(f"  Invalid transaction {i}: {error_msg}", quiet)
                invalid_count += 1

        if not quiet:
            if invalid_count == 0:
                print(f"All {len(transactions)} transactions are valid\n")
            else:
                print(f"{invalid_count} invalid transactions found\n")

        return invalid_count

    def main(self, args=None) -> bool:
        """
        Main entry point: Parse CSV and write to hledger journal.
        
        Args:
            args: Command line arguments (if None, parse from sys.argv)
            
        Returns:
            True if successful, False otherwise
        """
        if args is None:
            parser = self.setup_argparse()
            args = parser.parse_args()

        quiet = args.quiet
        validate = not args.no_validate
        skip_duplicates = args.skip_duplicates

        # CSV file path (required argument)
        csv_file = Path(args.csv_file)

        if not csv_file.exists():
            error_msg = f"Error: CSV file not found at {csv_file}"
            self._print(error_msg, quiet)
            return False

        self._print(f"Parsing {self.import_type} CSV: {csv_file.name}", quiet)
        self._print("-" * 60, quiet)

        # Parse CSV to Transaction models
        try:
            transactions = self.csv_parser(csv_file)
            self._print(f"Successfully parsed {len(transactions)} transactions\n", quiet)
        except Exception as e:
            self._print(f"Error parsing CSV: {e}", quiet)
            return False

        # Determine output file early for duplicate checking
        if args.append:
            output_file = Path(args.append)
            is_append_mode = True
        elif args.output:
            output_file = Path(args.output)
            is_append_mode = False
        else:
            output_file = self._get_default_output_file()
            is_append_mode = False

        # Filter out duplicate transactions if requested
        duplicate_count = 0
        if skip_duplicates and is_append_mode:
            self._print(f"Checking for duplicate transactions...", quiet)
            transactions, duplicate_count = filter_duplicate_transactions(
                transactions, journal_path=output_file
            )
            if duplicate_count > 0:
                self._print(f"  Skipping {duplicate_count} duplicate transaction(s)\n", quiet)
            self._print(f"Processing {len(transactions)} new transactions\n", quiet)
        elif skip_duplicates and not is_append_mode:
            self._print("Note: --skip-duplicates only works in append mode (--append)\n", quiet)

        # Display sample transactions
        self._display_sample_transactions(transactions, quiet)

        # Validate transactions
        if validate:
            self._validate_transactions(transactions, quiet)

        try:
            if is_append_mode:
                append_journal_file(transactions, output_file, validate=validate)
            else:
                write_journal_file(transactions, output_file, validate=validate)

            self._print(f"Journal entries written to: {output_file}", quiet)
            self._print(f"Total entries: {len(transactions)}", quiet)
            if skip_duplicates and duplicate_count > 0:
                self._print(f"Duplicates skipped: {duplicate_count}", quiet)

            return True

        except Exception as e:
            self._print(f"Error writing journal file: {e}", quiet)
            return False
