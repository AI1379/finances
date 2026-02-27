# Payment CSV to Hledger Importer

## Overview

Two unified importers that convert payment CSV files (WeChat Pay and Alipay) into hledger journal format. Both importers share a common architecture with identical functionality.

## Initialization

`uv` is recommended for managing the project environment. To set up:

```bash
uv venv .venv
uv sync
```

`requirements.txt` is also available, but not recommended.

## Importers

### WeChat Pay Importer

```bash
python -m scripts.core.wx_import [OPTIONS]
```

### Alipay Importer

```bash
python -m scripts.core.alipay_import [OPTIONS]
```

## Core Functionality

### 1. Parse CSV to Transactions

- Reads CSV files from payment platforms
- Converts each transaction to a `Transaction` data model
- Generates unique transaction IDs (UUIDs by default, or custom IDs from CSV)

### 2. Validate Transactions

- Checks required fields (timestamp, description, amount)
- Validates ISO 8601 timestamp format
- Ensures all transactions are valid before writing to journal

### 3. Display Transactions

- Shows sample transactions (first 5 by default)
- Displays transaction details: date, description, amount, type, category, account

### 4. Write to Hledger Journal

- Converts transactions to hledger format with proper account structure
- Optionally appends to existing journal files
- Generates readable journal entries with transaction IDs

### 5. Filter Duplicate Transactions (Optional)

- Extracts existing transaction IDs from journal (via regex search `\[transaction-id\]`)
- Compares with incoming transactions
- Skips duplicates automatically
- Only works in append mode with `--skip-duplicates` flag

## Command-Line Arguments

### Required

```
--csv-file, -i CSV_FILE
  Path to CSV file (required)
```

### Optional

```
--output, -o OUTPUT
  Output journal file path
  Default: {weChat,alipay}_import.journal in project root

--append, -a APPEND
  Append to existing journal file instead of creating new one
  Cannot be used with --output

--skip-duplicates
  Skip transactions that already exist in journal by transaction ID
  Only works with --append mode
  Uses text search on journal file (no parsing required)

--no-validate
  Skip transaction validation step

--quiet, -q
  Suppress stdout output
```

## Usage Patterns

### Basic Import (New File)

```bash
python -m scripts.core.wx_import \
  --csv-file path/to/wechat.csv \
  --output wechat_transactions.journal
```

### Append to Existing Journal

```bash
python -m scripts.core.alipay_import \
  --csv-file path/to/alipay.csv \
  --append main.journal
```

### Append with Duplicate Detection

```bash
python -m scripts.core.wx_import \
  --csv-file path/to/wechat.csv \
  --append main.journal \
  --skip-duplicates
```

This pattern is safe to run repeatedly - only new transactions will be added.

### Silent Mode

```bash
python -m scripts.core.alipay_import \
  --csv-file path/to/alipay.csv \
  --append main.journal \
  --skip-duplicates \
  --quiet
```

## Transaction Model

Each transaction has:

- `timestamp`: ISO 8601 datetime (required)
- `description`: Transaction description (required)
- `amount`: Transaction amount (required, non-zero)
- `trans_type`: Type - INCOME, EXPENSE, or TRANSFER
- `currency`: Currency code (default: CNY)
- `category`: Transaction category (default: Uncategorized)
- `account`: Account name (default: Bank)
- `counterparty`: Name of other party involved (default: Unknown)
- `details`: Additional notes (optional)
- `transaction_id`: Unique identifier (auto-generated UUID unless specified)

## Hledger Output Format

```
2025-10-01 [transaction-id] Transaction description
    Expenses:Category                          100.00 CNY
    Assets:Account                            -100.00 CNY
```

Account structure is automatically determined by transaction type:

- **EXPENSE**: `Expenses:{category}` ↔ `Assets:{account}`
- **INCOME**: `Income:{category}` ← `Assets:{account}`
- **TRANSFER**: `Assets:{counterparty}` ↔ `Assets:{account}`

## Duplicate Filtering Details

### How It Works

1. When `--skip-duplicates` is specified in append mode
2. Journal file is read and searched for pattern `\[transaction-id\]`
3. All found transaction IDs are extracted into a set
4. Incoming transactions are compared against existing IDs
5. Transactions with existing IDs are skipped
6. Script reports number of duplicates skipped

### Important Requirements

- Requires `--append` flag (new file mode ignores `--skip-duplicates`)
- `transaction_id` must be consistent for the same transaction across imports
- CSV parsers should generate stable IDs (e.g., `wechat-{flow_number}`)

### Example Output

```
Parsing WeChat Pay CSV: wechat.csv
---
Successfully parsed 150 transactions

Checking for duplicate transactions...
  Skipping 100 duplicate transaction(s)

Processing 50 new transactions
...
Journal entries written to: main.journal
Total entries: 50
Duplicates skipped: 100
```

## Architecture

Both importers use a unified base class `UnifiedImporter` in `scripts/core/base_importer.py`. This abstraction handles:

- Argument parsing
- CSV file validation
- Transaction display
- Transaction validation
- Journal file operations
- Error handling and logging

Specific differences (CSV parser, default filenames) are configured per importer.

## Adding New Payment Sources

To add a new importer (e.g., PayPal):

1. Create CSV parser: `scripts/core/paypal_csv_parser.py`
   - Function: `parse_paypal_csv(csv_path: Path) -> List[Transaction]`

2. Create importer: `scripts/core/paypal_import.py`

   ```python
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

3. The new importer automatically inherits all functionality:
   - Argument parsing
   - Transaction validation
   - Duplicate filtering
   - Journal output

## Return Codes

- `0`: Success
- `1`: Failure (validation error, file not found, write error, etc.)

## Error Handling

- CSV file existence validation
- Transaction validation (timestamp format, required fields, non-zero amount)
- Hledger format validation
- File I/O error handling
- Detailed error messages (suppressible with `--quiet`)

## Key Files

- `scripts/core/base_importer.py` - Unified importer base class
- `scripts/core/wx_import.py` - WeChat Pay importer
- `scripts/core/alipay_import.py` - Alipay importer
- `scripts/core/hledger_bridge.py` - Transaction to hledger conversion and I/O
- `scripts/core/data_models.py` - Transaction data model
- `scripts/core/wx_csv_parser.py` - WeChat CSV parser
- `scripts/core/alipay_csv_parser.py` - Alipay CSV parser

## Backward Compatibility

All changes are backward compatible. Existing code using the importers requires no modifications. The public interface (`setup_argparse()` and `main()`) remains unchanged.
