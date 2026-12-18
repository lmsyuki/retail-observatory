from __future__ import annotations

import html
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (CATEGORIES, REQUIRED, csv_bytes, filter_data, keyword_counts,
                       make_demo, read_csv, summarize)

st.set_page_config(page_title="零售观察 · 数据可视化", page_icon="📊", layout="wide")
COLORS = ["#6655D9", "#34A6A0", "#ECAD55", "#E5839E", "#4F89C5", "#97AE68"]
px.defaults.color_discrete_sequence = COLORS
FONT = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif"
st.markdown("""
<style>
.stApp {font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif;}
.block-container {max-width: 1500px; padding-top: 2.4rem; padding-bottom: 3rem;}
[data-testid=stSidebar] {border-right: 1px solid #e5e7f0;}
[data-testid=stSidebar] .block-container {padding-top: 2rem;}
.eyebrow {font-size: .73rem; letter-spacing: .16em; color: #776ab4; font-weight: 700; margin-bottom: .55rem;}
.hero-title {font-size: clamp(1.8rem, 3vw, 2.65rem); font-weight: 800; letter-spacing: -.035em; line-height: 1.25; color: #20273e; margin: 0 0 .7rem;}
.hero-sub {color: #727b91; font-size: .95rem; margin-bottom: 1.25rem;}
.brand {font-size: 1.48rem; font-weight: 800; color: #5143ad; margin-bottom: .15rem;}
.brand-en {color: #9199ae; font-size: .68rem; letter-spacing: .14em; margin-bottom: 1.7rem;}
[data-testid=stMetric] {background: white; border: 1px solid #e7e9f3; border-radius: 14px; padding: 1.1rem 1.2rem; min-height: 112px;}
[data-testid=stMetricLabel] {color: #7d8599;}
[data-testid=stMetricValue] {font-size: 1.85rem; font-weight: 750; color: #2c3150;}
[data-testid=stTabs] {margin-top: 1rem;}
.stTabs [data-baseweb=tab-list] {gap: 1.5rem; border-bottom: 1px solid #e4e7f1;}
.stTabs [data-baseweb=tab] {font-weight: 600; padding-bottom: 1.2rem;}
h3 {font-size: 1.1rem !important; padding-top: .8rem !important;}
.insight {border-left: 3px solid #8171df; background: #efecfc; padding: .9rem 1.1rem; color: #514c74; font-size: .9rem; border-radius: 0 8px 8px 0; margin: .6rem 0 1.3rem; line-height: 1.8;}
.footnote {margin-top: 2rem; padding-top: 1rem; border-top: 1px solid #e1e5ef; color: #8a92a7; font-size: .78rem;}
</style>
""", unsafe_allow_html=True)


def chart(fig, key: str, height: int = 340):
    fig.update_layout(
        font=dict(family=FONT, size=12, color="#66708A"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=20, t=25, b=30), height=height,
        legend=dict(title=None, orientation="h", y=1.14, x=0),
        hoverlabel=dict(font_family=FONT, bgcolor="white"),
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#e9ecf4", zeroline=False)
    st.plotly_chart(fig, width="stretch", key=key,
                    config={"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 2}})


def note(text: str):
    st.markdown('<div class="insight">' + html.escape(text) + '</div>', unsafe_allow_html=True)


def money(v: float) -> str:
    return f"¥{v / 10_000:,.1f} 万" if abs(v) >= 10_000 else f"¥{v:,.2f}"


@st.cache_data(show_spinner=False)
def demo_data():
    return make_demo()


def main():
    with st.sidebar:
        st.markdown('<div class="brand">◈ 零售观察</div><div class="brand-en">RETAIL OBSERVATORY</div>', unsafe_allow_html=True)
        st.subheader("数据与筛选")
        source = st.radio("数据来源", ["内置示例数据", "上传 CSV"], label_visibility="collapsed")
        report = None
        if source == "上传 CSV":
            uploaded = st.file_uploader("选择销售数据", type=["csv"], help="支持 UTF-8 / GB18030，最大 10 MB、100,000 行。字段说明见「数据与说明」。")
            if uploaded is None:
                st.info("请上传 CSV，或切换到内置示例数据。")
                st.download_button("下载 CSV 示例", csv_bytes(demo_data().head(32)[REQUIRED + ["评论"]]),
                                   "sample.csv", "text/csv", width="stretch")
                st.stop()
            try:
                df, report = read_csv(uploaded.getvalue())
            except (ValueError, OverflowError) as exc:
                st.error(str(exc))
                st.stop()
            source_label = "上传数据"
        else:
            df = demo_data().copy()
            source_label = "模拟数据 · 2025 全年"
        min_date, max_date = df["日期"].min().date(), df["日期"].max().date()
        period = st.date_input("分析日期", (min_date, max_date), min_value=min_date, max_value=max_date,
                               key="dates_" + str(hash((source, min_date, max_date))))
        regions = sorted(df["地区"].unique().tolist())
        categories = sorted(df["品类"].unique().tolist())
        selected_regions = st.multiselect("地区", regions, default=regions)
        selected_categories = st.multiselect("品类", categories, default=categories)
        st.caption("清空地区或品类后，不显示任何记录。")
        st.divider()
        st.caption("课程实验 · Python 数据处理")
        st.caption("Streamlit + Pandas + Plotly")
        if source == "内置示例数据":
            st.caption("固定随机种子生成的教学样本，不代表真实经营表现。")

    st.markdown('<div class="eyebrow">PYTHON DATA VISUALIZATION / 实验 4</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero-title">让每一笔数据，讲清生意的变化</h1>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">从趋势、构成、关系到文本与多维分析，交互探索同一份零售数据。</div>', unsafe_allow_html=True)
    if len(period) != 2:
        st.info("请选择结束日期，完成分析区间。")
        return
    start, end = period
    view = filter_data(df, start, end, selected_regions, selected_categories)
    st.caption(f"{source_label}　 /　 {start:%Y.%m.%d} — {end:%Y.%m.%d}　 /　 {len(view):,} 条记录")
    if view.empty:
        st.info("当前筛选下没有数据。请扩大日期范围，或至少选择一个地区和品类。")
        return
    if report and report["duplicate_keys"]:
        st.warning(f"有 {report['duplicate_keys']:,} 行与其他记录具有相同的日期、地区和品类。应用保留并累加这些记录，请确认它们是否属于独立交易。")

    revenue = float(view["销售额"].sum())
    profit = float(view["毛利"].sum())
    orders = int(view["订单量"].sum())
    margin = profit / revenue * 100 if revenue else np.nan
    cols = st.columns(4)
    for col, label, value, help_text in zip(cols, ["销售总额", "毛利总额", "订单总量", "综合毛利率"],
        [money(revenue), money(profit), f"{orders:,}", f"{margin:.1f}%" if revenue else "—"],
        ["筛选后销售额之和，单位：人民币元。", "销售额减成本，不等于净利润。", "筛选后订单量之和。", "总毛利 ÷ 总销售额，不对各行毛利率求平均。"]):
        col.metric(label, value, help=help_text)

    overview, time, relation, text, data = st.tabs(["分析总览", "时间与趋势", "构成与关系", "文本与多维", "数据与说明"])
    monthly_source = view.assign(月份=view["日期"].dt.to_period("M").dt.to_timestamp())
    monthly = summarize(monthly_source, "月份")
    category = summarize(view, "品类").sort_values("销售额", ascending=False)
    region = summarize(view, "地区").sort_values("销售额", ascending=False)

    with overview:
        left, right = st.columns([1.7, 1])
        with left:
            st.subheader("销售与毛利趋势")
            fig = go.Figure()
            for name, color in [("销售额", COLORS[0]), ("毛利", COLORS[1])]:
                fig.add_trace(go.Scatter(x=monthly["月份"], y=monthly[name], name=name, mode="lines+markers",
                    line=dict(color=color, width=3), marker=dict(size=6), hovertemplate="%{x|%Y-%m}<br>金额：¥%{y:,.2f}<extra>%{fullData.name}</extra>"))
            fig.update_xaxes(dtick="M1", tickformat="%m月", title=None)
            fig.update_yaxes(title="金额（元）", rangemode="tozero")
            chart(fig, "overview_trend")
            st.caption("按自然月汇总。区间边缘月份可能只有部分日期，请结合日期筛选解读。")
        with right:
            st.subheader("品类销售排名")
            fig = px.bar(category.sort_values("销售额"), x="销售额", y="品类", orientation="h",
                         text_auto=".3s", color_discrete_sequence=[COLORS[0]])
            fig.update_traces(marker_line_width=0, textposition="outside", cliponaxis=False,
                              hovertemplate="%{y}<br>销售额：¥%{x:,.2f}<extra></extra>")
            fig.update_xaxes(title="销售额（元）", rangemode="tozero")
            fig.update_yaxes(title=None)
            chart(fig, "overview_category")
        if revenue > 0:
            leader = category.iloc[0]
            note(f"当前区间内，{leader['品类']}的销售额最高，为 {money(leader['销售额'])}，占总销售额的 {leader['销售额'] / revenue:.1%}。图表只描述当前样本，不能据此判断增长原因。")
        st.subheader("地区表现")
        table = region.copy()
        table["销售占比（%）"] = table["销售额"] / revenue * 100 if revenue else np.nan
        show_table(table[["地区", "销售额", "毛利", "订单量", "毛利率", "销售占比（%）"]])

    with time:
        st.subheader("时间序列：发现趋势与突变")
        c1, c2 = st.columns(2)
        granularity = c1.selectbox("时间粒度", ["按日", "按周", "按月"])
        metric = c2.selectbox("趋势指标", ["销售额", "毛利", "订单量"])
        frequency = {"按日": "D", "按周": "W-SUN", "按月": "M"}[granularity]
        series = view.assign(时间=view["日期"].dt.to_period(frequency).dt.start_time)
        trend = summarize(series, "时间")
        fig = px.line(trend, x="时间", y=metric, markers=len(trend) <= 60, color_discrete_sequence=[COLORS[0]])
        if granularity == "按日" and len(trend) >= 7:
            # Rolling uses a calendar index; missing days remain unknown instead of becoming zero.
            daily_index = pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq="D")
            rolling = trend.set_index("时间")[metric].reindex(daily_index).rolling(7, min_periods=7).mean()
            fig.add_trace(go.Scatter(x=rolling.index, y=rolling, name="7日移动平均", line=dict(color=COLORS[1], width=3)))
        fig.update_yaxes(title=metric + ("（单）" if metric == "订单量" else "（元）"), rangemode="tozero")
        chart(fig, "time_trend", 390)
        note("选图说明：折线保留时间顺序，便于观察变化。按周以周一为起点。缺少记录的日期不自动补为零，7 日均值仅在连续 7 天都有记录时显示。")
        st.subheader("每月与星期的销售节律")
        heat_source = view.assign(月份=view["日期"].dt.month, 星期=view["日期"].dt.day_of_week)
        daily = heat_source.groupby(["日期", "月份", "星期"], as_index=False)["销售额"].sum()
        heat = daily.pivot_table(index="月份", columns="星期", values="销售额", aggfunc="mean").reindex(columns=range(7))
        fig = px.imshow(heat.to_numpy(), x=["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
            y=[f"{m}月" for m in heat.index], aspect="auto", color_continuous_scale=["#f0edf9", "#aea1ed", "#6655d9"],
            labels=dict(x="星期", y="月份", color="日均销售额（元）"))
        fig.update_traces(hovertemplate="%{y} %{x}<br>日均销售额：¥%{z:,.2f}<extra></extra>")
        chart(fig, "heatmap", 360)
        st.caption("每格为该月对应星期的已观测日期日均销售额，避免星期出现次数不同造成偏差。无数据格子留空。")

    with relation:
        left, right = st.columns([1, 1.4])
        with left:
            st.subheader("比例数据：品类份额")
            if revenue > 0:
                fig = px.pie(category, names="品类", values="销售额", hole=.64)
                fig.update_traces(textinfo="percent", textposition="inside",
                                  hovertemplate="%{label}<br>¥%{value:,.2f}<br>占比：%{percent}<extra></extra>")
                chart(fig, "share", 350)
            else:
                st.info("销售额合计为零，无法计算份额。")
            st.caption("环形图展示整体构成。类别较多时，请参考总览中的条形排名做精确比较。")
        with right:
            st.subheader("地区内部的品类构成")
            mix = summarize(view, ["地区", "品类"])
            totals = mix.groupby("地区")["销售额"].transform("sum")
            mix["占比"] = mix["销售额"].div(totals.where(totals > 0))
            fig = px.bar(mix, x="地区", y="占比", color="品类", barmode="stack")
            fig.update_yaxes(tickformat=".0%", range=[0, 1], title="销售额占比")
            fig.update_traces(hovertemplate="%{x}<br>占比：%{y:.1%}<extra>%{fullData.name}</extra>")
            chart(fig, "stacked", 350)
            st.caption("每根柱子的有效份额合计为 100%，用于比较结构。销售额合计为零的地区留空。")
        st.subheader("关系数据：订单量与销售额")
        scatter = summarize(view, ["日期", "品类"])
        if len(scatter) > 5000:
            scatter = scatter.sample(5000, random_state=42)
            st.caption("为保持交互流畅，散点图固定随机抽取 5,000 个点。其他图表和指标仍使用全部筛选数据。")
        fig = px.scatter(scatter, x="订单量", y="销售额", color="品类", hover_data={"日期": "|%Y-%m-%d", "毛利率": ":.1f"}, opacity=.58)
        fig.update_traces(marker=dict(size=7, line=dict(width=0)))
        fig.update_xaxes(rangemode="tozero")
        fig.update_yaxes(title="销售额（元）", rangemode="tozero")
        chart(fig, "scatter", 390)
        note("选图说明：每个点代表一天内某一品类的汇总数据。销售额与订单量在计算上有关联，点的相关趋势不能证明因果关系，也不代表营销效果。")

    with text:
        left, right = st.columns([1.15, 1])
        with left:
            st.subheader("文本数据：评论关注什么")
            counts = keyword_counts(view["评论"])
            if counts.empty:
                st.info("当前评论未匹配到预设关键词。可上传含「评论」列的 CSV，关键词包括质量、物流、价格、包装、客服、体验、款式、性价比。")
            else:
                fig = px.bar(counts, x="提及记录数", y="关键词", orientation="h",
                             color_discrete_sequence=[COLORS[1]], text_auto=True)
                fig.update_xaxes(rangemode="tozero")
                fig.update_yaxes(title=None)
                chart(fig, "keywords", 360)
            st.caption("使用预设中文词典做字面匹配，每条记录中的同一词只计一次。同一条记录可包含多个词，不计算情感或好评率。")
        with right:
            st.subheader("评论原文")
            search = st.text_input("关键词筛选", placeholder="例如：物流")
            reviews = view.loc[view["评论"].str.strip().ne(""), ["日期", "品类", "评论"]]
            if search:
                reviews = reviews[reviews["评论"].str.contains(search, regex=False)]
            if reviews.empty:
                st.info("没有符合条件的评论记录。")
            else:
                st.dataframe(reviews.sort_values("日期", ascending=False).head(100), hide_index=True,
                             width="stretch", height=350)
                st.caption("最多显示最新 100 条，保留重复内容。示例评论为随机生成的教学文本。")
        st.subheader("复杂数据：多维经营表现")
        multi = summarize(view, ["地区", "品类"])
        dims = ["销售额", "订单量", "毛利率", "客单价"]
        if len(multi.dropna(subset=dims)) < 2:
            st.info("至少需要两个具有有效销售额、订单量的地区品类组合，才能进行多维比较。")
        else:
            valid = multi.dropna(subset=dims).copy()
            code, names = pd.factorize(valid["品类"], sort=True)
            span = len(names)
            scale = [stop for i in range(span) for stop in
                     [[i / span, COLORS[i % len(COLORS)]], [(i + 1) / span, COLORS[i % len(COLORS)]]]]
            fig = go.Figure(go.Parcoords(
                line=dict(color=code, colorscale=scale, cmin=-.5, cmax=span - .5,
                          colorbar=dict(tickvals=list(range(span)), ticktext=names.tolist(), title="品类")),
                dimensions=[dict(label=c + ("（%）" if c == "毛利率" else ""), values=valid[c]) for c in dims],
                labelfont=dict(family=FONT, size=13), tickfont=dict(family=FONT, size=11)))
            fig.update_layout(margin=dict(l=65, r=100, t=60, b=35), height=350, font=dict(family=FONT),
                              paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, key="parallel", width="stretch", config={"displaylogo": False})
        note("选图说明：平行坐标图把多个维度放在不同坐标轴上，每条线代表一个地区与品类组合。拖动任意轴可筛选。各轴单位和量程不同，不能用线的斜率判断变量变化速度。")
        show_table(multi[["地区", "品类", "销售额", "订单量", "毛利率", "客单价"]])

    with data:
        st.subheader("筛选后的数据")
        col1, col2 = st.columns([1, 1])
        col1.download_button("下载当前筛选数据 CSV", csv_bytes(view), "retail_filtered.csv", "text/csv", width="stretch")
        col2.download_button("下载完整示例数据 CSV", csv_bytes(demo_data()[REQUIRED + ["评论"]]),
                             "retail_demo.csv", "text/csv", width="stretch")
        st.dataframe(view.head(1000), hide_index=True, width="stretch", height=360)
        st.caption(f"共 {len(view):,} 行，页面最多展示前 1,000 行，下载包含当前筛选的全部记录。")
        with st.expander("CSV 字段和指标口径", expanded=True):
            st.markdown("""
| 字段 | 必需 | 说明 |
| --- | --- | --- |
| 日期 | 是 | 推荐 YYYY-MM-DD，自动归一到自然日 |
| 地区 | 是 | 非空文本，如华东、华南 |
| 品类 | 是 | 非空文本，如数码家电、食品饮料 |
| 销售额 | 是 | 非负数字，单位为人民币元 |
| 成本 | 是 | 非负数字，单位为人民币元，可大于销售额 |
| 订单量 | 是 | 非负整数，销量为零时销售额也应为零 |
| 评论 | 否 | 一条记录对应的一段评论，缺少时跳过文本分析 |

毛利 = 销售额 − 成本。综合毛利率 = 总毛利 ÷ 总销售额 × 100%。客单价 = 总销售额 ÷ 总订单量。分母为零时不计算对应比率。上传的数据应采用一致粒度，避免订单明细与汇总行混合导致重复计数。
""")
        with st.expander("数据来源与五类可视化"):
            st.markdown("""
内置数据由固定随机种子生成，覆盖 2025 年 365 天、4 个地区和 4 个品类，共 5,840 行。趋势和促销波动由程序设定，仅用于教学，不代表真实市场。

- **时间数据**：折线和日均销售热图，观察趋势与周期。
- **比例数据**：环形与百分比堆叠柱形，观察部分和整体。
- **关系数据**：散点图，比较订单量和销售额。
- **文本数据**：关键词提及记录数条形图，从原始文本到计数。
- **复杂数据**：平行坐标，比较多个经营维度。

上传内容只在当前应用进程内处理，代码不将其写入磁盘或发往其他分析服务。云部署时文件会传到托管服务器处理。请勿上传个人信息、账户凭据或机密业务数据。
""")
    st.markdown('<div class="footnote">零售观察 · 数据可视化课程实验　 /　 当前页面所有指标均随左侧筛选联动</div>', unsafe_allow_html=True)


def show_table(df):
    formats = {c: "%.2f" for c in ["销售额", "成本", "毛利", "客单价"] if c in df}
    formats.update({c: "%.1f%%" for c in ["毛利率", "销售占比（%）"] if c in df})
    st.dataframe(df, hide_index=True, width="stretch",
                 column_config={k: st.column_config.NumberColumn(k, format=v) for k, v in formats.items()})


if __name__ == "__main__":
    main()
