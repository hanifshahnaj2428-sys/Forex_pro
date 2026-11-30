from datetime import datetime, timedelta
import json
import math
import pytz
import streamlit as st
import streamlit.components.v1 as components

BD_TZ = pytz.timezone("Asia/Dhaka")

SESSIONS = [
    ("সিডনি", 3, 12),
    ("টোকিও", 6, 15),
    ("লন্ডন", 14, 23),
    ("নিউ ইয়র্ক", 19, 4),
]


def _is_in_range(hour: int, start: int, end: int) -> bool:
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def _price_badge(current: float, pdh: float, pdl: float) -> tuple[str, str]:
    if pdh <= pdl:
        return "মাঝামাঝি রেঞ্জ", "tv-pill-gray"
    if current > pdh:
        return "PDH ব্রেকআউট", "tv-pill-green"
    if current < pdl:
        return "PDL ব্রেকডাউন", "tv-pill-amber"
    pos = (current - pdl) / (pdh - pdl)
    if pos >= 0.8:
        return "PDH-এর কাছাকাছি", "tv-pill-amber"
    if pos <= 0.2:
        return "PDL-এর কাছাকাছি", "tv-pill-amber"
    return "মাঝামাঝি রেঞ্জ", "tv-pill-gray"


def _fmt_price(pair: str, val: float) -> str:
    if "XAU" in pair or "ETH" in pair:
        return f"{val:,.2f}"
    if "JPY" in pair:
        return f"{val:,.3f}"
    return f"{val:,.5f}"


def _build_candles(pair: str, pdh: float, pdl: float, current: float, bars: int = 36) -> list[dict]:
    low_bound = min(pdl, current)
    high_bound = max(pdh, current)
    span = max(high_bound - low_bound, abs(current) * 0.002, 1e-4)
    base_mid = (low_bound + high_bound) / 2.0
    amp = span * 0.36
    decimals = 2 if ("XAU" in pair or "ETH" in pair) else (3 if "JPY" in pair else 5)

    start_dt = datetime.now(BD_TZ) - timedelta(hours=bars)
    candles = []
    prev_close = round(max(low_bound, min(high_bound, base_mid)), decimals)

    for i in range(bars):
        t_sec = int((start_dt + timedelta(hours=i)).timestamp())
        wave = math.sin(i * 0.45) * amp + math.cos(i * 0.22) * (amp * 0.45)
        raw_close = base_mid + wave
        if i == bars - 1:
            raw_close = current
        close_p = round(max(low_bound * 0.999, min(high_bound * 1.001, raw_close)), decimals)
        open_p = prev_close
        wick_up = abs(close_p - open_p) * 0.55 + span * 0.06
        wick_dn = abs(close_p - open_p) * 0.55 + span * 0.06
        high_p = round(max(open_p, close_p) + wick_up, decimals)
        low_p = round(min(open_p, close_p) - wick_dn, decimals)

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


def _render_tv_chart(pair: str, pdh: float, pdl: float, current: float) -> None:
    candles_json = json.dumps(_build_candles(pair, pdh, pdl, current))
    html = (
        '<div id="tv_chart_box" style="width:100%; height:250px; border-radius:8px; overflow:hidden; border:1px solid #2a2e39; background:#131722;"></div>'
        '<script src="https://unpkg.com/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"></script>'
        "<script>"
        "const container = document.getElementById('tv_chart_box');"
        "const chart = LightweightCharts.createChart(container, {"
        "width: container.clientWidth,"
        "height: 250,"
        "layout: { background: { type: 'solid', color: '#131722' }, textColor: '#d1d4dc' },"
        "grid: { vertLines: { color: '#1e222d' }, horzLines: { color: '#1e222d' } },"
        "rightPriceScale: { borderColor: '#2a2e39' },"
        "timeScale: { borderColor: '#2a2e39', timeVisible: true, secondsVisible: false }"
        "});"
        "const series = chart.addCandlestickSeries({"
        "upColor: '#26a69a', downColor: '#ef5350', borderVisible: false,"
        "wickUpColor: '#26a69a', wickDownColor: '#ef5350'"
        "});"
        f"series.setData({candles_json});"
        f"series.createPriceLine({{ price: {pdh}, color: '#2962ff', lineWidth: 2, lineStyle: 2, axisLabelVisible: true, title: 'PDH' }});"
        f"series.createPriceLine({{ price: {pdl}, color: '#f7a600', lineWidth: 2, lineStyle: 2, axisLabelVisible: true, title: 'PDL' }});"
        "window.addEventListener('resize', () => { chart.applyOptions({ width: container.clientWidth }); });"
        "</script>"
    )
    components.html(html, height=258)


def render_home(data: dict) -> None:
    now_bd = datetime.now(BD_TZ)
    hour = now_bd.hour
    overlap_active = _is_in_range(hour, 19, 23)

    overlap_badge = (
        '<span class="tv-pill-green">● ওভারল্যাপ চালু (১৯:০০–২৩:০০)</span>'
        if overlap_active
        else '<span class="tv-pill-gray">ওভারল্যাপ ১৯:০০–২৩:০০ BD</span>'
    )

    clock_html = (
        '<div class="tv-panel">'
        '<div style="display:flex; justify-content:space-between; align-items:center;">'
        '<span style="font-size:13px; color:#9598a1; font-weight:700;">🕒 <b>বিডি টার্মিনাল • UTC+6</b></span>'
        f"{overlap_badge}"
        "</div>"
        f'<div class="mono" style="font-size:28px; color:#ffffff; margin-top:4px;"><b>{now_bd.strftime("%H:%M:%S")}</b></div>'
        f'<div style="font-size:12px; color:#9598a1;"><b>তারিখ: {now_bd.strftime("%a, %d %b %Y")}</b></div>'
        "</div>"
    )
    st.markdown(clock_html, unsafe_allow_html=True)

    session_cards = []
    for name, start, end in SESSIONS:
        is_open = _is_in_range(hour, start, end)
        pill = (
            '<span class="tv-pill-green">● খোলা</span>'
            if is_open
            else '<span class="tv-pill-gray">বন্ধ</span>'
        )
        card = (
            '<div class="tv-panel" style="padding:10px 12px; margin-bottom:0;">'
            '<div style="display:flex; justify-content:space-between; align-items:center;">'
            f'<span style="font-size:13px; color:#ffffff;"><b>{name}</b></span>'
            f"{pill}"
            "</div>"
            f'<div class="mono" style="font-size:11px; color:#9598a1; margin-top:5px;"><b>{start:02d}:০০ – {end:02d}:০০ BD</b></div>'
            "</div>"
        )
        session_cards.append(card)

    sessions_grid = (
        '<div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:12px;">'
        f"{''.join(session_cards)}"
        "</div>"
    )
    st.markdown(sessions_grid, unsafe_allow_html=True)

    active_pairs = [(k, v) for k, v in data["pairs"].items() if v.get("active", True)]
    if not active_pairs:
        st.info("**কোনো পেয়ার সক্রিয় নেই। সেটিংস থেকে পেয়ার চালু করুন।**")
        return

    pair_names = [k for k, _ in active_pairs]
    selected_pair = st.selectbox(
        "**ট্রেডিংভিউ চার্ট পেয়ার নির্বাচন করুন**",
        pair_names,
        key="tv_selected_pair",
    )
    sel_cfg = data["pairs"][selected_pair]
    sel_pdh = float(sel_cfg["pdh"])
    sel_pdl = float(sel_cfg["pdl"])
    sel_curr = float(sel_cfg["current"])
    sel_badge, sel_cls = _price_badge(sel_curr, sel_pdh, sel_pdl)

    chart_header_html = (
        '<div class="tv-panel">'
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">'
        "<div>"
        f'<span style="font-size:16px; color:#ffffff;"><b>{selected_pair}</b></span>'
        f'<span style="font-size:12px; color:#9598a1; margin-left:6px;"><b>{sel_cfg.get("name", "")}</b></span>'
        "</div>"
        f'<span class="{sel_cls}"><b>{sel_badge}</b></span>'
        "</div>"
        '<div class="mono" style="display:flex; justify-content:space-between; font-size:12px; color:#d1d4dc;">'
        f'<span><b>বর্তমান: {_fmt_price(selected_pair, sel_curr)}</b></span>'
        f'<span style="color:#5b8cff;"><b>PDH: {_fmt_price(selected_pair, sel_pdh)}</b></span>'
        f'<span style="color:#f7a600;"><b>PDL: {_fmt_price(selected_pair, sel_pdl)}</b></span>'
        "</div>"
        "</div>"
    )
    st.markdown(chart_header_html, unsafe_allow_html=True)
    _render_tv_chart(selected_pair, sel_pdh, sel_pdl, sel_curr)

    watchlist_title = (
        '<div style="display:flex; justify-content:space-between; align-items:center; margin:12px 0 8px 0;">'
        '<span style="font-size:15px; color:#ffffff;"><b>📋 ওয়াচলিস্ট (PDH / PDL)</b></span>'
        f'<span style="font-size:12px; color:#9598a1;"><b>মোট সক্রিয়: {len(active_pairs)}</b></span>'
        "</div>"
    )
    st.markdown(watchlist_title, unsafe_allow_html=True)

    for pair, cfg in active_pairs:
        pdh = float(cfg["pdh"])
        pdl = float(cfg["pdl"])
        curr = float(cfg["current"])
        badge_text, badge_cls = _price_badge(curr, pdh, pdl)
        pct = 50.0 if pdh == pdl else max(0.0, min(100.0, ((curr - pdl) / (pdh - pdl)) * 100.0))

        pair_card = (
            '<div class="tv-panel">'
            '<div style="display:flex; justify-content:space-between; align-items:flex-start;">'
            "<div>"
            f'<div style="font-size:15px; color:#ffffff;"><b>{pair}</b></div>'
            f'<div style="font-size:12px; color:#9598a1;"><b>{cfg.get("name", "")}</b></div>'
            "</div>"
            '<div style="text-align:right;">'
            f'<div class="mono" style="font-size:15px; color:#26a69a;"><b>{_fmt_price(pair, curr)}</b></div>'
            f'<div style="margin-top:2px;"><span class="{badge_cls}"><b>{badge_text}</b></span></div>'
            "</div>"
            "</div>"
            '<div style="background:#2a2e39; height:6px; border-radius:4px; margin:10px 0 6px 0; overflow:hidden;">'
            f'<div style="width:{pct:.1f}%; height:100%; background:#2962ff;"></div>'
            "</div>"
            '<div class="mono" style="display:flex; justify-content:space-between; font-size:11px; color:#9598a1;">'
            f'<span><b>PDL: {_fmt_price(pair, pdl)}</b></span>'
            f'<span><b>PDH: {_fmt_price(pair, pdh)}</b></span>'
            "</div>"
            "</div>"
        )
        st.markdown(pair_card, unsafe_allow_html=True)

    alerts = data.get("news_alerts", [])
    if alerts:
        st.markdown(
            '<div style="font-size:15px; color:#ffffff; margin:12px 0 8px 0;"><b>🔔 ইকোনমিক নিউজ অ্যালার্ট</b></div>',
            unsafe_allow_html=True,
        )
        for item in alerts:
            alert_card = (
                '<div class="tv-panel" style="border-left:3px solid #f7a600;">'
                '<div style="display:flex; justify-content:space-between; font-size:12px;">'
                f'<span><b>কারেন্সি: {item.get("currency", "")}</b> · <b>ইমপ্যাক্ট: {item.get("impact", "High")}</b></span>'
                f'<span class="mono" style="color:#f7a600;"><b>{item.get("time", "")} BD</b></span>'
                "</div>"
                f'<div style="font-size:14px; color:#ffffff; margin-top:5px;"><b>ইভেন্ট: {item.get("event", "")}</b></div>'
                "</div>"
            )
            st.markdown(alert_card, unsafe_allow_html=True)
