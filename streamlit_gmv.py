import streamlit as st
import pandas as pd

# ── Brand config ──────────────────────────────────────────────────────────────
PRIMARY = "#00c493"
LIGHT   = "#89FFBC"
BG      = "#F7F7F7"
BLACK   = "#000000"

st.set_page_config(page_title="GMV Impact Model — AI Trip Builder", layout="wide")

st.markdown(f"""
<style>
  .stApp {{ background-color: {BG}; }}
  input, .stNumberInput input {{
    font-size: 16px !important;
    background-color: #ffffff !important;
    border: 1px solid #cccccc !important;
    border-radius: 6px !important;
    color: {BLACK} !important;
  }}
  .stSlider > div > div > div > div {{ background: {PRIMARY} !important; }}
  .section-header {{
    font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
    text-transform: uppercase; color: #666666;
    margin: 1.5rem 0 0.75rem;
    border-bottom: 1px solid #e0e0e0; padding-bottom: 6px;
  }}
  .metric-card {{
    background: #ffffff; border-radius: 10px;
    padding: 16px 20px; border: 1px solid #e0e0e0;
  }}
  .metric-card .mlabel {{ font-size: 12px; color: #888888; margin-bottom: 4px; }}
  .metric-card .mval   {{ font-size: 24px; font-weight: 600; color: {BLACK}; }}
  .metric-card .mlift  {{ font-size: 13px; color: {PRIMARY}; margin-top: 2px; font-weight: 500; }}
  h1, h2, h3 {{ color: {BLACK}; }}
  footer {{ visibility: hidden; }}
</style>
""", unsafe_allow_html=True)

# ── Constants ─────────────────────────────────────────────────────────────────
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

# Southern hemisphere: off=Jan-Mar+Nov-Dec, pre=Apr-Jun, peak=Jul-Aug, late=Sep-Oct
SEASON_MAP = ["off","off","off","pre","pre","pre","peak","peak","late","late","off","off"]

SEASONS = {
    "peak": {"label": "Peak season",  "months": "Jul, Aug"},
    "late": {"label": "Late season",  "months": "Sep, Oct"},
    "pre":  {"label": "Pre-season",   "months": "Apr, May, Jun"},
    "off":  {"label": "Off-season",   "months": "Nov – Mar"},
}
SEASON_ORDER = ["peak","late","pre","off"]

# Monthly actuals
MONTHLY_ACTUALS = pd.DataFrame({
    "Month": MONTHS,
    "Users":        [16428,21562,19346,21126,21077,51702,70346,48902,17855,7465,10082,15142],
    "Conversion":   [23.41,13.40,14.92,22.38,15.72,23.31,31.29,37.80,35.14,18.90,21.78,23.96],
    "AOV":          [149.38,464.79,449.92,354.13,728.17,361.27,272.91,242.50,203.12,180.25,220.83,159.60],
})

# Season defaults = average of monthly actuals per season
def season_defaults():
    rows = []
    for sk, sm in zip(SEASON_MAP, range(12)):
        rows.append({"season": sk,
                     "mau":  MONTHLY_ACTUALS["Users"].iloc[sm],
                     "conv": MONTHLY_ACTUALS["Conversion"].iloc[sm],
                     "aov":  MONTHLY_ACTUALS["AOV"].iloc[sm]})
    df = pd.DataFrame(rows)
    return {sk: {"mau":  round(df[df.season==sk]["mau"].mean()),
                 "conv": round(df[df.season==sk]["conv"].mean(), 2),
                 "aov":  round(df[df.season==sk]["aov"].mean(), 2)}
            for sk in SEASONS}

DEFAULTS = season_defaults()

SCENARIO_PRESETS = {
    "Conservative": {"adoption": 10, "conv_lift": 15, "aov_lift":  5},
    "Base case":    {"adoption": 20, "conv_lift": 25, "aov_lift": 10},
    "Optimistic":   {"adoption": 40, "conv_lift": 40, "aov_lift": 20},
}

def fmt_currency(v):
    if v >= 1_000_000: return f"${v/1_000_000:.1f}M"
    if v >= 1_000:     return f"${v/1_000:,.0f}K"
    return f"${v:,.0f}"

# ── Title ─────────────────────────────────────────────────────────────────────
st.markdown(f"<h2 style='margin-bottom:0;color:{BLACK}'>GMV Impact Model</h2>", unsafe_allow_html=True)
st.markdown("<p style='color:#888888;margin-top:4px;margin-bottom:1.5rem'>AI Trip Builder · Southern Hemisphere Ski</p>", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("<div class='section-header'>Scenario</div>", unsafe_allow_html=True)
    scenario = st.radio("", list(SCENARIO_PRESETS.keys()), index=1, label_visibility="collapsed")
    preset   = SCENARIO_PRESETS[scenario]

    st.markdown("<div class='section-header'>AI trip builder assumptions</div>", unsafe_allow_html=True)
    adoption  = st.slider("Feature adoption rate (%)",        1,  80, preset["adoption"])
    conv_lift = st.slider("Conversion lift for adopters (%)", 0, 100, preset["conv_lift"])
    aov_lift  = st.slider("AOV uplift for adopters (%)",      0,  50, preset["aov_lift"])

    st.markdown("<div class='section-header'>Baseline mode</div>", unsafe_allow_html=True)
    use_monthly = st.toggle("Use monthly actuals", value=False)

# ── Season inputs ─────────────────────────────────────────────────────────────
st.markdown("<div class='section-header'>Season baselines</div>", unsafe_allow_html=True)

season_vals = {}
cols = st.columns(4)
for i, sk in enumerate(SEASON_ORDER):
    sinfo = SEASONS[sk]
    with cols[i]:
        st.markdown(f"""
        <div style='font-size:13px;font-weight:600;color:{BLACK};margin-bottom:2px'>{sinfo['label']}</div>
        <div style='font-size:11px;color:#888888;margin-bottom:10px'>{sinfo['months']}</div>
        """, unsafe_allow_html=True)
        disabled = use_monthly
        mau  = st.number_input("MAU",           value=DEFAULTS[sk]["mau"],  step=1000,  key=f"mau_{sk}",  format="%d",    disabled=disabled)
        conv = st.number_input("Conv rate (%)",  value=DEFAULTS[sk]["conv"], step=0.1,   key=f"conv_{sk}", format="%.2f%%", disabled=disabled)
        aov  = st.number_input("AOV ($)",        value=DEFAULTS[sk]["aov"],  step=10.0,  key=f"aov_{sk}",  format="$%.2f", disabled=disabled)
        season_vals[sk] = {"mau": mau, "conv": conv, "aov": aov}

if use_monthly:
    st.caption("Using monthly actuals — season inputs disabled.")

# ── Compute ───────────────────────────────────────────────────────────────────
rows = []
for i, m in enumerate(MONTHS):
    sk = SEASON_MAP[i]
    if use_monthly:
        mau  = MONTHLY_ACTUALS["Users"].iloc[i]
        conv = MONTHLY_ACTUALS["Conversion"].iloc[i] / 100
        aov  = MONTHLY_ACTUALS["AOV"].iloc[i]
    else:
        mau  = season_vals[sk]["mau"]
        conv = season_vals[sk]["conv"] / 100
        aov  = season_vals[sk]["aov"]

    base_gmv  = mau * conv * aov
    adopters  = mau * (adoption / 100)
    new_conv  = conv * (1 + conv_lift / 100)
    new_aov   = aov  * (1 + aov_lift  / 100)
    new_gmv   = (mau - adopters) * conv * aov + adopters * new_conv * new_aov
    rows.append({"Month": m, "Season": SEASONS[sk]["label"],
                 "Baseline GMV": base_gmv,
                 "Incremental GMV": new_gmv - base_gmv,
                 "New GMV": new_gmv})

df = pd.DataFrame(rows)
total_base = df["Baseline GMV"].sum()
total_incr = df["Incremental GMV"].sum()
total_new  = df["New GMV"].sum()
lift_pct   = total_incr / total_base * 100 if total_base else 0

# ── Summary cards ─────────────────────────────────────────────────────────────
st.markdown("<div class='section-header'>Annual summary</div>", unsafe_allow_html=True)
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f"""<div class='metric-card'>
      <div class='mlabel'>Baseline annual GMV</div>
      <div class='mval'>{fmt_currency(total_base)}</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class='metric-card'>
      <div class='mlabel'>Incremental annual GMV</div>
      <div class='mval'>{fmt_currency(total_incr)}</div>
      <div class='mlift'>+{lift_pct:.1f}% lift</div>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div class='metric-card'>
      <div class='mlabel'>New annual GMV</div>
      <div class='mval'>{fmt_currency(total_new)}</div>
    </div>""", unsafe_allow_html=True)

# ── By-season breakdown ───────────────────────────────────────────────────────
st.markdown("<div class='section-header'>By season</div>", unsafe_allow_html=True)
season_summary = df.groupby("Season")[["Baseline GMV","Incremental GMV"]].sum().reset_index()
ordered_labels = [SEASONS[k]["label"] for k in SEASON_ORDER]
season_summary["Season"] = pd.Categorical(season_summary["Season"], categories=ordered_labels, ordered=True)
season_summary = season_summary.sort_values("Season")
season_summary["Lift %"]          = (season_summary["Incremental GMV"] / season_summary["Baseline GMV"] * 100).round(1).apply(lambda x: f"+{x:.1f}%")
season_summary["Baseline GMV"]    = season_summary["Baseline GMV"].apply(fmt_currency)
season_summary["Incremental GMV"] = season_summary["Incremental GMV"].apply(fmt_currency)
st.dataframe(season_summary, use_container_width=True, hide_index=True)

# ── Monthly chart ─────────────────────────────────────────────────────────────
st.markdown("<div class='section-header'>Monthly GMV — baseline vs. with AI builder</div>", unsafe_allow_html=True)
chart_df = df[["Month","Baseline GMV","Incremental GMV"]].set_index("Month")
st.bar_chart(chart_df, color=[BLACK, PRIMARY], use_container_width=True)

# ── Monthly detail ────────────────────────────────────────────────────────────
with st.expander("Monthly detail table"):
    display_df = df.copy()
    display_df["Baseline GMV"]    = display_df["Baseline GMV"].apply(fmt_currency)
    display_df["Incremental GMV"] = display_df["Incremental GMV"].apply(fmt_currency)
    display_df["New GMV"]         = display_df["New GMV"].apply(fmt_currency)
    st.dataframe(display_df, use_container_width=True, hide_index=True)

# ── Raw actuals ───────────────────────────────────────────────────────────────
with st.expander("Monthly actuals (source data)"):
    display_actuals = MONTHLY_ACTUALS.copy()
    display_actuals["Conversion"] = display_actuals["Conversion"].apply(lambda x: f"{x:.2f}%")
    display_actuals["AOV"]        = display_actuals["AOV"].apply(lambda x: f"${x:,.2f}")
    display_actuals["Users"]      = display_actuals["Users"].apply(lambda x: f"{x:,}")
    st.dataframe(display_actuals, use_container_width=True, hide_index=True)
