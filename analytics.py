"""Data loading and analysis. No network requests and no persistent uploads."""
from __future__ import annotations

from io import BytesIO
import numpy as np
import pandas as pd

REQUIRED = ["日期", "地区", "品类", "销售额", "成本", "订单量"]
NUMERIC = ["销售额", "成本", "订单量"]
REGIONS = ["华东", "华南", "华北", "西南"]
CATEGORIES = ["数码家电", "服饰鞋包", "食品饮料", "家居生活"]
KEYWORDS = ["质量", "物流", "价格", "包装", "客服", "体验", "款式", "性价比"]
COMMENTS = [
    "质量很好，包装完整，物流也很快", "价格实惠，性价比很高，购物体验很好",
    "客服耐心，款式好看，质量不错", "包装有待改善，物流比较慢",
    "价格一般，整体体验还可以", "质量不错，物流准时，值得推荐",
    "款式普通，客服回复有点慢", "包装精致，性价比高，非常满意",
]


def make_demo() -> pd.DataFrame:
    """A fixed synthetic data set: one row per day, region and category."""
    rng = np.random.default_rng(42)
    dates = pd.date_range("2025-01-01", "2025-12-31")
    idx = pd.MultiIndex.from_product([dates, REGIONS, CATEGORIES], names=["日期", "地区", "品类"])
    df = idx.to_frame(index=False)
    day = df["日期"].dt.day_of_year.to_numpy()
    category_effect = df["品类"].map(dict(zip(CATEGORIES, [1.35, 1.08, 0.90, 0.78]))).to_numpy()
    region_effect = df["地区"].map(dict(zip(REGIONS, [1.28, 1.12, 0.96, 0.84]))).to_numpy()
    weekend = np.where(df["日期"].dt.day_of_week >= 5, 1.18, 1.0)
    campaign = np.where(((df["日期"].dt.month == 6) & (df["日期"].dt.day.between(15, 20))) |
                        ((df["日期"].dt.month == 11) & (df["日期"].dt.day.between(8, 13))), 1.8, 1.0)
    lam = 15 * category_effect * region_effect * weekend * campaign * (1 + day / 1200)
    df["订单量"] = rng.poisson(lam).clip(1)
    prices = df["品类"].map(dict(zip(CATEGORIES, [480, 235, 82, 158]))).to_numpy()
    df["销售额"] = np.round(df["订单量"] * prices * rng.uniform(0.82, 1.18, len(df)), 2)
    df["成本"] = np.round(df["销售额"] * rng.uniform(0.53, 0.81, len(df)), 2)
    df["评论"] = rng.choice(COMMENTS, len(df), p=[.21, .18, .14, .07, .09, .15, .06, .10])
    return validate_data(df)[0]


def validate_data(source: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Reject ambiguous or invalid input; never silently coerce bad numeric cells."""
    df = source.copy()
    df.columns = [str(c).strip().lstrip("\ufeff") for c in df.columns]
    if df.columns.duplicated().any():
        raise ValueError("列名存在重复，请确保每个字段只有一列。")
    missing = [c for c in REQUIRED if c not in df]
    if missing:
        raise ValueError("缺少必需列：" + "、".join(missing))
    if df.empty:
        raise ValueError("文件中没有数据记录。")
    if len(df) > 100_000:
        raise ValueError("最多支持 100,000 行，请先按日期、地区和品类汇总数据。")
    dates = pd.to_datetime(df["日期"], errors="coerce", format="mixed")
    if dates.isna().any():
        raise ValueError(f"日期列中有 {int(dates.isna().sum())} 个空值或无效日期，请使用 YYYY-MM-DD 格式。")
    try:
        df["日期"] = dates.dt.tz_localize(None).dt.normalize()
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("日期包含混合时区，请统一为 YYYY-MM-DD 格式。") from exc
    for col in ["地区", "品类"]:
        if df[col].isna().any() or df[col].astype(str).str.strip().eq("").any():
            raise ValueError(f"{col}列不能包含空值。")
        df[col] = df[col].astype(str).str.strip()
        if df[col].nunique() > 100:
            raise ValueError(f"{col}超过 100 个不同值，请先合并过细分类。")
    for col in NUMERIC:
        values = pd.to_numeric(df[col], errors="coerce")
        bad = values.isna() | ~np.isfinite(values) | (values < 0)
        if bad.any():
            raise ValueError(f"{col}列有 {int(bad.sum())} 个无效值，请填写非负有限数字，不要包含货币符号或千位分隔符。")
        df[col] = values.astype(float)
    if (df["订单量"] % 1 != 0).any():
        raise ValueError("订单量必须为非负整数。")
    if ((df["订单量"] == 0) & (df["销售额"] > 0)).any():
        raise ValueError("存在订单量为 0、销售额却大于 0 的记录，请核对后重新上传。")
    df["订单量"] = df["订单量"].astype("int64")
    if "评论" not in df:
        df["评论"] = ""
    df["评论"] = df["评论"].fillna("").astype(str)
    # Recalculate derived columns rather than trusting uploaded values.
    df["毛利"] = df["销售额"] - df["成本"]
    duplicate_keys = int(df.duplicated(["日期", "地区", "品类"], keep=False).sum())
    zero_order = int((df["订单量"] == 0).sum())
    df = df.sort_values(["日期", "地区", "品类"]).reset_index(drop=True)
    return df, {"rows": len(df), "duplicate_keys": duplicate_keys, "zero_order": zero_order}


def read_csv(content: bytes) -> tuple[pd.DataFrame, dict]:
    for encoding in ["utf-8-sig", "gb18030"]:
        try:
            return validate_data(pd.read_csv(BytesIO(content), encoding=encoding))
        except UnicodeDecodeError:
            continue
        except pd.errors.ParserError as exc:
            raise ValueError("CSV 格式不正确，请检查分隔符、引号和各行的列数。") from exc
        except pd.errors.EmptyDataError as exc:
            raise ValueError("上传的 CSV 是空文件。") from exc
    raise ValueError("文件编码无法识别，请另存为 UTF-8 CSV 后重试。")


def summarize(df: pd.DataFrame, by: str | list[str]) -> pd.DataFrame:
    out = df.groupby(by, as_index=False, observed=True)[["销售额", "成本", "订单量", "毛利"]].sum()
    out["毛利率"] = np.divide(out["毛利"], out["销售额"], out=np.full(len(out), np.nan), where=out["销售额"].to_numpy() != 0) * 100
    out["客单价"] = np.divide(out["销售额"], out["订单量"], out=np.full(len(out), np.nan), where=out["订单量"].to_numpy() != 0)
    return out


def filter_data(df: pd.DataFrame, start, end, regions: list[str], categories: list[str]) -> pd.DataFrame:
    return df.loc[df["日期"].between(pd.Timestamp(start), pd.Timestamp(end)) &
                  df["地区"].isin(regions) & df["品类"].isin(categories)].copy()


def keyword_counts(comments: pd.Series) -> pd.DataFrame:
    # One mention per record; this is dictionary matching, not a sentiment model.
    counts = [{"关键词": w, "提及记录数": int(comments.str.contains(w, regex=False, na=False).sum())} for w in KEYWORDS]
    return pd.DataFrame(counts).query("提及记录数 > 0").sort_values("提及记录数", ascending=True)


def csv_bytes(df: pd.DataFrame) -> bytes:
    out = df.copy()
    if "日期" in out:
        out["日期"] = pd.to_datetime(out["日期"]).dt.strftime("%Y-%m-%d")
    # Neutralize spreadsheet formulas in free-text cells on export.
    for col in out.columns:
        if pd.api.types.is_object_dtype(out[col]) or pd.api.types.is_string_dtype(out[col]):
            out[col] = out[col].map(lambda v: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v)
    return out.to_csv(index=False).encode("utf-8-sig")
