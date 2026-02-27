"""
Parser for WeChat Pay (微信支付) transaction exports.
Converts WeChat Pay transaction data to Transaction pydantic models using Polars.

Note: This parser preserves original WeChat Pay transaction types and payment methods.
WeChat Pay CSV has metadata headers that need to be skipped.
"""

from pathlib import Path
from datetime import datetime
from typing import List, Optional, Tuple
import polars as pl
from .data_models import Transaction, TransactionType, Currency


class WechatPayCSVParser:
    """Parser for WeChat Pay transaction data using Polars DataFrame"""

    TRANSACTION_ID_PREFIX = "WX-"

    def __init__(self):
        self.transactions: List[Transaction] = []
        self.df: Optional[pl.DataFrame] = None

    def _skip_metadata_lines(self, file_path: Path) -> int:
        """
        WeChat Pay CSV has metadata headers that need to be skipped.
        Returns the line number where actual data starts (0-indexed).

        Example metadata:
        微信支付账单明细
        微信昵称：[Arendellian13]
        起始时间：[2025-10-01 00:00:00] 终止时间：[2025-10-08 23:59:59]
        导出类型：[全部]
        导出时间：[2025-10-08 20:49:38]

        共25笔记录
        收入：2笔 680.00元
        支出：22笔 518.26元
        中性交易：1笔 200.00元
        注：
        1. 充值/提现/理财通购买/零钱通存取/信用卡还款等交易，将计入中性交易
        2. 若交易记录明细无有效内容，则代表该时间段内此微信号无交易。
        3. 本明细仅供个人对账使用

        ----------------------微信支付账单明细列表--------------------
        交易时间,交易类型,交易对方,商品,收/支,金额(元),支付方式,当前状态,交易单号,商户单号,备注
        """
        with open(file_path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                # The header row contains "交易时间" which indicates the start of data
                if "交易时间" in line:
                    return i

        # If no header found, assume data starts at line 0
        return 0

    def _parse_amount(self, amount_str) -> float:
        """Parse amount value, handling ¥ prefix"""
        if amount_str is None:
            return 0.0

        try:
            # Convert to string and remove ¥ symbol if present
            amount_str = str(amount_str).strip()
            if amount_str.startswith("¥"):
                amount_str = amount_str[1:].strip()
            return float(amount_str)
        except (ValueError, TypeError):
            return 0.0

    def _detect_special_cases(
        self, income_expense: str, trans_type: str, product_desc: str, counterparty: str
    ) -> Tuple[str, str]:
        """
        Detect special cases and adjust transaction type and category accordingly.

        Special cases for WeChat Pay:
        - 充值/提现 → TRANSFER
        - 零钱通 → recognizes WeChat account types
        - 转账/红包 → TRANSFER

        Returns:
            Tuple of (adjusted_income_expense, adjusted_category)
        """
        product_desc = str(product_desc).lower() if product_desc else ""
        trans_type = str(trans_type).lower() if trans_type else ""
        counterparty = str(counterparty).lower() if counterparty else ""

        # 充值/提现
        if any(
            keyword in trans_type or keyword in product_desc
            for keyword in ["充值", "提现", "零钱通", "理财通", "信用卡还款"]
        ):
            return "中性交易", "账户操作"

        # 转账/红包
        if any(
            keyword in trans_type or keyword in product_desc
            for keyword in ["转账", "红包", "转账红包"]
        ):
            return income_expense, trans_type

        # 保留原始状态
        return income_expense, trans_type

    def _get_transaction_type(
        self,
        income_expense: str,
        trans_type: str,
        product_desc: str = "",
        counterparty: str = "",
    ) -> str:
        """Determine transaction type from WeChat Pay fields"""
        if not isinstance(income_expense, str):
            income_expense = str(income_expense)

        income_expense = income_expense.strip()

        # 先检查特殊情况
        adjusted_income_expense, _ = self._detect_special_cases(
            income_expense, trans_type, product_desc, counterparty
        )
        income_expense = adjusted_income_expense

        if income_expense == "收入":
            return TransactionType.INCOME.value
        elif income_expense == "支出":
            return TransactionType.EXPENSE.value
        elif income_expense == "中性交易" or income_expense == "转账":
            return TransactionType.TRANSFER.value
        else:
            return TransactionType.EXPENSE.value

    def _get_category(self, wechat_type: str) -> str:
        """
        Get category name - preserves original WeChat Pay transaction type.
        Does not apply mapping, returns the original type as-is.
        """
        if not isinstance(wechat_type, str):
            wechat_type = str(wechat_type)

        wechat_type = wechat_type.strip()
        return wechat_type if wechat_type else "Uncategorized"

    def _get_account(self, payment_method: str) -> str:
        """
        Get account name - preserves original payment method name.
        Maps WeChat Pay specific methods.
        """
        if payment_method is None or not isinstance(payment_method, str):
            payment_method = str(payment_method) if payment_method else ""

        payment_method = payment_method.strip()

        # Map to standardized account names
        method_lower = payment_method.lower()
        if "零钱" in payment_method or "余额" in payment_method:
            return "微信零钱"
        elif "银行卡" in payment_method:
            return "银行卡"
        elif "理财" in payment_method or "零钱通" in payment_method:
            return "理财账户"
        elif not payment_method:
            return "WeChat"

        return payment_method

    def _parse_timestamp(self, timestamp_str: str) -> str:
        """Parse WeChat Pay timestamp to ISO 8601 format"""
        try:
            if not isinstance(timestamp_str, str):
                timestamp_str = str(timestamp_str)
            # WeChat Pay format: "2025-10-08 17:58:53"
            dt = datetime.strptime(timestamp_str.strip(), "%Y-%m-%d %H:%M:%S")
            return dt.isoformat()
        except (ValueError, TypeError):
            # Fallback to current time if parsing fails
            return datetime.now().isoformat()

    def _build_description(
        self,
        counterparty: str,
        product_description: str,
        trans_type: str = "",
    ) -> str:
        """Build a concise description from transaction details"""
        if not isinstance(counterparty, str):
            counterparty = str(counterparty) if counterparty else ""
        if not isinstance(product_description, str):
            product_description = (
                str(product_description) if product_description else ""
            )

        counterparty = counterparty.strip()
        product_description = product_description.strip()

        if counterparty and counterparty != "/":
            if product_description and product_description != "/":
                return f"{counterparty}: {product_description}"
            return counterparty
        elif product_description and product_description != "/":
            return product_description
        elif trans_type:
            return trans_type
        else:
            return "WeChat Pay Transaction"

    def parse_dataframe(self, df: pl.DataFrame) -> List[Transaction]:
        """
        Parse a Polars DataFrame containing WeChat Pay transaction data and convert to Transaction models.

        Expected columns:
        - 交易时间 (timestamp)
        - 交易类型 (transaction type)
        - 交易对方 (counterparty)
        - 商品 (product description)
        - 收/支 (income/expense indicator)
        - 金额(元) (amount)
        - 支付方式 (payment method)
        - 当前状态 (status)
        - 交易单号 (transaction id)
        - 商户单号 (merchant id)
        - 备注 (remarks)

        Args:
            df: Polars DataFrame with WeChat Pay transaction data

        Returns:
            List of Transaction objects
        """
        self.transactions = []
        self.df = df.clone()

        # Data cleaning and validation - fill nulls but don't force type conversion
        df = df.with_columns(
            [
                pl.col("收/支").fill_null("").cast(pl.Utf8),
            ]
        )

        # Convert each row to Transaction object
        for row in df.iter_rows(named=True):
            try:
                amount = self._parse_amount(row.get("金额(元)", 0))
                income_expense = str(row.get("收/支", "")).strip()
                timestamp = self._parse_timestamp(str(row.get("交易时间", "")))
                counterparty = str(row.get("交易对方", "Unknown"))
                product_desc = str(row.get("商品", ""))
                trans_type_str = str(row.get("交易类型", "商户消费"))
                payment_method = row.get("支付方式", "")
                transaction_id = str(row.get("交易单号", "")).strip()

                # Skip zero-amount transactions that are not special cases
                if amount == 0:
                    _, adjusted_category = self._detect_special_cases(
                        income_expense, trans_type_str, product_desc, counterparty
                    )
                    # Only keep if it's a special case
                    if adjusted_category == trans_type_str:
                        # Not a special case, skip
                        continue

                # Detect special cases and adjust
                adjusted_income_expense, adjusted_category = self._detect_special_cases(
                    income_expense, trans_type_str, product_desc, counterparty
                )

                trans_type = self._get_transaction_type(
                    adjusted_income_expense, trans_type_str, product_desc, counterparty
                )
                trans_type_enum = TransactionType(trans_type)

                description = self._build_description(
                    counterparty, product_desc, trans_type_str
                )

                transaction = Transaction(
                    timestamp=timestamp,
                    description=description,
                    details=product_desc
                    if product_desc and product_desc != "/"
                    else None,
                    counterparty=counterparty if counterparty != "/" else "Unknown",
                    amount=amount,
                    currency=Currency.CNY,
                    trans_type=trans_type_enum,
                    category=adjusted_category
                    if adjusted_category != trans_type_str
                    else self._get_category(trans_type_str),
                    account=self._get_account(payment_method),
                    transaction_id=self.TRANSACTION_ID_PREFIX + transaction_id,
                )

                self.transactions.append(transaction)
            except Exception as e:
                # Log but skip problematic rows
                print(f"Warning: Failed to parse row - {e}")
                continue

        return self.transactions

    def parse_csv(self, csv_path: str | Path) -> List[Transaction]:
        """
        Parse a WeChat Pay CSV export file and convert to Transaction models.

        WeChat Pay CSV files have metadata headers that will be automatically skipped.

        Args:
            csv_path: Path to the CSV file

        Returns:
            List of Transaction objects
        """
        csv_path = Path(csv_path)

        if not csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        # Skip metadata lines and read CSV using Polars
        skip_rows = self._skip_metadata_lines(csv_path)

        # Specify schema overrides to handle large transaction IDs as strings
        schema_overrides = {
            "交易单号": pl.Utf8,
            "商户单号": pl.Utf8,
            "金额(元)": pl.Utf8,  # Read as string initially to handle ¥ symbol
        }

        df = pl.read_csv(
            csv_path,
            encoding="utf-8",
            skip_rows=skip_rows,
            schema_overrides=schema_overrides,
        )

        return self.parse_dataframe(df)

    def parse_xlsx(
        self, xlsx_path: str | Path, sheet_name: Optional[str | int] = None
    ) -> List[Transaction]:
        """
        Parse a WeChat Pay XLSX export file and convert to Transaction models.

        WeChat Pay XLSX files have metadata headers that will be automatically skipped.

        Args:
            xlsx_path: Path to the XLSX file
            sheet_name: Name or index of the sheet to read (default: None to use first sheet)

        Returns:
            List of Transaction objects
        """
        xlsx_path = Path(xlsx_path)

        if not xlsx_path.exists():
            raise FileNotFoundError(f"XLSX file not found: {xlsx_path}")

        # Read XLSX using Polars
        # If sheet_name is None, polars will automatically use the first sheet
        df = pl.read_excel(xlsx_path, sheet_name=sheet_name) # type: ignore

        # WeChat XLSX has metadata in first 13 rows, header in row 14 (index 13)
        # First row is "微信支付账单明细", rows 1-12 are metadata
        # Row 13 (index 13) contains the actual column headers
        # We need to skip the first 13 rows and use row 13 as the new header

        if df.shape[0] > 13:
            # Get the header from row 13 (index 13)
            header_row = df.row(13)

            # Remove the first 14 rows (indices 0-13) to get just the data
            df_data = df[14:]

            # Create a new dataframe with proper column names
            # Map the header row values to column names
            new_columns = {}
            for i, col_name in enumerate(header_row):
                if col_name and col_name != "__UNNAMED__":
                    new_columns[df.columns[i]] = col_name
                else:
                    # For unnamed columns, keep the original name
                    pass

            # Rename columns
            df = df_data.rename(new_columns)

        return self.parse_dataframe(df)

    def get_transactions(self) -> List[Transaction]:
        """Get the list of parsed transactions"""
        return self.transactions


def parse_wechat_csv(csv_path: str | Path) -> List[Transaction]:
    """
    Convenience function to parse WeChat Pay CSV file.

    Args:
        csv_path: Path to the CSV file

    Returns:
        List of Transaction objects
    """
    parser = WechatPayCSVParser()
    return parser.parse_csv(csv_path)


def parse_wechat_xlsx(
    xlsx_path: str | Path, sheet_name: Optional[str | int] = None
) -> List[Transaction]:
    """
    Convenience function to parse WeChat Pay XLSX file.

    Args:
        xlsx_path: Path to the XLSX file
        sheet_name: Name or index of the sheet to read (default: None to use first sheet)

    Returns:
        List of Transaction objects
    """
    parser = WechatPayCSVParser()
    return parser.parse_xlsx(xlsx_path, sheet_name=sheet_name)


def parse_wechat_dataframe(df: pl.DataFrame) -> List[Transaction]:
    """
    Convenience function to parse a Polars DataFrame with WeChat Pay transaction data.

    Args:
        df: Polars DataFrame with WeChat Pay transaction data

    Returns:
        List of Transaction objects
    """
    parser = WechatPayCSVParser()
    return parser.parse_dataframe(df)
