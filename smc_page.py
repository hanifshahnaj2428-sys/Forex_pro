from datetime import datetime, timedelta
import json
import math
import pytz
import streamlit as st
import streamlit.components.v1 as components

BD_TZ = pytz.timezone("Asia/Dhaka")


def _fmt_price(pair: str, val: float) -> str:
    if "XAU" in pair or "ETH" in pair:
        return f"{val:,.2f}"
    if "JPY" in pair:
        return f"{val:,.3f}"
    return f"{val:,.5f}"


def _build_smc_candles(
    pair: str,
    pdh: float,
    pdl: float,
    current: float,
    bars: int = 40,
) -> list[dict]:
    low_bound = min(pdl, current)
    high_bound = max(pdh, current)
    span = max(high_bound - low_bound, abs(current) * 0.0025, 1e-4)
    mid = (low_bound + high_bound) / 2.0
    amp = span * 0.38
    decimals = 2 if ("XAU" in pair or "ETH" in pair) else (3 if "JPY" in pair else 5)

    start_dt = datetime.now(BD_TZ) - timedelta(hours=bars)
    candles = []
    prev_close = round(max(low_bound, min(high_bound, mid)), decimals)

    for i in range(bars):
        t_sec = int((start_dt + timedelta(hours=i)).timestamp())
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
    pdh: float,
    pdl: float,
    eq_price: float,
    ob_price: float,
) -> None:
    candles_json = json.dumps(_build_smc_candles(pair, pdh, pdl, ob_price))
    html = (
        '<div style="position:relative; width:100%; height:270px; border-radius:10px; overflow:hidden; border:1px solid #2a2e39; background:#131722;">'
        f'<div style="position:absolute; top:8px; left:10px; z-index:10; background:rgba(19,23,34,0.9); border:1px solid #2a2e39; padding:3px 8px; border-radius:6px; font-size:11px; color:#d1d4dc; font-family:JetBrains Mono,monospace;">'
        f'<b>SMC জোন চার্ট · {pair}</b>'
        "</div>"
        '<div id="smc_chart_box" style="width:100%; height:100%;"></div>'
        "</div>"
        '<script src="https://unpkg.com/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"></script>'
        "<script>"
        "const container = document.getElementById('smc_chart_box');"
        "const chart = LightweightCharts.createChart(container, {"
        "width: container.clientWidth,"
        "height: 270,"
        "layout: { background: { type: 'solid', color: '#131722' }, textColor: '#b2b5be' },"
        "grid: { vertLines: { color: 'rgba(42, 46, 57, 0.55)' }, horzLines: { color: 'rgba(42, 46, 57, 0.55)' } },"
        "rightPriceScale: { borderColor: '#2a2e39' },"
        "timeScale: { borderColor: '#2a2e39', timeVisible: true, secondsVisible: false }"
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
        f"price: {eq_price}, color: '#9598a1', lineWidth: 1, lineStyle: LightweightCharts.Dotted,"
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
    components.html(html, height=278)


def render_smc_tool(data: dict) -> None:
    st.markdown(
        '<div style="font-size:18px; color:#ffffff; margin-bottom:10px;"><b>🧠 ADVANCE SMC TOOL • স্ট্রাকচার ও জোন বিশ্লেষণ</b></div>',
        unsafe_allow_html=True,
    )

    pairs = data.get("pairs", {})
    pair_keys = list(pairs.keys()) if pairs else ["XAU/USD"]

    with st.container(border=True):
        c1, c2 = st.columns([2, 1])
        selected_pair = c1.selectbox("**ট্রেডিং পেয়ার**", pair_keys, key="smc_pair")
        bias = c2.selectbox(
            "**স্ট্রাকচার বায়াস**",
            ["Bullish (BOS / CHoCH)", "Bearish (BOS / CHoCH)", "Range / Liquidity"],
            key="smc_bias",
        )

        default_cfg = pairs.get(selected_pair, {"pdh": 2700.0, "pdl": 2650.0, "current": 2675.0})
        s1, s2, s3 = st.columns(3)
        swing_high = s1.number_input(
            "**সুইং হাই / PDH**",
            value=float(default_cfg.get("pdh", 1.0)),
            format="%.5f",
            key="smc_sh",
        )
        swing_low = s2.number_input(
            "**সুইং লো / PDL**",
            value=float(default_cfg.get("pdl", 0.5)),
            format="%.5f",
            key="smc_sl",
        )
        curr_price = s3.number_input(
            "**বর্তমান প্রাইস**",
            value=float(default_cfg.get("current", 0.75)),
            format="%.5f",
            key="smc_curr",
        )

        st.markdown("**SMC কনফার্মেশন চেকলিস্ট**")
        chk1, chk2, chk3 = st.columns(3)
        sweep_done = chk1.checkbox("**লিকুইডিটি সুইপ / IDM**", value=True, key="smc_sweep")
        struct_shift = chk2.checkbox("**BOS / CHoCH শিফট**", value=True, key="smc_shift")
        fvg_ob_ready = chk3.checkbox("**OB / FVG জোন**", value=True, key="smc_poi")

    eq_50 = (swing_high + swing_low) / 2.0
    zone_label = "প্রিমিয়াম জোন (৫০% এর ওপরে · Sell/OB)" if curr_price >= eq_50 else "ডিসকাউন্ট জোন (৫০% এর নিচে · Buy/OB)"
    zone_color = "#ef5350" if curr_price >= eq_50 else "#26a69a"

    if "Bullish" in bias:
        poi_price = swing_low + (eq_50 - swing_low) * 0.35
        target_price = swing_high
        smc_note = "আপট্রেন্ড স্ট্রাকচারে ডিসকাউন্ট জোনের অর্ডার ব্লক / FVG থেকে বাই সেটআপ এবং সুইং হাই/PDH লিকুইডিটি টার্গেট বিবেচনা করা যায়।"
    elif "Bearish" in bias:
        poi_price = eq_50 + (swing_high - eq_50) * 0.65
        target_price = swing_low
        smc_note = "ডাউনট্রেন্ড স্ট্রাকচারে প্রিমিয়াম জোনের অর্ডার ব্লক / FVG থেকে সেল সেটআপ এবং সুইং লো/PDL লিকুইডিটি টার্গেট বিবেচনা করা যায়।"
    else:
        poi_price = eq_50
        target_price = swing_high if curr_price < eq_50 else swing_low
        smc_note = "রেঞ্জিং মার্কেটে উভয় পাশের হাই/লো লিকুইডিটি সুইপ হওয়ার পর ৫৫%–৫০% ইকুইলিব্রিয়াম ও রিভার্সাল কনফার্মেশনের অপেক্ষা করুন।"

    confirm_count = sum([sweep_done, struct_shift, fvg_ob_ready])
    readiness_text = (
        "**উচ্চ কনফার্মেশন (৩/৩ শর্ত পূরণ)**"
        if confirm_count == 3
        else f"**আংশিক কনফার্মেশন ({confirm_count}/৩ শর্ত পূরণ) — বাকি কনফার্মেশনের অপেক্ষা করুন**"
    )

    summary_html = (
        '<div class="tv-panel">'
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">'
        f'<span style="font-size:15px; color:#ffffff;"><b>{selected_pair} · {bias}</b></span>'
        f'<span style="font-size:12px; color:{zone_color};"><b>{zone_label}</b></span>'
        "</div>"
        '<div class="mono" style="display:flex; justify-content:space-between; font-size:12px; color:#d1d4dc; margin-bottom:8px;">'
        f'<span><b>50% EQ: {_fmt_price(selected_pair, eq_50)}</b></span>'
        f'<span style="color:#26a69a;"><b>POI / OB: {_fmt_price(selected_pair, poi_price)}</b></span>'
        f'<span style="color:#5b8cff;"><b>টার্গেট: {_fmt_price(selected_pair, target_price)}</b></span>'
        "</div>"
        f'<div style="font-size:12px; color:#d1d4dc; line-height:1.5; margin-bottom:6px;"><b>SMC গাইড:</b> {smc_note}</div>'
        f'<div style="font-size:12px; color:#f7a600;">{readiness_text}</div>'
        "</div>"
    )
    st.markdown(summary_html, unsafe_allow_html=True)

    _render_smc_chart(selected_pair, swing_high, swing_low, eq_50, poi_price)
