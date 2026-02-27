"""
WeChat Pay CSV to hledger journal file converter
Uses the unified importer for consistent import behavior
"""

from .wx_csv_parser import parse_wechat_csv
from .base_importer import UnifiedImporter

# Create a unified importer instance for WeChat Pay
_importer = UnifiedImporter(
    csv_parser=parse_wechat_csv,
    import_type="WeChat Pay",
    default_filename="wechat_import.journal",
)

# Export the public interface
setup_argparse = _importer.setup_argparse
main = _importer.main


if __name__ == "__main__":
    parser = setup_argparse()
    args = parser.parse_args()
    success = main(args)
    exit(0 if success else 1)
