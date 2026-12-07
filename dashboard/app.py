from pathlib import Path
import os
import html

import pandas as pd
import streamlit as st
import plotly.express as px

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

st.set_page_config(
    page_title="E-Commerce Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

INK = "#1d2420"
MUTED = "#66706a"
LINE = "#dde1dc"
PAGE = "#f6f7f5"
GREEN = "#1f6a4f"
SLATE = "#476a8f"
GREY = "#a8afa9"
RED = "#b4443a"

# CUSTOM CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap');

.stApp,
.stApp p,
.stApp label,
.stApp li,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp input,
.stApp button {
    font-family: 'IBM Plex Sans', system-ui, sans-serif;
}

.stApp {
    background: #f6f7f5;
    color: #1d2420;
}

.stMainBlockContainer,
.block-container {
    width: 100% !important;
    max-width: 100% !important;
    padding: 2rem 2.2rem 2.5rem 2.2rem !important;
}

#MainMenu,
footer {
    visibility: hidden;
}

[data-testid="stHeader"] {
    background: transparent;
}

div[data-testid="stHorizontalBlock"] {
    gap: 16px !important;
}

/* SIDEBAR */
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarHeader"] button {
    display: none !important;
}

[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1px solid #dde1dc;
    min-width: 250px !important;
    width: 250px !important;
    transform: none !important;
    visibility: visible !important;
}

[data-testid="stSidebar"] > div:first-child {
    padding: 1.6rem 1rem 1.5rem 1rem;
}

.sidebar-brand {
    font-size: 19px;
    font-weight: 600;
    color: #1d2420;
    padding: 2px 6px 18px 6px;
    margin-bottom: 14px;
    border-bottom: 1px solid #dde1dc;
}

[data-testid="stSidebar"] .stRadio [data-testid="stWidgetLabel"] {
    display: none;
}

[data-testid="stSidebar"] .stRadio > div {
    gap: 2px !important;
}

[data-testid="stSidebar"] .stRadio label {
    padding: 9px 10px !important;
    border-radius: 4px;
    border-left: 3px solid transparent;
    margin: 0;
}

[data-testid="stSidebar"] .stRadio label > div:first-child {
    display: none;
}

[data-testid="stSidebar"] .stRadio label p {
    color: #3c4540 !important;
    font-size: 14px !important;
    font-weight: 400 !important;
}

[data-testid="stSidebar"] .stRadio label:hover {
    background: #f1f3f0 !important;
}

[data-testid="stSidebar"] .stRadio label:has(input:checked) {
    background: #eef3f0 !important;
    border-left-color: #1f6a4f;
}

[data-testid="stSidebar"] .stRadio label:has(input:checked) p {
    color: #1d2420 !important;
    font-weight: 600 !important;
}

.sidebar-note {
    margin-top: 28px;
    padding: 14px 6px 0 6px;
    border-top: 1px solid #dde1dc;
    color: #66706a;
    font-size: 12.5px;
    line-height: 1.6;
}

/* PAGE HEADING */
.page-title {
    font-size: 26px;
    font-weight: 600;
    color: #1d2420;
    margin-bottom: 2px;
}

.page-description {
    font-size: 14px;
    color: #66706a;
    margin-bottom: 22px;
}

.section-heading {
    font-size: 16px;
    font-weight: 600;
    color: #1d2420;
    margin-bottom: 2px;
}

.section-description {
    font-size: 13px;
    color: #66706a;
    margin-bottom: 10px;
}

/* KPI */
.metric-card {
    background: #ffffff;
    border: 1px solid #dde1dc;
    border-radius: 6px;
    padding: 14px 16px 15px 16px;
    min-height: 98px;
}

.metric-label {
    font-size: 13px;
    color: #66706a;
    margin-bottom: 6px;
}

.metric-value {
    font-size: 26px;
    font-weight: 600;
    color: #1d2420;
    line-height: 1.2;
    font-variant-numeric: tabular-nums;
    word-break: break-word;
}

.metric-note {
    font-size: 12px;
    color: #66706a;
    margin-top: 4px;
}

/* CONTAINERS, TABLES, INPUTS */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: #dde1dc !important;
    border-radius: 6px !important;
}

[data-testid="stDataFrame"] {
    border: 1px solid #dde1dc;
    border-radius: 4px;
}

.stDateInput label,
.stSelectbox label {
    color: #3c4540 !important;
    font-size: 13px !important;
    font-weight: 500 !important;
}

.dashboard-footer {
    margin-top: 32px;
    padding-top: 14px;
    border-top: 1px solid #dde1dc;
    color: #7b857f;
    font-size: 12px;
}

@media (max-width: 900px) {
    .stMainBlockContainer,
    .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }
}
</style>
""", unsafe_allow_html=True)

# KONEKSI DATABASE
@st.cache_resource
def get_engine():

    url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME")
    )

    return create_engine(url, pool_pre_ping=True)


@st.cache_data(ttl=300)
def load_data(table_name):

    allowed_tables = {
        "gold_sales_daily",
        "gold_product_performance",
        "gold_customer_satisfaction",
        "gold_review_comment_analysis",
        "ecommerce_market_benchmarks"
    }

    if table_name not in allowed_tables:
        raise ValueError("Invalid table name")

    engine = get_engine()

    with engine.connect() as conn:
        return pd.read_sql(
            text(f'SELECT * FROM public."{table_name}"'),
            conn
        )


# FUNGSI HELPER
def format_currency(value):
    return f"R$ {value:,.2f}"


def tidy(df):
    """Ubah nama kolom snake_case menjadi judul yang mudah dibaca."""
    out = df.copy()
    out.columns = [
        str(col).replace("_", " ").replace(".", " ").strip().title()
        for col in out.columns
    ]
    return out


def spacer(px_height=14):
    st.markdown(
        f'<div style="height:{px_height}px"></div>',
        unsafe_allow_html=True
    )


def metric_card(label, value, note=None):

    note_html = (
        f'<div class="metric-note">{html.escape(note)}</div>'
        if note else ""
    )

    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{html.escape(label)}</div>
        <div class="metric-value">{html.escape(str(value))}</div>
        {note_html}
    </div>
    """, unsafe_allow_html=True)


def page_header(title, description):

    st.markdown(f"""
    <div class="page-title">{html.escape(title)}</div>
    <div class="page-description">{html.escape(description)}</div>
    """, unsafe_allow_html=True)


def section_header(title, description=None):

    description_html = ""

    if description:
        description_html = (
            f'<div class="section-description">'
            f'{html.escape(description)}</div>'
        )

    st.markdown(f"""
    <div class="section-heading">{html.escape(title)}</div>
    {description_html}
    """, unsafe_allow_html=True)


def style_chart(fig, height=340, horizontal=False):

    fig.update_layout(
        height=height,
        template="simple_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="IBM Plex Sans, sans-serif",
            color=INK,
            size=12
        ),
        margin=dict(l=10, r=10, t=10, b=10),
        showlegend=False,
        hoverlabel=dict(
            bgcolor="#ffffff",
            font_size=12,
            font_color=INK
        )
    )

    axis_style = dict(
        linecolor="#c8cec9",
        zeroline=False,
        gridcolor=LINE,
        tickfont=dict(color=MUTED, size=11),
        title_font=dict(color=MUTED, size=12)
    )

    fig.update_xaxes(showgrid=horizontal, **axis_style)
    fig.update_yaxes(showgrid=not horizontal, **axis_style)

    return fig

# LOAD DATA
try:
    sales = load_data("gold_sales_daily")
    products = load_data("gold_product_performance")
    satisfaction = load_data("gold_customer_satisfaction")

    review_comments = load_data(
        "gold_review_comment_analysis"
    )

    epe_benchmarks = load_data(
        "ecommerce_market_benchmarks"
    )

except Exception as error:
    st.error(
        f"Database connection or data loading failed: {error}"
    )
    st.stop()


sales["purchase_date"] = pd.to_datetime(
    sales["purchase_date"]
)

# Product detail table
product_details = products.sort_values(
    "total_product_sales",
    ascending=False
).copy()

# SIDEBAR
with st.sidebar:

    st.markdown(
        '<div class="sidebar-brand">E-Commerce</div>',
        unsafe_allow_html=True
    )

    page = st.radio(
        "Navigation",
        [
            "Sales Analytics",
            "Product Analytics",
            "Customer Satisfaction",
            "Market Benchmark"
        ],
        label_visibility="collapsed"
    )

    st.markdown("""
    <div class="sidebar-note">
        Data: Olist Brazilian E-Commerce public dataset.<br>
        Stored in the PostgreSQL gold layer.
    </div>
    """, unsafe_allow_html=True)


# SALES ANALYTICS
if page == "Sales Analytics":

    page_header(
        "Sales Analytics",
        "Sales value and order counts over time."
    )

    # DATE FILTER
    min_date = sales["purchase_date"].min().date()
    max_date = sales["purchase_date"].max().date()

    date_col, _ = st.columns([1, 3])

    with date_col:

        date_range = st.date_input(
            "Purchase date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:

        start_date, end_date = date_range

        filtered = sales[
            (sales["purchase_date"].dt.date >= start_date)
            & (sales["purchase_date"].dt.date <= end_date)
        ].copy()

    else:

        filtered = sales.copy()

    if filtered.empty:

        st.warning(
            "No sales data available for this date range."
        )

        st.stop()

    # KPI CALCULATIONS
    total_orders = int(filtered["total_orders"].sum())

    delivered_orders = int(
        filtered.loc[
            filtered["order_status"] == "delivered",
            "total_orders"
        ].sum()
    )

    product_sales = filtered["total_product_sales"].sum()

    payment_value = filtered["total_payment_value"].sum()

    # KPI CARDS
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card("Total orders", f"{total_orders:,}")

    with c2:
        metric_card("Delivered orders", f"{delivered_orders:,}")

    with c3:
        metric_card("Product sales", format_currency(product_sales))

    with c4:
        metric_card("Payment value", format_currency(payment_value))

    spacer()

    # DAILY SALES
    daily_sales = (
        filtered.groupby("purchase_date", as_index=False)
        .agg(
            product_sales=("total_product_sales", "sum"),
            orders=("total_orders", "sum")
        )
        .sort_values("purchase_date")
    )

    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            section_header(
                "Daily product sales",
                "Value in Brazilian Real (BRL)"
            )

            fig = px.line(
                daily_sales,
                x="purchase_date",
                y="product_sales",
                labels={
                    "purchase_date": "Purchase date",
                    "product_sales": "Product sales (BRL)"
                }
            )

            fig.update_traces(line=dict(color=GREEN, width=2))

            st.plotly_chart(
                style_chart(fig, 330),
                use_container_width=True
            )

    with col2:

        with st.container(border=True):

            section_header(
                "Daily orders",
                "Orders recorded per day"
            )

            fig = px.line(
                daily_sales,
                x="purchase_date",
                y="orders",
                labels={
                    "purchase_date": "Purchase date",
                    "orders": "Orders"
                }
            )

            fig.update_traces(line=dict(color=SLATE, width=2))

            st.plotly_chart(
                style_chart(fig, 330),
                use_container_width=True
            )

    # ORDER STATUS
    with st.container(border=True):

        section_header(
            "Orders by status",
            "Current status of every order in the selected period"
        )

        status_summary = (
            filtered.groupby("order_status", as_index=False)
            .agg(total_orders=("total_orders", "sum"))
            .sort_values("total_orders", ascending=False)
        )

        fig = px.bar(
            status_summary,
            x="order_status",
            y="total_orders",
            labels={
                "order_status": "Order status",
                "total_orders": "Total orders"
            },
            color_discrete_sequence=[GREEN]
        )

        st.plotly_chart(
            style_chart(fig, 300),
            use_container_width=True
        )

    # SALES TABLE
    with st.container(border=True):

        section_header(
            "Sales records",
            "Daily records from the gold layer, newest first"
        )

        st.dataframe(
            tidy(
                filtered.sort_values(
                    "purchase_date",
                    ascending=False
                )
            ),
            use_container_width=True,
            hide_index=True
        )


# PRODUCT ANALYTICS
elif page == "Product Analytics":

    page_header(
        "Product Analytics",
        "Which products and categories bring in the most sales."
    )

    # KPI CALCULATIONS
    total_products = products["product_id"].nunique()

    total_units = int(products["units_sold"].sum())

    total_product_revenue = products["total_product_sales"].sum()

    # KPI CARDS
    c1, c2, c3 = st.columns(3)

    with c1:
        metric_card("Total products", f"{total_products:,}")

    with c2:
        metric_card("Units sold", f"{total_units:,}")

    with c3:
        metric_card("Product sales", format_currency(total_product_revenue))

    spacer()

    # CATEGORY SUMMARY
    category_summary = (
        products.groupby(
            "product_category_name_english",
            as_index=False
        )
        .agg(
            units_sold=("units_sold", "sum"),
            product_sales=("total_product_sales", "sum"),
            total_orders=("total_orders", "sum")
        )
        .sort_values(
            "product_sales",
            ascending=False
        )
    )

    # TOP CATEGORIES AND PRODUCTS
    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            section_header(
                "Top 10 categories",
                "Ranked by total sales"
            )

            top_categories = category_summary.head(10)

            fig = px.bar(
                top_categories.sort_values("product_sales"),
                x="product_sales",
                y="product_category_name_english",
                orientation="h",
                labels={
                    "product_sales": "Product sales (BRL)",
                    "product_category_name_english": "Category"
                },
                color_discrete_sequence=[GREEN]
            )

            st.plotly_chart(
                style_chart(fig, 370, horizontal=True),
                use_container_width=True
            )

    with col2:

        with st.container(border=True):

            section_header(
                "Top 10 products",
                "Ranked by total sales, shown by the first 12 characters of the product ID"
            )

            top_products = products.nlargest(
                10,
                "total_product_sales"
            ).copy()

            top_products["short_id"] = (
                top_products["product_id"].astype(str).str[:12]
            )

            fig = px.bar(
                top_products.sort_values("total_product_sales"),
                x="total_product_sales",
                y="short_id",
                orientation="h",
                labels={
                    "total_product_sales": "Product sales (BRL)",
                    "short_id": "Product ID"
                },
                color_discrete_sequence=[SLATE]
            )

            st.plotly_chart(
                style_chart(fig, 370, horizontal=True),
                use_container_width=True
            )

    # CATEGORY TABLE
    with st.container(border=True):

        section_header(
            "Category performance",
            "Sales, units and orders per product category"
        )

        st.dataframe(
            tidy(category_summary),
            use_container_width=True,
            hide_index=True
        )

    # PRODUCT TABLE
    with st.container(border=True):

        section_header(
            "Product details",
            "All products, highest sales first"
        )

        st.dataframe(
            tidy(product_details),
            use_container_width=True,
            hide_index=True
        )


# CUSTOMER SATISFACTION
elif page == "Customer Satisfaction":

    page_header(
        "Customer Satisfaction",
        "Review scores and review volume by region and state."
    )

    # KPI CALCULATIONS
    total_reviews = int(
        satisfaction["total_reviews"].sum()
    )

    if total_reviews > 0:

        average_rating = (
            satisfaction["average_review_score"]
            * satisfaction["total_reviews"]
        ).sum() / total_reviews

    else:

        average_rating = 0

    positive_reviews = int(
        satisfaction["positive_reviews"].sum()
    )

    negative_reviews = int(
        satisfaction["negative_reviews"].sum()
    )

    positive_percentage = (
        positive_reviews / total_reviews * 100
        if total_reviews > 0 else 0
    )

    # KPI CARDS
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card("Total reviews", f"{total_reviews:,}")

    with c2:
        metric_card("Average rating", f"{average_rating:.2f} / 5")

    with c3:
        metric_card("Positive reviews", f"{positive_percentage:.2f}%")

    with c4:
        metric_card("Negative reviews", f"{negative_reviews:,}")

    spacer()

    # REGION SUMMARY
    region_summary = (
        satisfaction.assign(
            rating_total=(
                satisfaction["average_review_score"]
                * satisfaction["total_reviews"]
            )
        )
        .groupby("region_name", as_index=False)
        .agg(
            total_reviews=("total_reviews", "sum"),
            rating_total=("rating_total", "sum")
        )
    )

    region_summary["weighted_rating"] = (
        region_summary["rating_total"]
        / region_summary["total_reviews"]
    ).round(2)

    region_summary = region_summary.drop(
        columns=["rating_total"]
    )

    # REGION CHARTS
    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            section_header(
                "Reviews by region",
                "Number of reviews in each Brazilian region"
            )

            fig = px.bar(
                region_summary.sort_values("total_reviews"),
                x="total_reviews",
                y="region_name",
                orientation="h",
                labels={
                    "total_reviews": "Total reviews",
                    "region_name": "Region"
                },
                color_discrete_sequence=[GREEN]
            )

            st.plotly_chart(
                style_chart(fig, 330, horizontal=True),
                use_container_width=True
            )

    with col2:

        with st.container(border=True):

            section_header(
                "Average rating by region",
                "Average score weighted by number of reviews"
            )

            fig = px.bar(
                region_summary.sort_values("weighted_rating"),
                x="weighted_rating",
                y="region_name",
                orientation="h",
                labels={
                    "weighted_rating": "Average rating",
                    "region_name": "Region"
                },
                color_discrete_sequence=[SLATE]
            )

            fig.update_xaxes(range=[0, 5])

            st.plotly_chart(
                style_chart(fig, 330, horizontal=True),
                use_container_width=True
            )

    # STATE TABLE
    with st.container(border=True):

        section_header(
            "Satisfaction by state",
            "Review counts and scores per state, most reviews first"
        )

        state_summary = satisfaction.copy()

        st.dataframe(
            tidy(
                state_summary.sort_values(
                    "total_reviews",
                    ascending=False
                )
            ),
            use_container_width=True,
            hide_index=True
        )

    # REVIEW DISTRIBUTION
    with st.container(border=True):

        section_header(
            "Review distribution",
            "Positive (4-5), neutral (3) and negative (1-2) reviews"
        )

        review_distribution = pd.DataFrame({
            "Review Type": [
                "Positive (4-5)",
                "Neutral (3)",
                "Negative (1-2)"
            ],
            "Total": [
                positive_reviews,
                total_reviews - positive_reviews - negative_reviews,
                negative_reviews
            ]
        })

        review_total = review_distribution["Total"].sum() or 1

        review_distribution["Label"] = [
            f"{value:,} ({value / review_total * 100:.1f}%)"
            for value in review_distribution["Total"]
        ]

        fig = px.bar(
            review_distribution,
            x="Total",
            y="Review Type",
            orientation="h",
            text="Label",
            labels={
                "Total": "Total reviews",
                "Review Type": ""
            }
        )

        fig.update_traces(
            marker_color=[GREEN, GREY, RED],
            textposition="outside",
            cliponaxis=False
        )

        style_chart(fig, 240, horizontal=True)

        fig.update_yaxes(autorange="reversed")
        fig.update_layout(margin=dict(l=10, r=120, t=10, b=10))

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    # REVIEW COMMENT ANALYSIS
    with st.container(border=True):

        section_header(
            "Review comments",
            "How many reviews include a written comment, and how long they are"
        )

        comment_metrics = dict(
            zip(
                review_comments["metric_name"],
                review_comments["metric_value"]
            )
        )

        total_comment_reviews = int(
            comment_metrics.get("total_reviews", 0)
        )

        reviews_with_comments = int(
            comment_metrics.get("reviews_with_comments", 0)
        )

        reviews_without_comments = int(
            comment_metrics.get("reviews_without_comments", 0)
        )

        comment_percentage = (
            reviews_with_comments / total_comment_reviews * 100
            if total_comment_reviews > 0 else 0
        )

        avg_comment_length = float(
            comment_metrics.get("average_comment_length", 0)
        )

        c1, c2, c3 = st.columns(3)

        with c1:
            metric_card(
                "Reviews with comments",
                f"{reviews_with_comments:,}",
                f"{comment_percentage:.2f}% of all reviews"
            )

        with c2:
            metric_card(
                "Reviews without comments",
                f"{reviews_without_comments:,}"
            )

        with c3:
            metric_card(
                "Average comment length",
                f"{avg_comment_length:.2f} characters"
            )

        spacer()

        comment_distribution = pd.DataFrame({
            "Comment Status": [
                "With comments",
                "Without comments"
            ],
            "Total Reviews": [
                reviews_with_comments,
                reviews_without_comments
            ]
        })

        comment_total = comment_distribution["Total Reviews"].sum() or 1

        comment_distribution["Label"] = [
            f"{value:,} ({value / comment_total * 100:.1f}%)"
            for value in comment_distribution["Total Reviews"]
        ]

        fig = px.bar(
            comment_distribution,
            x="Total Reviews",
            y="Comment Status",
            orientation="h",
            text="Label",
            labels={
                "Total Reviews": "Total reviews",
                "Comment Status": ""
            }
        )

        fig.update_traces(
            marker_color=[GREEN, GREY],
            textposition="outside",
            cliponaxis=False
        )

        style_chart(fig, 200, horizontal=True)

        fig.update_yaxes(autorange="reversed")
        fig.update_layout(margin=dict(l=10, r=120, t=10, b=10))

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.caption(
            "This only measures whether a comment exists and how long it is. "
            "It does not classify sentiment."
        )


# MARKET BENCHMARK
elif page == "Market Benchmark":

    page_header(
        "Market Benchmark",
        "External market indicators from the EPE Atlas of Energy Efficiency Brazil 2025."
    )

    with st.container(border=True):

        section_header(
            "EPE market indicators",
            "Reference data extracted from the EPE publication"
        )

        if epe_benchmarks.empty:

            st.warning("No EPE benchmark records are available.")

        else:

            benchmark_data = pd.json_normalize(
                epe_benchmarks["benchmark_data"].apply(
                    lambda value: (
                        value if isinstance(value, dict) else {}
                    )
                )
            )

            st.dataframe(
                tidy(benchmark_data),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Source: EPE Atlas of Energy Efficiency Brazil 2025. "
                "These indicators are external market benchmarks "
                "and are not Olist transaction data."
            )

    spacer()

    with st.container(border=True):

        section_header(
            "Source information",
            "Where the benchmark data comes from"
        )

        st.markdown(
            "- **Source:** Empresa de Pesquisa Energética (EPE)\n"
            "- **Publication:** Atlas of Energy Efficiency Brazil 2025\n"
            "- **Table:** `ecommerce_market_benchmarks` in PostgreSQL\n"
            "- **Type:** External reference data"
        )


# FOOTER
st.markdown("""
<div class="dashboard-footer">
    E-Commerce Analytics Platform | Enterprise Data System
</div>
""", unsafe_allow_html=True)