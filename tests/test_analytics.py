from io import BytesIO
import numpy as np
import pandas as pd
import pytest
from analytics import (REQUIRED, csv_bytes, filter_data, keyword_counts, make_demo,
                       read_csv, summarize, validate_data)


def small():
    return pd.DataFrame({"日期": ["2025-01-01", "2025-01-02"], "地区": ["华东", "华南"],
                         "品类": ["家居", "食品"], "销售额": [100, 900],
                         "成本": [50, 810], "订单量": [1, 9]})


def test_demo_is_reproducible_and_complete():
    a, b = make_demo(), make_demo()
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 5840
    assert a["日期"].nunique() == 365
    assert not a.duplicated(["日期", "地区", "品类"]).any()
    assert np.isfinite(a["销售额"]).all()


def test_weighted_margin_and_average_order_value():
    df, _ = validate_data(small())
    df["全部"] = "全部"
    row = summarize(df, "全部").iloc[0]
    assert row["销售额"] == 1000
    assert row["毛利"] == 140
    assert row["毛利率"] == pytest.approx(14)  # not the mean of 50% and 10%
    assert row["客单价"] == 100


@pytest.mark.parametrize("column,value", [("销售额", -1), ("成本", float("inf")),
    ("订单量", 1.5), ("日期", "not-a-date"), ("地区", " "), ("品类", None)])
def test_invalid_values_rejected(column, value):
    df = small()
    df[column] = df[column].astype(object)
    df.loc[0, column] = value
    with pytest.raises(ValueError):
        validate_data(df)


def test_duplicates_retained_and_reported():
    df = pd.concat([small(), small().iloc[:1]], ignore_index=True)
    out, report = validate_data(df)
    assert len(out) == 3
    assert report["duplicate_keys"] == 2


def test_zero_denominator_and_negative_profit():
    df = small()
    df.loc[0, ["销售额", "订单量"]] = 0
    out, _ = validate_data(df)
    row = summarize(out, "地区").query("地区 == '华东'").iloc[0]
    assert row["毛利"] == -50
    assert pd.isna(row["毛利率"]) and pd.isna(row["客单价"])


def test_csv_round_trip_encodings_and_missing_optional_comment():
    df = small()
    for encoding in ["utf-8-sig", "gb18030"]:
        result, _ = read_csv(df.to_csv(index=False).encode(encoding))
        assert len(result) == 2 and result["评论"].eq("").all()
    result, _ = read_csv(csv_bytes(make_demo().head(8)))
    assert len(result) == 8


def test_empty_and_missing_columns_rejected():
    for content in [b"", b"a,b\n1,2", small().head(0).to_csv(index=False).encode()]:
        with pytest.raises(ValueError):
            read_csv(content)


def test_filter_is_inclusive_and_empty_selection_is_empty():
    df, _ = validate_data(small())
    assert len(filter_data(df, "2025-01-01", "2025-01-01", ["华东"], ["家居"])) == 1
    assert filter_data(df, "2025-01-01", "2025-01-02", [], ["家居"]).empty


def test_keywords_count_records_not_occurrences():
    out = keyword_counts(pd.Series(["物流物流物流，质量好", "物流慢", "没有匹配"]))
    assert out.set_index("关键词").loc["物流", "提及记录数"] == 2


def test_export_neutralizes_formulas():
    df = small()
    df["评论"] = ["=1+1", "@SUM(A1)"]
    exported = pd.read_csv(BytesIO(csv_bytes(df)), encoding="utf-8-sig")
    assert exported["评论"].str.startswith("'").all()
