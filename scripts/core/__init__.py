"""
Core modules for transaction processing.

This package contains essential modules for parsing and converting
transaction exports (Alipay, WeChat Pay) to hledger journal format.
"""

from .data_models import Transaction, TransactionType, Currency
from .alipay_csv_parser import AlipayCSVParser, parse_alipay_csv, parse_alipay_xlsx, parse_alipay_dataframe
from .wx_csv_parser import WechatPayCSVParser, parse_wechat_csv, parse_wechat_xlsx, parse_wechat_dataframe
from .hledger_bridge import (
    data_model_to_hledger,
    transactions_to_journal,
    write_journal_file,
    append_journal_file,
    validate_transaction_for_hledger,
    read_journal_file,
)

__all__ = [
    # Data models
    "Transaction",
    "TransactionType",
    "Currency",
    # Alipay parser functions
    "AlipayCSVParser",
    "parse_alipay_csv",
    "parse_alipay_xlsx",
    "parse_alipay_dataframe",
    # WeChat Pay parser functions
    "WechatPayCSVParser",
    "parse_wechat_csv",
    "parse_wechat_xlsx",
    "parse_wechat_dataframe",
    # hledger bridge functions
    "data_model_to_hledger",
    "transactions_to_journal",
    "write_journal_file",
    "append_journal_file",
    "validate_transaction_for_hledger",
    "read_journal_file",
]
