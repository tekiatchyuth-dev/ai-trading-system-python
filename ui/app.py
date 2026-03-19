"""
Streamlit Dashboard for Multi-Agent AI Trading System.
Run: streamlit run ui/app.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from streamlit_option_menu import option_menu
from datetime import datetime

st.set_page_config(
    page_title="AI Trading System",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Dark theme CSS ────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #0d1117; color: #c9d1d9; }
    [data-testid="stSidebar"] { background-color: #161b22; }
    .stSelectbox label, .stTextInput label { color: #8b949e; }
    .metric-card { background: #161b22; border-radius: 8px; padding: 16px;
        border: 1px solid #30363d; margin: 4px; }
    .signal-CALL { color: #3fb950; font-weight: bold; font-size: 24px; }
    .signal-PUT { color: #f85149; font-weight: bold; font-size: 24px; }
    .signal-NO_TRADE { color: #8b949e; font-weight: bold; font-size: 24px; }
    .agent-row { background: #161b22; border-radius: 6px; padding: 12px;
        margin: 6px 0; border-left: 4px solid #30363d; }
    .agent-BUY { border-left-color: #3fb950 !important; }
    .agent-SELL { border-left-color: #f85149 !important; }
    .agent-NEUTRAL { border-left-color: #8b949e !important; }
    .confidence-bar { height: 8px; border-radius: 4px; margin-top: 4px; }
</style>
""", unsafe_allow_html=True)


# ── State helpers ─────────────────────────────────────────────────────────────
if "last_report" not in st.session_state:
    st.session_state.last_report = None
if "last_scan" not in st.session_state:
    st.session_state.last_scan = None


def _get_engine():
    from core_engine import CoreAnalysisEngine
    from scanner import MarketScanner
    from brokers import MockBroker
    broker = MockBroker()
    return CoreAnalysisEngine(broker), MarketScanner(broker)


engine, scanner = _get_engine()


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📈 AI Trading System")
    st.markdown("---")
    page = option_menu(
        menu_title=None,
        options=["Symbol Analyzer", "Market Scanner", "Agent Details", "Settings"],
        icons=["graph-up", "search", "cpu", "gear"],
        default_index=0,
    )
    st.markdown("---")
    st.markdown("**Configured**")
    from config import CONFIG
    st.code(
        f"Broker: {CONFIG['broker']['active']}\n"
        f"LLM:    {CONFIG['llm']['active']}\n"
        f"Mode:   {'Paper' if CONFIG['system']['paper_trading'] else 'Live'}",
        language="yaml",
    )


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — SYMBOL ANALYZER
# ═══════════════════════════════════════════════════════════════════════════════
if page == "Symbol Analyzer":
    st.title("Symbol Analyzer")
    st.caption("Multi-agent analysis for a single NSE symbol")

    col1, col2, col3 = st.columns([3, 2, 1])
    with col1:
        from scanner.market_scanner import NIFTY50_SYMBOLS, SYMBOL_NAMES
        symbols = ["NIFTY", "BANKNIFTY"] + NIFTY50_SYMBOLS[:20]
        symbol_labels = [f"{s} — {SYMBOL_NAMES.get(s, s)}" for s in symbols]
        idx = st.selectbox("Select Symbol", range(len(symbols)),
                           format_func=lambda i: symbol_labels[i])
        selected = symbols[idx]
    with col2:
        timeframe = st.selectbox("Timeframe", ["1m", "5m", "15m", "30m", "1h", "1d"], index=2)
    with col3:
        st.markdown("##")
        run = st.button("🔍 Analyze", use_container_width=True, type="primary")

    if run:
        with st.spinner(f"Running 5-agent analysis on {selected}..."):
            report = engine.analyze(selected, timeframe)
            st.session_state.last_report = report

    report = st.session_state.last_report
    if report:
        md = report.market_data
        sig = report.final_signal
        sig_color = {"CALL": "#3fb950", "PUT": "#f85149", "NO_TRADE": "#8b949e"}.get(sig, "#8b949e")

        # ── Signal Banner ────────────────────────────────────────────────────
        st.markdown(
            f"""<div style="background:#161b22;border-radius:10px;padding:20px;
                border:2px solid {sig_color};text-align:center;margin:16px 0;">
                <span style="font-size:36px;font-weight:900;color:{sig_color};">{sig}</span>
                <br><span style="color:#8b949e;">Confidence: {report.confidence*100:.1f}%</span>
            </div>""", unsafe_allow_html=True
        )

        # ── Metrics Row ──────────────────────────────────────────────────────
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        pct_color = "normal" if md["changePercent"] >= 0 else "inverse"
        c1.metric("LTP", f"₹{md['ltp']:,.2f}", f"{md['change']:+.2f}")
        c2.metric("Change %", f"{md['changePercent']:+.2f}%")
        c3.metric("RSI", f"{md['rsi']:.1f}")
        c4.metric("Stop Loss", f"₹{report.stop_loss:,.2f}")
        c5.metric("Target", f"₹{report.target:,.2f}")
        c6.metric("R:R", f"1:{report.risk_reward}")

        st.markdown("---")
        st.subheader("Agent Results")

        for agent in report.agent_outputs:
            a_sig = agent.signal.value if hasattr(agent.signal, "value") else str(agent.signal)
            colors = {"BUY": "#3fb950", "SELL": "#f85149", "NEUTRAL": "#8b949e"}
            c = colors.get(a_sig, "#8b949e")
            conf_pct = int(agent.confidence * 100)
            st.markdown(
                f"""<div class="agent-row agent-{a_sig}">
                    <strong style="color:{c};">{a_sig}</strong> &nbsp;|&nbsp; 
                    <strong>{agent.agent}</strong> &nbsp;|&nbsp;
                    Confidence: {conf_pct}%
                    <div class="confidence-bar" 
                         style="width:{conf_pct}%;background:{c};"></div>
                    <small style="color:#8b949e;">{agent.reasoning}</small>
                </div>""", unsafe_allow_html=True
            )

        st.markdown("---")
        st.markdown(f"**Decision Reasoning**\n\n{report.reasoning}")
        st.caption(f"Analysis at {report.timestamp}")

        with st.expander("Raw JSON Output"):
            st.json(report.to_dict())


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — MARKET SCANNER
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Market Scanner":
    st.title("Market Scanner")
    st.caption("Scan the entire market universe for AI-powered trade opportunities")

    col1, col2, col3 = st.columns([3, 2, 1])
    with col1:
        universe = st.selectbox("Universe", ["NIFTY50", "BANKNIFTY", "ALL"])
    with col2:
        top_n = st.slider("Top N results", 5, 50, 20)
    with col3:
        st.markdown("##")
        scan_btn = st.button("🚀 Scan", use_container_width=True, type="primary")

    if scan_btn:
        with st.spinner(f"Scanning {universe} universe..."):
            result = scanner.scan(universe=universe, top_n=top_n)
            st.session_state.last_scan = result
            st.success(f"Scanned {result['scannedCount']} symbols — "
                       f"{len(result['opportunities'])} opportunities found")

    scan = st.session_state.last_scan
    if scan and scan.get("opportunities"):
        import pandas as pd
        rows = []
        for opp in scan["opportunities"]:
            sig = opp["finalSignal"]
            rows.append({
                "Symbol": opp["symbol"],
                "Name": opp["name"],
                "Signal": sig,
                "Confidence": f"{opp['confidence']*100:.1f}%",
                "LTP": f"₹{opp['ltp']:,.2f}",
                "Change": f"{opp['changePercent']:+.2f}%",
                "Stop Loss": f"₹{opp['stopLoss']:,.2f}",
                "Target": f"₹{opp['target']:,.2f}",
                "R:R": f"1:{opp['riskReward']}",
            })
        df = pd.DataFrame(rows)

        def _color_signal(val):
            if val == "CALL":
                return "background-color: #0d2612; color: #3fb950"
            elif val == "PUT":
                return "background-color: #2d0c0c; color: #f85149"
            return ""

        st.dataframe(
            df.style.applymap(_color_signal, subset=["Signal"]),
            use_container_width=True, height=600,
        )
        st.caption(f"Scan at {scan['timestamp']} · {scan['scannedCount']} symbols analyzed")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — AGENT DETAILS
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Agent Details":
    st.title("Agent Architecture")

    agents_info = [
        {"name": "RSI Agent", "weight": "20%", "strategy": "Relative Strength Index",
         "description": "Detects overbought/oversold conditions. Generates BUY at RSI < 30 and SELL at RSI > 70.",
         "config_key": "rsi"},
        {"name": "Moving Average Agent", "weight": "20%", "strategy": "SMA/EMA Crossovers",
         "description": "Identifies golden cross (SMA20 > SMA50) and death cross patterns with EMA9 alignment.",
         "config_key": "moving_average"},
        {"name": "Smart Money Concept Agent", "weight": "25%", "strategy": "Order Blocks & FVGs",
         "description": "Detects institutional activity: order blocks, fair value gaps, HH/HL/LL/LH market structure.",
         "config_key": "smart_money"},
        {"name": "Volume Agent", "weight": "15%", "strategy": "Volume Analysis",
         "description": "Identifies institutional accumulation/distribution via volume spikes and buy/sell pressure.",
         "config_key": "volume"},
        {"name": "News Sentiment Agent", "weight": "20%", "strategy": "LLM Sentiment Analysis",
         "description": "Uses LLM to analyze news headlines for bullish/bearish sentiment on the symbol.",
         "config_key": "news_sentiment"},
    ]

    for a in agents_info:
        with st.expander(f"🤖 {a['name']} — Weight: {a['weight']}"):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**Strategy:** {a['strategy']}")
                st.markdown(a["description"])
            with col2:
                cfg = CONFIG["agents"][a["config_key"]]
                st.json(cfg)

    st.markdown("---")
    st.subheader("Aggregation Logic")
    st.markdown("""
```
weighted_score = Σ (agent_weight / total_weight) × agent_score

if confidence ≥ min_confidence:
    if weighted_score > 0.05:  → CALL
    if weighted_score < -0.05: → PUT
    else:                      → NO TRADE

Stop Loss  = LTP ± ATR × 1.5
Target     = LTP ± ATR × 2.5
```
""")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — SETTINGS
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "Settings":
    st.title("Configuration")
    st.markdown("Edit `config/config.yaml` to change any setting. Reload app to apply.")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Broker Settings")
        st.info(f"Active broker: **{CONFIG['broker']['active'].upper()}**")
        st.markdown("Switch broker via `config.yaml → broker.active`")
        st.code("Options:\n  mock      - No credentials needed\n  zerodha   - Kite Connect API\n  angelone  - Angel One API", "yaml")

    with col2:
        st.subheader("LLM Settings")
        st.info(f"Active LLM: **{CONFIG['llm']['active'].upper()}**")
        st.code("Options:\n  mock    - No API key needed\n  openai  - GPT-4o-mini\n  ollama  - Local LLaMA3", "yaml")

    st.markdown("---")
    st.subheader("Current Config")
    import yaml
    with open("config/config.yaml") as f:
        config_text = f.read()
    st.code(config_text, language="yaml")
