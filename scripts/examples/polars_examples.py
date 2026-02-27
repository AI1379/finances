"""
示例：使用Polars DataFrame处理Alipay交易数据（与输入格式解耦）
"""

from pathlib import Path
import polars as pl
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.alipay_csv_parser import (
    AlipayCSVParser,
    parse_alipay_csv,
    parse_alipay_xlsx,
    parse_alipay_dataframe,
)
from core.hledger_bridge import write_journal_file


# ============================================================================
# 示例1：使用parse_alipay_csv便捷函数（最简单）
# ============================================================================
def example1_simple_csv():
    """最简单的方式：直接解析CSV文件"""
    print("示例1：简单的CSV解析")
    print("=" * 60)

    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    transactions = parse_alipay_csv(csv_file)

    print(f"✓ 解析了 {len(transactions)} 条交易\n")


# ============================================================================
# 示例2：使用Polars读取CSV，然后传递DataFrame
# ============================================================================
def example2_dataframe_from_csv():
    """使用Polars读取CSV，获得DataFrame后再处理"""
    print("示例2：先用Polars读取CSV，再处理DataFrame")
    print("=" * 60)

    csv_file = Path("支付宝交易明细(20250912-20251012).csv")

    # 使用Polars读取CSV
    df = pl.read_csv(csv_file, encoding="utf-8")
    print(f"✓ Polars读取的DataFrame形状: {df.shape}")
    print(f"  列: {df.columns}\n")

    # 直接传递DataFrame给解析器
    parser = AlipayCSVParser()
    transactions = parser.parse_dataframe(df)

    print(f"✓ 解析了 {len(transactions)} 条交易\n")


# ============================================================================
# 示例3：在处理前过滤DataFrame
# ============================================================================
def example3_filter_before_parse():
    """在解析前用Polars过滤数据"""
    print("示例3：在Polars中先过滤，再解析")
    print("=" * 60)

    csv_file = Path("支付宝交易明细(20250912-20251012).csv")

    # 使用Polars读取和过滤
    df = pl.read_csv(csv_file, encoding="utf-8")

    # 只保留支出大于等于10元的交易
    df_filtered = df.filter((pl.col("收/支") == "支出") & (pl.col("金额") >= 10.0))

    print(f"原始交易数: {df.shape[0]}")
    print(f"过滤后交易数: {df_filtered.shape[0]}")
    print(f"(保留支出 >= 10元的交易)\n")

    # 解析过滤后的DataFrame
    parser = AlipayCSVParser()
    transactions = parser.parse_dataframe(df_filtered)

    print(f"✓ 解析了 {len(transactions)} 条交易")
    total = sum(t.amount for t in transactions)
    print(f"✓ 总金额: {total:.2f} CNY\n")


# ============================================================================
# 示例4：按分类分组处理
# ============================================================================
def example4_group_by_category():
    """使用Polars按分类分组处理"""
    print("示例4：按分类分组，分别处理")
    print("=" * 60)

    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    df = pl.read_csv(csv_file, encoding="utf-8")

    # 获取所有唯一的分类
    categories = df.select(pl.col("交易分类").unique()).to_series().to_list()
    print(f"交易分类数: {len(categories)}")
    print(f"分类: {categories}\n")

    # 为每个分类生成单独的journal
    for category in categories:
        if not category or category == "":
            continue

        df_cat = df.filter(pl.col("交易分类") == category)
        transactions = parse_alipay_dataframe(df_cat)

        if transactions:
            total = sum(t.amount for t in transactions)
            print(
                f"  {category:<20} {len(transactions):>3} 条交易  总计: {total:>8.2f} CNY"
            )


# ============================================================================
# 示例5：支持多个源文件合并
# ============================================================================
def example5_merge_multiple_csv():
    """合并多个CSV文件"""
    print("示例5：合并多个CSV文件")
    print("=" * 60)

    csv_file = Path("支付宝交易明细(20250912-20251012).csv")

    # 假设有多个CSV文件（这里我们重复读取同一个文件作为示例）
    all_dfs = []

    if csv_file.exists():
        df = pl.read_csv(csv_file, encoding="utf-8")
        all_dfs.append(df)
        all_dfs.append(df)  # 示例：假设有两个文件

    # 合并所有DataFrame
    merged_df = pl.concat(all_dfs)
    print(f"合并后的行数: {merged_df.shape[0]}")
    print(f"(原始文件各68行，合并后136行)\n")

    transactions = parse_alipay_dataframe(merged_df)
    print(f"✓ 解析了 {len(transactions)} 条交易\n")


# ============================================================================
# 示例6：数据清理和转换
# ============================================================================
def example6_data_cleaning():
    """使用Polars进行数据清理和转换"""
    print("示例6：数据清理和转换")
    print("=" * 60)

    csv_file = Path("支付宝交易明细(20250912-20251012).csv")
    df = pl.read_csv(csv_file, encoding="utf-8")

    # 显示原始数据统计
    print("原始数据统计:")
    print(f"  总行数: {df.shape[0]}")
    print(f"  空值检查:")

    for col in ["交易时间", "金额", "交易对方"]:
        null_count = df.select(pl.col(col).is_null().sum()).item()
        print(f"    {col}: {null_count} 个空值")

    # 数据类型检查
    print(f"\n金额数据类型: {df.select('金额').dtypes[0]}")
    print(f"金额统计:")
    stats = df.select(
        pl.col("金额").max().alias("最大"),
        pl.col("金额").min().alias("最小"),
        pl.col("金额").mean().alias("平均"),
        pl.col("金额").sum().alias("总计"),
    )
    print(stats)
    print()


# ============================================================================
# 示例7：支持XLSX格式（需要openpyxl）
# ============================================================================
def example7_xlsx_support():
    """展示如何支持XLSX格式"""
    print("示例7：XLSX格式支持")
    print("=" * 60)
    print("注: XLSX需要额外安装 openpyxl 或 xlsxwriter")
    print("  pip install openpyxl\n")
    print("用法示例:")
    print("  from alipay_csv_parser import parse_alipay_xlsx")
    print(
        "  transactions = parse_alipay_xlsx('支付宝交易明细.xlsx', sheet_name='Sheet1')"
    )
    print()


# ============================================================================
# 示例8：直接构造DataFrame处理
# ============================================================================
def example8_custom_dataframe():
    """从自己的数据源构造DataFrame"""
    print("示例8：自定义数据源")
    print("=" * 60)

    # 从自己的DataFrame构造
    custom_data = {
        "交易时间": ["2025-10-12 10:30:00", "2025-10-11 15:45:00"],
        "交易分类": ["日用百货", "文化休闲"],
        "交易对方": ["店铺A", "网站B"],
        "对方账号": ["a@example.com", "b@example.com"],
        "商品说明": ["购买商品", "会员费"],
        "收/支": ["支出", "支出"],
        "金额": [50.5, 29.9],
        "收/付款方式": ["余额宝", "中国银行储蓄卡(8017)"],
        "交易状态": ["成功", "成功"],
        "交易订单号": ["ORDER001", "ORDER002"],
        "商家订单号": ["MER001", "MER002"],
        "备注": ["", ""],
    }

    df = pl.DataFrame(custom_data)
    print("自定义DataFrame:")
    print(df)
    print()

    transactions = parse_alipay_dataframe(df)
    print(f"✓ 解析了 {len(transactions)} 条交易")
    for t in transactions:
        print(f"  {t.timestamp} | {t.description} | {t.amount}")
    print()


# ============================================================================
# 示例9：与hledger集成
# ============================================================================
def example9_full_workflow():
    """从CSV到hledger的完整工作流"""
    print("示例9：完整工作流（CSV → DataFrame → Transaction → hledger）")
    print("=" * 60)

    csv_file = Path("支付宝交易明细(20250912-20251012).csv")

    # Step 1: 使用Polars读取
    df = pl.read_csv(csv_file, encoding="utf-8")
    print(f"✓ Step 1: 用Polars读取CSV - {df.shape[0]} 行")

    # Step 2: 数据过滤和清理
    df_cleaned = df.filter(pl.col("金额") > 0)
    print(f"✓ Step 2: 数据清理 - {df_cleaned.shape[0]} 行（去除零金额）")

    # Step 3: 转换为Transaction模型
    transactions = parse_alipay_dataframe(df_cleaned)
    print(f"✓ Step 3: 转换为Transaction - {len(transactions)} 条交易")

    # Step 4: 写入hledger日志
    output_file = Path("polars_import.journal")
    write_journal_file(transactions, output_file, validate=True)
    print(f"✓ Step 4: 生成hledger日志 - {output_file}")
    print()


# ============================================================================
# 运行所有示例
# ============================================================================
if __name__ == "__main__":
    print("Alipay Polars处理示例")
    print("=" * 70)
    print()

    example1_simple_csv()
    example2_dataframe_from_csv()
    example3_filter_before_parse()
    example4_group_by_category()
    example5_merge_multiple_csv()
    example6_data_cleaning()
    example7_xlsx_support()
    example8_custom_dataframe()
    example9_full_workflow()

    print("=" * 70)
    print("所有示例完成！")
