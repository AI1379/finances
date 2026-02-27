"""
Parser for Alipay transaction exports.
Converts Alipay transaction data to Transaction pydantic models using Polars.
Supports any input format (CSV, XLSX, etc.) via Polars DataFrame.

Note: This parser preserves original Alipay categories and payment methods.
Special cases are detected based on transaction content (e.g., 余额宝收益, 花呗).
"""

from pathlib import Path
from datetime import datetime
from typing import List, Optional, Tuple
import polars as pl
from .data_models import Transaction, TransactionType, Currency


class AlipayCSVParser:
    """Parser for Alipay transaction data using Polars DataFrame"""

    TRANSACTION_ID_PREFIX = "ALIPAY-"  # Prefix for transaction IDs to ensure uniqueness

    def __init__(self):
        self.transactions: List[Transaction] = []
        self.df: Optional[pl.DataFrame] = None

    def _parse_amount(self, amount: float) -> float:
        """Parse/validate amount value"""
        if amount is None:
            return 0.0
        try:
            return float(amount)
        except (ValueError, TypeError):
            return 0.0

    def _detect_special_cases(
        self, income_expense: str, category: str, product_desc: str, counterparty: str
    ) -> Tuple[str, str]:
        """
        Detect special cases and adjust transaction type and category accordingly.

        Special cases:
        - 余额宝收益/利息 → treated as INCOME, not TRANSFER
        - 花呗 (AntPay/Huabei) → recognized as credit card-like account

        Returns:
            Tuple of (adjusted_income_expense, adjusted_category)
        """
        product_desc = str(product_desc).lower() if product_desc else ""
        category = str(category).lower() if category else ""
        counterparty = str(counterparty).lower() if counterparty else ""

        # 余额宝收益/利息 → 识别为收入
        if any(
            keyword in product_desc
            for keyword in ["余额宝", "收益", "利息", "理财产品成熟", "活期宝"]
        ):
            # 虽然在支付宝中标记为"不计收支"，但实际是收入
            return "收入", "余额宝"

        # 花呗相关交易
        if any(
            keyword in counterparty or keyword in product_desc
            for keyword in [
                "花呗",
                "蚂蚁花呗",
                "huabei",
                "antpay",
                "花呗分期",
                "花呗账单",
            ]
        ):
            # 花呗本身作为账户处理，而不是支出
            if "还款" in product_desc or "扣款" in product_desc:
                # 还花呗账单 → 支出/转账
                return income_expense, "花呗还款"
            elif "分期" in product_desc:
                # 花呗分期 → 支出
                return "支出", "花呗分期"
            else:
                # 花呗账单、各类转入转出
                return income_expense, "花呗"

        # 转账红包相关
        if any(
            keyword in category for keyword in ["转账", "红包", "转账红包", "账户转账"]
        ):
            return income_expense, category

        # 保留原始状态
        return income_expense, category

    def _get_transaction_type(
        self,
        income_expense: str,
        category: str,
        product_desc: str = "",
        counterparty: str = "",
    ) -> str:
        """Determine transaction type from Alipay fields - returns string for Polars operation"""
        if not isinstance(income_expense, str):
            income_expense = str(income_expense)

        income_expense = income_expense.strip()

        # 先检查特殊情况
        adjusted_income_expense, _ = self._detect_special_cases(
            income_expense, category, product_desc, counterparty
        )
        income_expense = adjusted_income_expense

        if income_expense == "收入":
            return TransactionType.INCOME.value
        elif income_expense == "支出":
            return TransactionType.EXPENSE.value
        elif income_expense == "不计收支" or income_expense == "转账":
            return TransactionType.TRANSFER.value
        else:
            return TransactionType.EXPENSE.value

    def _get_category(self, alipay_category: str) -> str:
        """
        Get category name - preserves original Alipay category.
        Does not apply mapping, returns the original category as-is.
        """
        if not isinstance(alipay_category, str):
            alipay_category = str(alipay_category)

        alipay_category = alipay_category.strip()
        return alipay_category if alipay_category else "Uncategorized"

    def _get_account(self, payment_method: str) -> str:
        """
        Get account name - preserves original payment method name.
        Does not apply mapping, returns the original method as-is.
        """
        if payment_method is None or not isinstance(payment_method, str):
            payment_method = str(payment_method) if payment_method else ""

        payment_method = payment_method.strip()
        if not payment_method:
            return "Alipay"
        return payment_method

    def _parse_timestamp(self, timestamp_str: str) -> str:
        """Parse Alipay timestamp to ISO 8601 format"""
        try:
            if not isinstance(timestamp_str, str):
                timestamp_str = str(timestamp_str)
            # Alipay format: "2025-10-12 18:24:53"
            dt = datetime.strptime(timestamp_str.strip(), "%Y-%m-%d %H:%M:%S")
            return dt.isoformat()
        except (ValueError, TypeError):
            # Fallback to current time if parsing fails
            return datetime.now().isoformat()

    def _build_description(
        self,
        counterparty: str,
        product_description: str,
        status: str = "",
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
            if product_description:
                return f"{counterparty}: {product_description}"
            return counterparty
        elif product_description:
            return product_description
        else:
            return "Alipay Transaction"

    def parse_dataframe(self, df: pl.DataFrame) -> List[Transaction]:
        """
        Parse a Polars DataFrame containing Alipay transaction data and convert to Transaction models.

        Expected columns:
        - 交易时间 (timestamp)
        - 交易分类 (category)
        - 交易对方 (counterparty)
        - 商品说明 (product description)
        - 收/支 (income/expense indicator)
        - 金额 (amount)
        - 收/付款方式 (payment method)
        - 交易订单号 (transaction id)

        Args:
            df: Polars DataFrame with Alipay transaction data

        Returns:
            List of Transaction objects
        """
        self.transactions = []
        self.df = df.clone()

        # Data cleaning and validation
        df = df.with_columns(
            [
                pl.col("金额").fill_null(0.0).cast(pl.Float64),
                pl.col("收/支").fill_null("").cast(pl.Utf8),
            ]
        )

        # Convert each row to Transaction object
        for row in df.iter_rows(named=True):
            try:
                amount = self._parse_amount(row.get("金额", 0))
                income_expense = str(row.get("收/支", "")).strip()
                timestamp = self._parse_timestamp(str(row.get("交易时间", "")))
                counterparty = str(row.get("交易对方", "Unknown"))
                product_desc = str(row.get("商品说明", ""))
                category_str = str(row.get("交易分类", "Uncategorized"))
                payment_method = row.get("收/付款方式", "")
                transaction_id = str(row.get("交易订单号", "")).strip()

                # Skip zero-amount transactions that are not special cases
                if amount == 0:
                    _, adjusted_category = self._detect_special_cases(
                        income_expense, category_str, product_desc, counterparty
                    )
                    # Only keep if it's a special case (余额宝收益等)
                    if adjusted_category == category_str:
                        # Not a special case, skip
                        continue

                # Detect special cases and adjust
                adjusted_income_expense, adjusted_category = self._detect_special_cases(
                    income_expense, category_str, product_desc, counterparty
                )

                trans_type_str = self._get_transaction_type(
                    adjusted_income_expense, category_str, product_desc, counterparty
                )
                trans_type = TransactionType(trans_type_str)

                description = self._build_description(
                    counterparty, product_desc, row.get("交易状态", "")
                )

                transaction = Transaction(
                    timestamp=timestamp,
                    description=description,
                    details=product_desc if product_desc else None,
                    counterparty=counterparty if counterparty != "/" else "Unknown",
                    amount=amount,
                    currency=Currency.CNY,
                    trans_type=trans_type,
                    category=adjusted_category
                    if adjusted_category != category_str
                    else self._get_category(category_str),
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
        Parse an Alipay CSV export file and convert to Transaction models.

        Args:
            csv_path: Path to the CSV file

        Returns:
            List of Transaction objects
        """
        csv_path = Path(csv_path)

        if not csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        # Read CSV using Polars
        df = pl.read_csv(csv_path, encoding="utf-8")

        return self.parse_dataframe(df)

    def parse_xlsx(
        self, xlsx_path: str | Path, sheet_name: str = "Sheet1"
    ) -> List[Transaction]:
        """
        Parse an Alipay XLSX export file and convert to Transaction models.

        Args:
            xlsx_path: Path to the XLSX file
            sheet_name: Name of the sheet to read (default: "Sheet1")

        Returns:
            List of Transaction objects
        """
        xlsx_path = Path(xlsx_path)

        if not xlsx_path.exists():
            raise FileNotFoundError(f"XLSX file not found: {xlsx_path}")

        # Read XLSX using Polars
        df = pl.read_excel(xlsx_path, sheet_name=sheet_name)

        return self.parse_dataframe(df)

    def get_transactions(self) -> List[Transaction]:
        """Get the list of parsed transactions"""
        return self.transactions


def parse_alipay_csv(csv_path: str | Path) -> List[Transaction]:
    """
    Convenience function to parse Alipay CSV file.

    Args:
        csv_path: Path to the CSV file

    Returns:
        List of Transaction objects
    """
    parser = AlipayCSVParser()
    return parser.parse_csv(csv_path)


def parse_alipay_xlsx(
    xlsx_path: str | Path, sheet_name: str = "Sheet1"
) -> List[Transaction]:
    """
    Convenience function to parse Alipay XLSX file.

    Args:
        xlsx_path: Path to the XLSX file
        sheet_name: Name of the sheet to read (default: "Sheet1")

    Returns:
        List of Transaction objects
    """
    parser = AlipayCSVParser()
    return parser.parse_xlsx(xlsx_path, sheet_name=sheet_name)


def parse_alipay_dataframe(df: pl.DataFrame) -> List[Transaction]:
    """
    Convenience function to parse a Polars DataFrame with Alipay transaction data.

    Args:
        df: Polars DataFrame with Alipay transaction data

    Returns:
        List of Transaction objects
    """
    parser = AlipayCSVParser()
    return parser.parse_dataframe(df)
