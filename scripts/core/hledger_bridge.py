from .data_models import Transaction, TransactionType
import datetime as dt
from typing import Optional, Tuple
from pathlib import Path
import re


def _get_account_pair(
    transaction: Transaction,
) -> Tuple[str, str]:
    """
    Determine the account pair (source, destination) based on transaction type and category.

    Returns:
        Tuple of (debit_account, credit_account)
    """
    if transaction.trans_type == TransactionType.INCOME:
        # Income: from income account to asset account
        income_category = transaction.category or "Salary"
        credit_account = f"Income:{income_category}"
        debit_account = f"Assets:{transaction.account}"

    elif transaction.trans_type == TransactionType.EXPENSE:
        # Expense: from asset account to expense account
        expense_category = transaction.category or "Miscellaneous"
        debit_account = f"Expenses:{expense_category}"
        credit_account = f"Assets:{transaction.account}"

    else:  # TRANSFER
        # Transfer: between two asset accounts
        if transaction.counterparty:
            debit_account = f"Assets:{transaction.counterparty}"
        else:
            debit_account = "Assets:Other"
        credit_account = f"Assets:{transaction.account}"

    return debit_account, credit_account


def data_model_to_hledger(transaction: Transaction) -> str:
    """
    Convert a Transaction data model instance to a hledger journal entry string.

    Format:
        2024-02-27 [transaction-id] Description
            Assets:Bank    100.00 CNY
            Income:Salary  -100.00 CNY

    Args:
        transaction: Transaction instance to convert

    Returns:
        String formatted as hledger journal entry
    """
    # Format the date
    date_str = dt.datetime.fromisoformat(transaction.timestamp).strftime("%Y-%m-%d")

    # Build transaction header
    id_part = f" [{transaction.transaction_id}]" if transaction.transaction_id else ""
    description = transaction.description
    if transaction.details:
        description += f" ({transaction.details})"

    header = f"{date_str}{id_part} {description}"

    # Get account pair based on transaction type
    debit_account, credit_account = _get_account_pair(transaction)

    # Format posting lines
    # For hledger, one posting is positive (increase), one is negative (decrease)
    amount = transaction.amount
    currency = transaction.currency.value  # Get the currency string value

    debit_line = f"    {debit_account:<40} {amount:>12.2f} {currency}"
    credit_line = f"    {credit_account:<40} {-amount:>12.2f} {currency}"

    return f"{header}\n{debit_line}\n{credit_line}"


def transactions_to_journal(transactions: list[Transaction]) -> str:
    """
    Convert a list of Transaction instances to hledger journal format.

    Args:
        transactions: List of Transaction instances

    Returns:
        String formatted as complete hledger journal
    """
    entries = [data_model_to_hledger(t) for t in transactions]
    return "\n\n".join(entries)


def validate_transaction_for_hledger(
    transaction: Transaction,
) -> Tuple[bool, Optional[str]]:
    """
    Validate if a transaction can be successfully converted to hledger format.

    Args:
        transaction: Transaction instance to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check required fields
    if not transaction.timestamp:
        return False, "Transaction must have a timestamp"

    if not transaction.description:
        return False, "Transaction must have a description"

    if transaction.amount is None or transaction.amount == 0:
        return False, "Transaction must have a non-zero amount"

    # Try parsing the timestamp
    try:
        dt.datetime.fromisoformat(transaction.timestamp)
    except ValueError:
        return False, f"Invalid timestamp format: {transaction.timestamp}"

    return True, None


def write_journal_file(
    transactions: list[Transaction],
    output_path: str | Path,
    validate: bool = True,
) -> None:
    """
    Write transactions to a hledger journal file.

    Args:
        transactions: List of Transaction instances
        output_path: Path where to write the journal file
        validate: Whether to validate transactions before writing

    Raises:
        ValueError: If validation fails
    """
    if validate:
        for i, transaction in enumerate(transactions):
            is_valid, error_msg = validate_transaction_for_hledger(transaction)
            if not is_valid:
                raise ValueError(f"Transaction {i} validation failed: {error_msg}")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    journal_content = transactions_to_journal(transactions)
    output_path.write_text(journal_content, encoding="utf-8")


def append_journal_file(
    transactions: list[Transaction],
    journal_path: str | Path,
    validate: bool = True,
) -> None:
    """
    Append transactions to an existing hledger journal file.

    Args:
        transactions: List of Transaction instances
        journal_path: Path to the journal file
        validate: Whether to validate transactions before appending

    Raises:
        ValueError: If validation fails
    """
    if validate:
        for i, transaction in enumerate(transactions):
            is_valid, error_msg = validate_transaction_for_hledger(transaction)
            if not is_valid:
                raise ValueError(f"Transaction {i} validation failed: {error_msg}")

    journal_path = Path(journal_path)
    journal_content = transactions_to_journal(transactions)

    with open(journal_path, "a", encoding="utf-8") as f:
        if journal_path.stat().st_size > 0:
            f.write("\n\n")
        f.write(journal_content)


def read_journal_file(journal_path: str | Path) -> str:
    """
    Read the content of a hledger journal file.

    Args:
        journal_path: Path to the journal file

    Returns:
        Content of the journal file
    """
    return Path(journal_path).read_text(encoding="utf-8")


def get_existing_transaction_ids(journal_path: str | Path) -> set[str]:
    """
    Extract all existing transaction IDs from a journal file using text search.
    
    This function searches for transaction IDs in the format [transaction-id]
    in hledger entries without parsing the full journal structure.
    
    Args:
        journal_path: Path to the journal file
        
    Returns:
        Set of existing transaction IDs
    """
    journal_path = Path(journal_path)
    
    if not journal_path.exists():
        return set()
    
    journal_content = journal_path.read_text(encoding="utf-8")
    
    # Match pattern: [UUID or any transaction ID]
    # Pattern matches [some-id-here] format
    pattern = r"\[([^\]]+)\]"
    matches = re.findall(pattern, journal_content)
    
    return set(matches)


def filter_duplicate_transactions(
    transactions: list[Transaction],
    journal_path: str | Path | None = None,
    existing_ids: set[str] | None = None,
) -> Tuple[list[Transaction], int]:
    """
    Filter out transactions that already exist in the journal.
    
    Args:
        transactions: List of transactions to filter
        journal_path: Path to the journal file (used if existing_ids not provided)
        existing_ids: Set of existing transaction IDs (optional, for efficiency)
        
    Returns:
        Tuple of (filtered_transactions, duplicate_count)
    """
    # Get existing IDs from journal if not provided
    if existing_ids is None:
        if journal_path is None:
            existing_ids = set()
        else:
            existing_ids = get_existing_transaction_ids(journal_path)
    
    # Filter out duplicates
    filtered = []
    duplicate_count = 0
    
    for transaction in transactions:
        if transaction.transaction_id not in existing_ids:
            filtered.append(transaction)
        else:
            duplicate_count += 1
    
    return filtered, duplicate_count

