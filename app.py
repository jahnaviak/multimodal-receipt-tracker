import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image
import io
import json
from datetime import datetime

from utils.parser import parse_receipt, load_image_from_bytes
from utils.store import (
    save_receipt,
    get_all_receipts,
    delete_receipt,
    get_total_by_category,
    get_monthly_spend,
    get_summary_stats,
    get_receipts_by_month,
    get_total_by_category
)

# ── Page Config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Receipt Tracker",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Styles ────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }
    .stat-card {
        background: #f8f9fb;
        border: 1px solid #e8eaed;
        border-radius: 12px;
        padding: 20px 24px;
        text-align: center;
    }
    .stat-label {
        font-size: 12px;
        font-weight: 500;
        color: #888;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 6px;
    }
    .stat-value {
        font-family: 'DM Mono', monospace;
        font-size: 26px;
        font-weight: 500;
        color: #1a1a2e;
    }
    .receipt-row {
        background: #ffffff;
        border: 1px solid #e8eaed;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 8px;
    }
    .tag {
        display: inline-block;
        background: #eef2ff;
        color: #4338ca;
        font-size: 11px;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 20px;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .section-title {
        font-size: 13px;
        font-weight: 600;
        color: #888;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-bottom: 16px;
        margin-top: 8px;
    }
    div[data-testid="stTabs"] button {
        font-family: 'DM Sans', sans-serif;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────

st.markdown("## 🧾 Receipt Tracker")
st.markdown("Upload receipts to automatically extract and categorize your expenses.")
st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────

tab_upload, tab_dashboard, tab_history = st.tabs(["📤 Upload", "📊 Dashboard", "🗂 History"])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — UPLOAD
# ═════════════════════════════════════════════════════════════════════════════

with tab_upload:
    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown('<p class="section-title">Receipt Image</p>', unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Drop a receipt photo here",
            type=["jpg", "jpeg", "png", "webp"],
            label_visibility="collapsed",
        )

        if uploaded_file:
            image = Image.open(uploaded_file)
            st.image(image, use_container_width=True)

    with col2:
        st.markdown('<p class="section-title">Extracted Data</p>', unsafe_allow_html=True)

        if not uploaded_file:
            st.info("Upload a receipt image on the left to get started.")

        else:
            if st.button("✨ Analyse Receipt", type="primary", use_container_width=True):
                with st.spinner("Reading receipt…"):
                    try:
                        uploaded_file.seek(0)
                        mime = uploaded_file.type or "image/jpeg"
                        result_part = load_image_from_bytes(uploaded_file.read(), mime_type=mime)
                        result = parse_receipt(result_part)
                        st.session_state["parsed"] = json.loads(json.dumps(result))
                    except Exception as e:
                        st.error(f"Failed to parse receipt: {e}")

            if "parsed" in st.session_state:
                r = st.session_state["parsed"]

                # Editable fields
                merchant = st.text_input("Merchant", value=r.get("merchant", ""))
                date     = st.text_input("Date (YYYY-MM-DD)", value=r.get("date", ""))
                total    = st.number_input("Total", value=float(r.get("total") or 0.0), step=0.01)
                currency = st.text_input("Currency", value=r.get("currency", "USD"))
                category = st.selectbox(
                    "Category",
                    ["Groceries", "Dining", "Transport", "Utilities",
                     "Healthcare", "Shopping", "Entertainment", "Other"],
                    index=["Groceries", "Dining", "Transport", "Utilities",
                           "Healthcare", "Shopping", "Entertainment", "Other"]
                           .index(r.get("category", "Other")),
                )

                # Line items preview
                items = r.get("items", [])
                if items:
                    with st.expander(f"Line items ({len(items)})"):
                        df_items = pd.DataFrame(items)
                        st.dataframe(df_items, use_container_width=True, hide_index=True)

                st.divider()
                if st.button("💾 Save Receipt", type="primary", use_container_width=True):
                    updated = {
                        **r,
                        "merchant": merchant,
                        "date": date,
                        "total": total,
                        "currency": currency,
                        "category": category,
                    }
                    save_receipt(updated)
                    del st.session_state["parsed"]
                    st.success("Receipt saved! Check the Dashboard tab.")
                    st.rerun()

# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — DASHBOARD
# ═════════════════════════════════════════════════════════════════════════════

with tab_dashboard:
    receipts = get_all_receipts()

    if not receipts:
        st.info("No receipts saved yet. Upload some receipts to see your dashboard.")
    else:
        # ── Summary Stats ──────────────────────────────────────────────────────
        stats = get_summary_stats()
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-label">Total Spent</div>
                <div class="stat-value">{stats['total_spent']:,.2f}</div>
            </div>""", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-label">Receipts</div>
                <div class="stat-value">{stats['total_receipts']}</div>
            </div>""", unsafe_allow_html=True)
        with c3:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-label">Average</div>
                <div class="stat-value">{stats['average_receipt']:,.2f}</div>
            </div>""", unsafe_allow_html=True)
        with c4:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-label">Largest</div>
                <div class="stat-value">{stats['largest_receipt']:,.2f}</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Charts ─────────────────────────────────────────────────────────────
        chart_col1, chart_col2 = st.columns(2, gap="large")

        with chart_col1:
            st.markdown('<p class="section-title">Spending by Category</p>', unsafe_allow_html=True)
            cat_data = get_total_by_category()
            if cat_data:
                fig_pie = px.pie(
                    names=list(cat_data.keys()),
                    values=list(cat_data.values()),
                    hole=0.45,
                    color_discrete_sequence=px.colors.qualitative.Pastel,
                )
                fig_pie.update_layout(
                    margin=dict(t=0, b=0, l=0, r=0),
                    showlegend=True,
                    legend=dict(orientation="v", font=dict(size=12)),
                    height=300,
                )
                fig_pie.update_traces(textposition="inside", textinfo="percent+label")
                st.plotly_chart(fig_pie, use_container_width=True)

        with chart_col2:
            st.markdown('<p class="section-title">Monthly Spending</p>', unsafe_allow_html=True)
            
            current_month = int(datetime.now().strftime("%m"))
            current_year = int(datetime.now().strftime("%Y"))
            monthly = get_receipts_by_month(current_year, current_month)
            total=0.0
            for receipt in monthly:
                total += receipt["total"]
            
            # Display just the total in big bold text
            st.markdown("### 💰 Monthly Spending Total")
            st.markdown(
                f"<h1 style='text-align: center; font-size: 72px; font-weight: bold;'>${total:,.2f}</h1>",
                unsafe_allow_html=True
                )
                
# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — HISTORY
# ═════════════════════════════════════════════════════════════════════════════

with tab_history:
    receipts = get_all_receipts()

    if not receipts:
        st.info("No receipts saved yet.")
    else:
        # Filter bar
        col_search, col_cat = st.columns([2, 1])
        with col_search:
            search = st.text_input("Search merchant", placeholder="e.g. Carrefour")
        with col_cat:
            categories = ["All"] + sorted(set(r.get("category", "Other") for r in receipts))
            filter_cat = st.selectbox("Category", categories)

        # Apply filters
        filtered = receipts
        if search:
            filtered = [r for r in filtered if search.lower() in r.get("merchant", "").lower()]
        if filter_cat != "All":
            filtered = [r for r in filtered if r.get("category") == filter_cat]

        st.markdown(f"**{len(filtered)}** receipt(s) found")
        st.markdown("<br>", unsafe_allow_html=True)

        for r in filtered:
            with st.container():
                c1, c2, c3, c4 = st.columns([3, 1, 1, 0.5])
                with c1:
                    st.markdown(f"**{r.get('merchant', 'Unknown')}**")
                    st.markdown(
                        f"<span class='tag'>{r.get('category', 'Other')}</span>",
                        unsafe_allow_html=True
                    )
                with c2:
                    st.markdown(f"`{r.get('date', '—')}`")
                with c3:
                    total = r.get("total")
                    currency = r.get("currency", "")
                    st.markdown(f"**{currency} {total:,.2f}**" if total else "—")
                with c4:
                    if st.button("🗑", key=f"del_{r['id']}", help="Delete"):
                        delete_receipt(r["id"])
                        st.rerun()
                st.divider()