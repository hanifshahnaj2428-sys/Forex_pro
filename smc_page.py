from datetime import datetime, timedelta
import json
import math
import pytz
import streamlit as st
import streamlit.components.v1 as components

BD_TZ = pytz.timezone("Asia/Dhaka")

TIMEFRAME_CONFIG = {
    "4H": (240, 44, "হায়ার টাইমফ্রেম বায়াস ও মেজর জোন"),
    "1H": (60, 48, "স্ট্রাকচার শিফট (BOS/CHoCH) ও POI"),
    "30m": (30, 52, "মিড-টাইমফ্রেম পুলব্যাক ও FVG/OB"),
    "15m": (15, 56, "এন্ট্রি রিফাইনমেন্ট ও লিকুইডিটি সুইপ"),
    "5m": (5, 60, "প্রিসিসন এক্সিকিউশন / ট্রিগার"),
}


def _fmt_price(pair: str, val: float) -> str:
    if "XAU" in pair or "ETH" in pair:
        return f"{val:,.2f}"
    if "JPY" in pair:
        return f"{val:,.3f}"
    return f"{val:,.5f}"


def _build_candles(
    pair: str,
    pdh: float,
    pdl: float,
    current: float,
    step_minutes: int,
    bars: int,
) -> list[dict]:
    low_bound = min(pdl, current)
    high_bound = max(pdh, current)
    span = max(high_bound - low_bound, abs(current) * 0.0025, 1e-4)
    mid = (low_bound + high_bound) / 2.0
    amp = span * 0.38
    decimals = 2 if ("XAU" in pair or "ETH" in pair) else (3 if "JPY" in pair else 5)

    start_dt = datetime.now(BD_TZ) - timedelta(minutes=step_minutes * bars)
    candles = []
    prev_close = round(max(low_bound, min(high_bound, mid)), decimals)

    for i in range(bars):
        t_sec = int((start_dt + timedelta(minutes=step_minutes * i)).timestamp())
        wave = math.sin(i * 0.45) * amp + math.cos(i * 0.21) * (amp * 0.42)
        raw_close = mid + wave
        if i == bars - 1:
            raw_close = current

        close_p = round(max(low_bound * 0.9985, min(high_bound * 1.0015, raw_close)), decimals)
        open_p = prev_close
        wick = abs(close_p - open_p) * 0.6 + span * 0.05
        high_p = round(max(open_p, close_p) + wick, decimals)
        low_p = round(min(open_p, close_p) - wick, decimals)

        candles.append(
            {
                "time": t_sec,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "close": close_p,
            }
        )
        prev_close = close_p

    return candles


def _render_smc_chart(
    pair: str,
    tf_label: str,
    pdh: float,
    pdl: float,
    eq_price: float,
    ob_price: float,
    step_minutes: int,
    bars: int,
) -> None:
    candles_json = json.dumps(_build_candles(pair, pdh, pdl, ob_price, step_minutes, bars))
    show_sec = "true" if tf_label in ("15m", "5m") else "false"

    html = (
        '<div style="position:relative; width:100%; height:280px; border-radius:10px; overflow:hidden; border:1px solid #2a2e39; background:#131722;">'
        f'<div style="position:absolute; top:8px; left:10px; z-index:10; background:rgba(19,23,34,0.9); border:1px solid #2a2e39; padding:3px 8px; border-radius:6px; font-size:11px; color:#d1d4dc; font-family:JetBrains Mono,monospace;">'
        f'<b>SMC স্ক্যান · {pair} ({tf_label})</b>'
        "</div>"
        '<div id="smc_chart_box" style="width:100%; height:100%;"></div>'
        "</div>"
        '<script src="https://unpkg.com/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"></script>'
        "<script>"
        "const container = document.getElementById('smc_chart_box');"
        "const chart = LightweightCharts.createChart(container, {"
        "width: container.clientWidth,"
        "height: 280,"
        "layout: { background: { type: 'solid', color: '#131722' }, textColor: '#b2b5be' },"
        "grid: { vertLines: { color: 'rgba(42, 46, 57, 0.55)' }, horzLines: { color: 'rgba(42, 46, 57, 0.55)' } },"
        "rightPriceScale: { borderColor: '#2a2e39' },"
        f"timeScale: {{ borderColor: '#2a2e39', timeVisible: true, secondsVisible: {show_sec} }}"
        "});"
        "const series = chart.addCandlestickSeries({"
        "upColor: '#26a69a', downColor: '#ef5350', borderVisible: false,"
        "wickUpColor: '#26a69a', wickDownColor: '#ef5350'"
        "});"
        "series.setData(" + candles_json + ");"
        "series.createPriceLine({"
        f"price: {pdh}, color: '#2962ff', lineWidth: 2, lineStyle: LightweightCharts.LineStyle.Dashed,"
        "axisLabelVisible: true, title: 'PDH (BSL)'"
        "});"
        "series.createPriceLine({"
        f"price: {eq_price}, color: '#9598a1', lineWidth: 1, lineStyle: LightweightCharts.LineStyle.Dotted,"
        "axisLabelVisible: true, title: '50% EQ'"
        "});"
        "series.createPriceLine({"
        f"price: {pdl}, color: '#f7a600', lineWidth: 2, lineStyle: LightweightCharts.LineStyle.Dashed,"
        "axisLabelVisible: true, title: 'PDL (SSL)'"
        "});"
        "series.createPriceLine({"
        f"price: {ob_price}, color: '#26a69a', lineWidth: 2, lineStyle: LightweightCharts.LineStyle.Solid,"
        "axisLabelVisible: true, title: 'OB / POI'"
        "});"
        "chart.timeScale().fitContent();"
        "window.addEventListener('resize', () => { chart.applyOptions({ width: container.clientWidth }); });"
        "</script>"
    )
    components.html(html, height=288)


def render_smc_tool(data: dict) -> None:
    st.markdown(
        '<div style="font-size:18px; color:#ffffff; margin-bottom:10px;"><b>🧠 ADVANCE SMC TOOL • সিঙ্গেল-পেয়ার স্ক্যানার</b></div>',
        unsafe_allow_html=True,
    )

    pairs = data.get("pairs", {})
    pair_keys = list(pairs.keys()) if pairs else ["XAU/USD"]

    with st.container(border=True):
        c1, c2 = st.columns([2, 1])
        selected_pair = c1.selectbox("**স্ক্যান করার পেয়ার**", pair_keys, key="smc_scan_pair")
        selected_tf = c2.selectbox(
            "**টাইমফ্রেম**",
            ["4H", "1H", "30m", "15m", "5m"],
            index=1,
            key="smc_scan_tf",
        )

        default_cfg = pairs.get(selected_pair, {"pdh": 2700.0, "pdl": 2650.0, "current": 2675.0})
        s1, s2, s3 = st.columns(3)
        swing_high = s1.number_input(
            "**হাই / PDH**",
            value=float(default_cfg.get("pdh", 1.0)),
            format="%.5f",
            key="smc_high_val",
        )
        swing_low = s2.number_input(
            "**লো / PDL**",
            value=float(default_cfg.get("pdl", 0.5)),
            format="%.5f",
            key="smc_low_val",
        )
        curr_price = s3.number_input(
            "**বর্তমান প্রাইস**",
            value=float(default_cfg.get("current", 0.75)),
            format="%.5f",
            key="smc_curr_val",
        )

        bias = st.selectbox(
            "**মার্কেট বায়াস**",
            ["Bullish (BOS / CHoCH)", "Bearish (BOS / CHoCH)", "Range / Liquidity"],
            key="smc_bias_val",
        )

        st.markdown("**SMC চেকলিস্ট উপাদান**")
        k1, k2, k3 = st.columns(3)
        sweep_ok = k1.checkbox("**লিকুইডিটি সুইপ**", value=True, key="smc_chk_sweep")
        shift_ok = k2.checkbox("**BOS / CHoCH**", value=True, key="smc_chk_shift")
        zone_ok = k3.checkbox("**OB / FVG জোন**", value=True, key="smc_chk_zone")

        custom_rules_note = st.text_area(
            "**আপনার নির্ধারিত SMC শর্ত / নোট (যেমন: Session Sweep, OTE, Breaker Block)**",
            value="",
            placeholder="আপনি SMC টুলে যে নির্দিষ্ট শর্ত বা উপাদানগুলো রাখতে চান তা এখানে লিখে রাখুন...",
            height=68,
            key="smc_custom_rules",
        )

        run_scan = st.button("🔍 অ্যানালাইসিস করুন", key="smc_run_analysis_btn")

    if "smc_scan_result" not in st.session_state:
        st.session_state["smc_scan_result"] = None

    if run_scan:
        eq_50 = (swing_high + swing_low) / 2.0
        zone_label = (
            "প্রিমিয়াম জোন (৫০% এর ওপরে)"
            if curr_price >= eq_50
            else "ডিসকাউন্ট জোন (৫০% এর নিচে)"
        )
        zone_color = "#ef5350" if curr_price >= eq_50 else "#26a69a"

        if "Bullish" in bias:
            poi_price = swing_low + (eq_50 - swing_low) * 0.35
            target_price = swing_high
        elif "Bearish" in bias:
            poi_price = eq_50 + (swing_high - eq_50) * 0.65
            target_price = swing_low
        else:
            poi_price = eq_50
            target_price = swing_high if curr_price < eq_50 else swing_low

        step_min, bar_cnt, tf_desc = TIMEFRAME_CONFIG[selected_tf]
        checks_done = sum([sweep_ok, shift_ok, zone_ok])

        st.session_state["smc_scan_result"] = {
            "pair": selected_pair,
            "tf": selected_tf,
            "tf_desc": tf_desc,
            "bias": bias,
            "pdh": swing_high,
            "pdl": swing_low,
            "current": curr_price,
            "eq_50": eq_50,
            "poi_price": poi_price,
            "target_price": target_price,
            "zone_label": zone_label,
            "zone_color": zone_color,
            "checks_done": checks_done,
            "step_min": step_min,
            "bar_cnt": bar_cnt,
            "custom_rules": custom_rules_note.strip(),
            "scanned_at": datetime.now(BD_TZ).strftime("%H:%M:%S BD"),
        }

    res = st.session_state.get("smc_scan_result")
    if not res:
        st.info(
            "**পেয়ার ও টাইমফ্রেম (`4H`, `1H`, `30m`, `15m`, `5m`) বেছে নিয়ে ওপরের '🔍 অ্যানালাইসিস করুন' বাটনে চাপুন। শুধু নির্বাচিত পেয়ারটিই স্ক্যান হবে।**"
        )
        return

    custom_html = ""
    if res["custom_rules"]:
        safe_rules = res["custom_rules"].replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
        custom_html = (
            '<div style="font-size:12px; color:#d1d4dc; margin-top:6px; padding-top:6px; border-top:1px solid #2a2e39;">'
            f'<b>কাস্টম SMC শর্ত:</b> {safe_rules}'
            "</div>"
        )

    result_card = (
        '<div class="tv-panel">'
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">'
        f'<span style="font-size:15px; color:#ffffff;"><b>{res["pair"]} · {res["tf"]} স্ক্যান</b></span>'
        f'<span class="mono" style="font-size:11px; color:#9598a1;"><b>{res["scanned_at"]}</b></span>'
        "</div>"
        f'<div style="font-size:12px; color:#9598a1; margin-bottom:8px;"><b>ফোকাস:</b> {res["tf_desc"]} · <b>বায়াস:</b> {res["bias"]}</div>'
        '<div class="mono" style="display:flex; justify-content:space-between; font-size:12px; color:#d1d4dc; margin-bottom:6px;">'
        f'<span><b>50% EQ: {_fmt_price(res["pair"], res["eq_50"])}</b></span>'
        f'<span style="color:#26a69a;"><b>POI / OB: {_fmt_price(res["pair"], res["poi_price"])}</b></span>'
        f'<span style="color:#5b8cff;"><b>টার্গেট: {_fmt_price(res["pair"], res["target_price"])}</b></span>'
        "</div>"
        '<div style="display:flex; justify-content:space-between; align-items:center; font-size:12px;">'
        f'<span style="color:{res["zone_color"]};"><b>{res["zone_label"]}</b></span>'
        f'<span style="color:#f7a600;"><b>কনফার্মেশন: {res["checks_done"]}/৩</b></span>'
        "</div>"
        f"{custom_html}"
        "</div>"
    )
    st.markdown(result_card, unsafe_allow_html=True)

    _render_smc_chart(
        res["pair"],
        res["tf"],
        res["pdh"],
        res["pdl"],
        res["eq_50"],
        res["poi_price"],
        res["step_min"],
        res["bar_cnt"],
    )
