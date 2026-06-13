import streamlit as st
import pandas as pd
import numpy as np
import calendar
from datetime import date

st.set_page_config(
    page_title="PPC Budget Pacing",
    page_icon="📊",
    layout="wide",
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
.callout-card {
    background: #FFFFFF;
    border: 1px solid #E9ECEF;
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 10px;
    line-height: 1.6;
}
.callout-card .account-name { font-weight: 600; font-size: 0.95rem; }
.callout-card .action      { font-size: 0.92rem; }
.callout-card .detail      { font-size: 0.80rem; color: #6C757D; }
.over-card   { border-left: 4px solid #DC3545; }
.under-card  { border-left: 4px solid #FD7E14; }
.ontrack-card{ border-left: 4px solid #28A745; }
</style>
""", unsafe_allow_html=True)

# ── Date Math ──────────────────────────────────────────────────────────────────
today          = date.today()
month_name     = today.strftime("%B %Y")
days_in_month  = calendar.monthrange(today.year, today.month)[1]
days_elapsed   = today.day - 1        # today doesn't count
days_remaining = days_in_month - days_elapsed

# ── Sample Data ────────────────────────────────────────────────────────────────
# Budget cap: set Budget, leave Gross Sales MTD + TACOS Cap blank
# TACOS cap:  set Gross Sales MTD + TACOS Cap, leave Budget blank
SAMPLE = pd.DataFrame([
    {"Account": "Pet Honesty",      "Budget": 45_000, "MTD Spend": 38_500, "Gross Sales MTD": 385_000, "TACOS Cap": None },
    {"Account": "First Aid Beauty", "Budget": 32_000, "MTD Spend": 29_200, "Gross Sales MTD": 365_000, "TACOS Cap": None },
    {"Account": "JSHealth",         "Budget": 28_000, "MTD Spend": 20_100, "Gross Sales MTD": 335_000, "TACOS Cap": None },
    {"Account": "Legendairy Milk",  "Budget": 18_000, "MTD Spend": 16_800, "Gross Sales MTD": 187_000, "TACOS Cap": None },
    {"Account": "CRBN Pickleball",  "Budget": 12_000, "MTD Spend":  9_400, "Gross Sales MTD": 134_000, "TACOS Cap": None },
    {"Account": "MAELYS",           "Budget": None,   "MTD Spend": 35_100, "Gross Sales MTD": 290_000, "TACOS Cap": 0.12 },
    {"Account": "Ora Organic",      "Budget": 22_000, "MTD Spend": 17_600, "Gross Sales MTD": 220_000, "TACOS Cap": None },
    {"Account": "Copper & Lux",     "Budget": 15_000, "MTD Spend": 14_200, "Gross Sales MTD": 149_000, "TACOS Cap": None },
    {"Account": "Vida Glow",        "Budget": None,   "MTD Spend": 19_100, "Gross Sales MTD": 238_000, "TACOS Cap": 0.08 },
    {"Account": "Bare Republic",    "Budget": 25_000, "MTD Spend": 18_500, "Gross Sales MTD": 264_000, "TACOS Cap": None },
    {"Account": "Needed",           "Budget": 16_000, "MTD Spend": 13_800, "Gross Sales MTD": 172_000, "TACOS Cap": None },
    {"Account": "Cymbiotika",       "Budget": None,   "MTD Spend": 34_200, "Gross Sales MTD": 340_000, "TACOS Cap": 0.10 },
    {"Account": "SiO Beauty",       "Budget": 14_000, "MTD Spend": 11_100, "Gross Sales MTD": 148_000, "TACOS Cap": None },
    {"Account": "Kosas",            "Budget": None,   "MTD Spend": 28_800, "Gross Sales MTD": 410_000, "TACOS Cap": 0.07 },
    {"Account": "Wellbel",          "Budget": 19_000, "MTD Spend": 15_200, "Gross Sales MTD": 190_000, "TACOS Cap": None },
])

# ── Compute Pacing ─────────────────────────────────────────────────────────────
def compute(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    safe_elapsed   = max(days_elapsed, 1)
    safe_remaining = max(days_remaining, 1)

    # Projected gross sales (for TACOS mode)
    gross = pd.to_numeric(df["Gross Sales MTD"], errors="coerce")
    tacos_cap = pd.to_numeric(df["TACOS Cap"], errors="coerce")
    proj_gross = gross / safe_elapsed * days_in_month

    # Effective budget: TACOS-derived if cap + sales are set, otherwise fixed budget
    budget = pd.to_numeric(df["Budget"], errors="coerce")
    eff_budget = np.where(tacos_cap.notna() & gross.notna(), tacos_cap * proj_gross, budget)
    df["Eff. Budget"] = eff_budget

    # Pacing metrics
    df["Avg Daily"]  = df["MTD Spend"] / safe_elapsed
    df["Projected"]  = df["Avg Daily"] * days_in_month
    df["Req. Daily"] = (df["Eff. Budget"] - df["MTD Spend"]) / safe_remaining
    df["Daily Adj."] = df["Req. Daily"] - df["Avg Daily"]
    df["Pacing %"]   = df["Projected"] / pd.Series(eff_budget).replace(0, np.nan).values

    # TACOS actuals (only meaningful when gross sales is provided)
    df["Actual TACOS"] = np.where(gross.notna() & (gross > 0), df["MTD Spend"] / gross, np.nan)

    # Mode label
    df["Mode"] = np.where(tacos_cap.notna() & gross.notna(), "TACOS", "Budget")

    def status(p):
        if pd.isna(p): return "—"
        if p > 1.05:   return "Over"
        if p < 0.95:   return "Under"
        return "On Track"

    df["Status"] = df["Pacing %"].apply(status)
    return df

# ── Session State ──────────────────────────────────────────────────────────────
if "accounts" not in st.session_state:
    st.session_state.accounts = SAMPLE.copy()

# ── Header ─────────────────────────────────────────────────────────────────────
st.title("PPC Budget Pacing")
st.caption(
    f"**{month_name}** &nbsp;·&nbsp; "
    f"{days_elapsed} days elapsed &nbsp;·&nbsp; "
    f"{days_remaining} days remaining &nbsp;·&nbsp; "
    f"{days_in_month} days in month",
    unsafe_allow_html=True,
)
st.divider()

# ── Editable Input Table ───────────────────────────────────────────────────────
st.subheader("Account Inputs")
st.caption(
    "**Budget cap accounts**: fill Budget, leave Gross Sales MTD + TACOS Cap blank.  "
    "**TACOS cap accounts**: fill Gross Sales MTD + TACOS Cap, leave Budget blank."
)

edited = st.data_editor(
    st.session_state.accounts,
    use_container_width=True,
    hide_index=True,
    num_rows="dynamic",
    column_config={
        "Account":        st.column_config.TextColumn("Account", width="large"),
        "Budget":         st.column_config.NumberColumn("Budget ($)",         format="$%,.0f", min_value=0, step=500),
        "MTD Spend":      st.column_config.NumberColumn("MTD Spend ($)",      format="$%,.0f", min_value=0, step=100),
        "Gross Sales MTD":st.column_config.NumberColumn("Gross Sales MTD ($)", format="$%,.0f", min_value=0, step=1000),
        "TACOS Cap":      st.column_config.NumberColumn("TACOS Cap (%)",      format="%.1f%%", min_value=0, max_value=1, step=0.001),
    },
    key="editor",
)
st.session_state.accounts = edited

df = compute(edited.dropna(subset=["Account", "MTD Spend"]))

# ── Pacing Table ───────────────────────────────────────────────────────────────
st.divider()
st.subheader("Pacing Summary")

display = df[[
    "Account", "Mode", "Eff. Budget", "MTD Spend",
    "Gross Sales MTD", "TACOS Cap", "Actual TACOS",
    "Avg Daily", "Projected", "Pacing %",
    "Status", "Req. Daily", "Daily Adj.",
]].copy()

STATUS_BG = {
    "Over":     "background-color: #FDECEA; color: #C62828",
    "Under":    "background-color: #FFF3CD; color: #856404",
    "On Track": "background-color: #D4EDDA; color: #155724",
}

def style_mode(v):
    if v == "TACOS":  return "background-color: #EDE7F6; color: #4527A0"
    if v == "Budget": return "background-color: #E3F2FD; color: #1565C0"
    return ""

def style_status(v):
    return STATUS_BG.get(v, "")

def style_adj(v):
    try:
        if v > 0: return "color: #28A745; font-weight:600"
        if v < 0: return "color: #DC3545; font-weight:600"
    except TypeError:
        pass
    return ""

def style_pacing(v):
    try:
        if v > 1.05: return "color: #DC3545; font-weight:600"
        if v < 0.95: return "color: #FD7E14; font-weight:600"
        return "color: #28A745; font-weight:600"
    except TypeError:
        return ""

def style_tacos(v):
    # Highlight actual TACOS — no cap context here, just a neutral style
    try:
        return "font-weight:600" if not pd.isna(v) else ""
    except TypeError:
        return ""

styled = (
    display.style
    .format({
        "Eff. Budget":    "${:,.0f}",
        "MTD Spend":      "${:,.0f}",
        "Gross Sales MTD":"${:,.0f}",
        "TACOS Cap":      "{:.1%}",
        "Actual TACOS":   "{:.1%}",
        "Avg Daily":      "${:,.0f}",
        "Projected":      "${:,.0f}",
        "Pacing %":       "{:.1%}",
        "Req. Daily":     "${:,.0f}",
        "Daily Adj.":     "${:+,.0f}",
    }, na_rep="—")
    .map(style_mode,   subset=["Mode"])
    .map(style_status, subset=["Status"])
    .map(style_adj,    subset=["Daily Adj."])
    .map(style_pacing, subset=["Pacing %"])
    .map(style_tacos,  subset=["Actual TACOS"])
)

st.dataframe(styled, use_container_width=True, hide_index=True, height=560)

# ── Callout Cards ──────────────────────────────────────────────────────────────
st.divider()
st.subheader("Account Callouts")

over     = df[df["Status"] == "Over"].sort_values("Daily Adj.")
under    = df[df["Status"] == "Under"].sort_values("Daily Adj.", ascending=False)
on_track = df[df["Status"] == "On Track"]

col_under, col_on, col_over = st.columns(3)

def detail_line(row):
    base = f"Projected ${row['Projected']:,.0f} &nbsp;·&nbsp; Eff. Budget ${row['Eff. Budget']:,.0f}"
    if row["Mode"] == "TACOS" and not pd.isna(row["Actual TACOS"]):
        base += f" &nbsp;·&nbsp; TACOS {row['Actual TACOS']:.1%} vs {row['TACOS Cap']:.1%} cap"
    else:
        gap = row["Eff. Budget"] - row["Projected"]
        sign = "Gap" if gap > 0 else "Overage"
        base += f" &nbsp;·&nbsp; {sign} ${abs(gap):,.0f}"
    return base

with col_under:
    st.markdown(f"#### 🟡 Under-Pacing &nbsp;<span style='font-size:0.85rem;color:#6C757D'>({len(under)})</span>", unsafe_allow_html=True)
    if under.empty:
        st.caption("No accounts under-pacing.")
    for _, row in under.iterrows():
        st.markdown(
            f'<div class="callout-card under-card">'
            f'<div class="account-name">{row["Account"]} <span style="font-size:0.75rem;color:#6C757D">({row["Mode"]})</span></div>'
            f'<div class="action">➕ Add <strong>${row["Daily Adj."]:,.0f}/day</strong> to hit target</div>'
            f'<div class="detail">{detail_line(row)}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

with col_on:
    st.markdown(f"#### 🟢 On Track &nbsp;<span style='font-size:0.85rem;color:#6C757D'>({len(on_track)})</span>", unsafe_allow_html=True)
    if on_track.empty:
        st.caption("No accounts on track.")
    for _, row in on_track.iterrows():
        adj = row["Daily Adj."]
        action = f"➕ Add ${adj:,.0f}/day" if adj > 0 else f"✂️ Cut ${abs(adj):,.0f}/day"
        st.markdown(
            f'<div class="callout-card ontrack-card">'
            f'<div class="account-name">{row["Account"]} <span style="font-size:0.75rem;color:#6C757D">({row["Mode"]})</span></div>'
            f'<div class="action">{action} to stay on track</div>'
            f'<div class="detail">{detail_line(row)}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

with col_over:
    st.markdown(f"#### 🔴 Over-Pacing &nbsp;<span style='font-size:0.85rem;color:#6C757D'>({len(over)})</span>", unsafe_allow_html=True)
    if over.empty:
        st.caption("No accounts over-pacing.")
    for _, row in over.iterrows():
        st.markdown(
            f'<div class="callout-card over-card">'
            f'<div class="account-name">{row["Account"]} <span style="font-size:0.75rem;color:#6C757D">({row["Mode"]})</span></div>'
            f'<div class="action">✂️ Cut <strong>${abs(row["Daily Adj."]):,.0f}/day</strong> to meet target</div>'
            f'<div class="detail">{detail_line(row)}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
