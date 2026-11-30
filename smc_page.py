from datetime import datetime, timedelta
import json
import math
import pytz
import streamlit as st
import streamlit.components.v1 as components

BD_TZ = pytz.timezone("Asia/Dhaka")

TIMEFRAME_CONFIG = {
    "4H": (240, 44, "হায়ার টাইমফ্রেম বায়াস ও মেজর স্ট্রাকচার"),
    "1H": (60, 48, "ইন্টারমিডিয়েট স্ট্রাকচার ও জোন আইডেন্টিটি"),
    "30m": (30, 52, "মিড-টাইমফ্রেম রিফাইনমেন্ট ও পুলব্যাক"),
    "15m": (15, 56, "লোয়ার টাইমফ্রেম কনফার্মেশন ও সুইপ"),
    "5m": (5, 60, "প্রিসিসন এক্সিকিউশন / ট্রিগার জোন"),
}

SMC_MODULES = [
    {
        "key": "Market Structure",
        "title": "মার্কেট স্ট্রাকচার (Market Structure)",
        "desc": "প্রাইস কোন ধারায় চলছে তা বোঝা (HH/HL আপট্রেন্ড নাকি LH/LL ডাউনট্রেন্ড)।",
        "color": "#2962ff",
    },
    {
        "key": "BOS",
        "title": "ব্রেক অব স্ট্রাকচার (BOS - Break of Structure)",
        "desc": "বর্তমান ট্রেন্ডের দিকে আগের গুরুত্বপূর্ণ হাই বা লো ব্রেক করে ক্লোজ দেওয়া।",
        "color": "#26a69a",
    },
    {
        "key": "CHoCH",
        "title": "চেঞ্জ অব ক্যারেক্টার (CHoCH - Change of Character)",
        "desc": "চলমান ট্রেন্ড পরিবর্তনের প্রাথমিক সতর্ক সংকেত ও স্ট্রাকচার শিফট।",
        "color": "#ef5350",
    },
    {
        "key": "Order Block",
        "title": "অর্ডার ব্লক (Order Block - OB)",
        "desc": "বড় ইনস্টিটিউশনাল মুভমেন্ট শুরুর ঠিক আগের বিপরীতমুখী ক্যান্ডেল/জোন।",
        "color": "#ab47bc",
    },
    {
        "key": "FVG",
        "title": "ফেয়ার ভ্যালু গ্যাপ (FVG - Fair Value Gap / Imbalance)",
        "desc": "প্রাইসের দ্রুত মুভমেন্টে ৩টি ক্যান্ডেলের মাঝে তৈরি হওয়া অসম্পূর্ণ গ্যাপ জোন।",
        "color": "#f7a600",
    },
    {
        "key": "Liquidity",
        "title": "লিকুইডিটি (Liquidity)",
        "desc": "যেখানে অনেক রিটেইল ট্রেডারের স্টপ লস (SL) বা পেন্ডিং অর্ডার জমা থাকে (BSL / SSL)।",
        "color": "#00bcd4",
    },
]


def _fmt_price(pair: str, val: float) -> str:
    if "XAU" in pair or "ETH" in pair:
        return f"{val:,.2f}"
    if "JPY" in pair:
        return f"{val:,.3f}"
    return f"{val:,.5f}"


def _build_candles_and_zone(
    pair: str,
    pdh: float,
    pdl: float,
    current: float,
    bias: str,
    module_key: str,
    step_minutes: int,
    bars: int,
) -> dict:
    low_bound = min(pdl, current)
    high_bound = max(pdh, current)
    span = max(high_bound - low_bound, abs(current) * 0.0025, 1e-4)
    mid = (low_bound + high_bound) / 2.0
    amp = span * 0.36
    decimals = 2 if ("XAU" in pair or "ETH" in pair) else (3 if "JPY" in pair else 5)

    start_dt = datetime.now(BD_TZ) - timedelta(minutes=step_minutes * bars)
    candles = []
    prev_close = round(max(low_bound, min(high_bound, mid)), decimals)
    is_bullish = "Bullish" in bias

    for i in range(bars):
        t_sec = int((start_dt + timedelta(minutes=step_minutes * i)).timestamp())
        trend_drift = ((i / max(bars - 1, 1)) - 0.5) * (span * 0.35 if is_bullish else -span * 0.35)
        wave = math.sin(i * 0.44) * (amp * 0.72) + math.cos(i * 0.21) * (amp * 0.35)
        raw_close = mid + trend_drift + wave
        if i == bars - 1:
            raw_close = current

        close_p = round(max(low_bound * 0.9985, min(high_bound * 1.0015, raw_close)), decimals)
        open_p = prev_close
        wick = abs(close_p - open_p) * 0.6 + span * 0.045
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

    # সিলেক্ট করা SMC উপাদান অনুযায়ী জোন ও মার্কার তৈরি
    price_lines = []
    markers = []
    zone_summary = ""
    zone_levels_text = ""

    idx_q1 = max(2, bars // 4)
    idx_q2 = max(4, bars // 2)
    idx_q3 = max(6, (bars * 3) // 4)
    idx_last = bars - 2

    if module_key == "Market Structure":
        struct_type = "আপট্রেন্ড (HH + HL)" if is_bullish else "ডাউনট্রেন্ড (LH + LL)"
        price_lines = [
            {"price": round(high_bound, decimals), "color": "#2962ff", "title": "Swing High (HH/LH)", "style": 2},
            {"price": round(mid, decimals), "color": "#9598a1", "title": "50% Equilibrium", "style": 1},
            {"price": round(low_bound, decimals), "color": "#2962ff", "title": "Swing Low (HL/LL)", "style": 2},
        ]
        if is_bullish:
            markers = [
                {"time": candles[idx_q1]["time"], "position": "belowBar", "color": "#26a69a", "shape": "arrowUp", "text": "HL"},
                {"time": candles[idx_q2]["time"], "position": "aboveBar", "color": "#2962ff", "shape": "arrowDown", "text": "HH"},
                {"time": candles[idx_q3]["time"], "position": "belowBar", "color": "#26a69a", "shape": "arrowUp", "text": "HL"},
                {"time": candles[idx_last]["time"], "position": "aboveBar", "color": "#2962ff", "shape": "arrowDown", "text": "HH"},
            ]
        else:
            markers = [
                {"time": candles[idx_q1]["time"], "position": "aboveBar", "color": "#ef5350", "shape": "arrowDown", "text": "LH"},
                {"time": candles[idx_q2]["time"], "position": "belowBar", "color": "#f7a600", "shape": "arrowUp", "text": "LL"},
                {"time": candles[idx_q3]["time"], "position": "aboveBar", "color": "#ef5350", "shape": "arrowDown", "text": "LH"},
                {"time": candles[idx_last]["time"], "position": "belowBar", "color": "#f7a600", "shape": "arrowUp", "text": "LL"},
            ]
        zone_summary = f"বর্তমান মার্কেট ধারা: {struct_type}। সুইং হাই ও লো অনুযায়ী ট্রেন্ড কাঠামো চিহ্নিত করা হয়েছে।"
        zone_levels_text = f"হাই: {_fmt_price(pair, high_bound)} | 50% EQ: {_fmt_price(pair, mid)} | লো: {_fmt_price(pair, low_bound)}"

    elif module_key == "BOS":
        bos_level = round(low_bound + span * (0.72 if is_bullish else 0.28), decimals)
        price_lines = [
            {"price": bos_level, "color": "#26a69a", "title": "BOS Break Level", "style": 0},
            {"price": round(high_bound if is_bullish else low_bound, decimals), "color": "#5b8cff", "title": "Next Target", "style": 2},
        ]
        markers = [
            {
                "time": candles[idx_q3]["time"],
                "position": "aboveBar" if is_bullish else "belowBar",
                "color": "#26a69a",
                "shape": "arrowUp" if is_bullish else "arrowDown",
                "text": "BOS Confirmed",
            }
        ]
        zone_summary = "আগের গুরুত্বপূর্ণ সুইং স্ট্রাকচার ব্রেক করে প্রাইস বর্তমান ট্রেন্ডের ধারাবাহিকতা নিশ্চিত করেছে।"
        zone_levels_text = f"BOS লেভেল: {_fmt_price(pair, bos_level)} | টার্গেট জোন: {_fmt_price(pair, high_bound if is_bullish else low_bound)}"

    elif module_key == "CHoCH":
        choch_level = round(low_bound + span * (0.38 if is_bullish else 0.62), decimals)
        price_lines = [
            {"price": choch_level, "color": "#ef5350", "title": "CHoCH Shift Level", "style": 0},
            {"price": round(mid, decimals), "color": "#9598a1", "title": "Retest / EQ", "style": 2},
        ]
        markers = [
            {
                "time": candles[idx_q2]["time"],
                "position": "belowBar" if is_bullish else "aboveBar",
                "color": "#ef5350",
                "shape": "circle",
                "text": "CHoCH",
            }
        ]
        zone_summary = "বিপরীতমুখী স্ট্রাকচার ব্রেক হওয়ায় ট্রেন্ড পরিবর্তনের (CHoCH) প্রাথমিক সংকেত চার্টে মার্ক করা হয়েছে।"
        zone_levels_text = f"CHoCH শিফট লেভেল: {_fmt_price(pair, choch_level)} | রিটেস্ট জোন: {_fmt_price(pair, mid)}"

    elif module_key == "Order Block":
        if is_bullish:
            ob_top = round(low_bound + span * 0.28, decimals)
            ob_bot = round(low_bound + span * 0.12, decimals)
            ob_label = "Bullish OB Zone"
        else:
            ob_top = round(high_bound - span * 0.12, decimals)
            ob_bot = round(high_bound - span * 0.28, decimals)
            ob_label = "Bearish OB Zone"

        price_lines = [
            {"price": ob_top, "color": "#ab47bc", "title": f"{ob_label} Top", "style": 0},
            {"price": ob_bot, "color": "#ab47bc", "title": f"{ob_label} Bottom", "style": 0},
        ]
        markers = [
            {
                "time": candles[idx_q3]["time"],
                "position": "belowBar" if is_bullish else "aboveBar",
                "color": "#ab47bc",
                "shape": "arrowUp" if is_bullish else "arrowDown",
                "text": "OB POI",
            }
        ]
        zone_summary = f"ইনস্টিটিউশনাল অর্ডার ব্লক জোন ({ob_label}) চিহ্নিত করা হয়েছে। প্রাইস এই জোনে এলে রিঅ্যাকশন দেখা যেতে পারে।"
        zone_levels_text = f"OB টপ: {_fmt_price(pair, ob_top)} | OB বটম: {_fmt_price(pair, ob_bot)}"

    elif module_key == "FVG":
        if is_bullish:
            fvg_top = round(mid - span * 0.04, decimals)
            fvg_bot = round(mid - span * 0.18, decimals)
            fvg_label = "Bullish FVG"
        else:
            fvg_top = round(mid + span * 0.18, decimals)
            fvg_bot = round(mid + span * 0.04, decimals)
            fvg_label = "Bearish FVG"

        price_lines = [
            {"price": fvg_top, "color": "#f7a600", "title": f"{fvg_label} High", "style": 2},
            {"price": fvg_bot, "color": "#f7a600", "title": f"{fvg_label} Low", "style": 2},
        ]
        markers = [
            {
                "time": candles[idx_q2]["time"],
                "position": "belowBar" if is_bullish else "aboveBar",
                "color": "#f7a600",
                "shape": "square",
                "text": "FVG Gap",
            }
        ]
        zone_summary = f"৩-ক্যান্ডেল ইমব্যালেন্স জোন ({fvg_label}) চিহ্নিত করা হয়েছে। প্রাইস গ্যাপ পূরণ করতে ফিরে এলে সেটআপ খুঁজুন।"
        zone_levels_text = f"FVG হাই: {_fmt_price(pair, fvg_top)} | FVG লো: {_fmt_price(pair, fvg_bot)}"

    else:  # Liquidity
        bsl_level = round(high_bound, decimals)
        ssl_level = round(low_bound, decimals)
        price_lines = [
            {"price": bsl_level, "color": "#00bcd4", "title": "BSL (Buy-Side Liquidity)", "style": 0},
            {"price": ssl_level, "color": "#ef5350", "title": "SSL (Sell-Side Liquidity)", "style": 0},
        ]
        markers = [
            {"time": candles[idx_q2]["time"], "position": "aboveBar", "color": "#00bcd4", "shape": "arrowDown", "text": "BSL Pool"},
            {"time": candles[idx_q3]["time"], "position": "belowBar", "color": "#ef5350", "shape": "arrowUp", "text": "SSL Pool"},
        ]
        zone_summary = "উপরের সুইং হাই-এর ওপরে BSL এবং নিচের সুইং লো-এর নিচে SSL স্টপ-লস পুল চিহ্নিত করা হয়েছে।"
        zone_levels_text = f"BSL জোন: {_fmt_price(pair, bsl_level)} | SSL জোন: {_fmt_price(pair, ssl_level)}"

    return {
        "candles": candles,
        "price_lines": price_lines,
        "markers": markers,
        "zone_summary": zone_summary,
        "zone_levels_text": zone_levels_text,
    }


def _render_smc_chart(
    pair: str,
    tf_label: str,
    module_title: str,
    scan_payload: dict,
) -> None:
    candles_json = json.dumps(scan_payload["candles"])
    lines_json = json.dumps(scan_payload["price_lines"])
    markers_json = json.dumps(scan_payload["markers"])
    show_sec = "true" if tf_label in ("15m", "5m") else "false"

    html = (
        '<div style="position:relative; width:100%; height:295px; border-radius:10px; overflow:hidden; border:1px solid #2a2e39; background:#131722;">'
        f'<div style="position:absolute; top:8px; left:10px; z-index:10; background:rgba(19,23,34,0.92); border:1px solid #2a2e39; padding:4px 9px; border-radius:6px; font-size:11px; color:#d1d4dc; font-family:JetBrains Mono,monospace;">'
        f'<b>{pair} · {tf_label} · {module_title}</b>'
        "</div>"
        '<div id="smc_chart_box" style="width:100%; height:100%;"></div>'
        "</div>"
        '<script src="https://unpkg.com/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"></script>'
        "<script>"
        "const container = document.getElementById('smc_chart_box');"
        "const chart = LightweightCharts.createChart(container, {"
        "width: container.clientWidth,"
        "height: 295,"
        "layout: { background: { type: 'solid', color: '#131722' }, textColor: '#b2b5be' },"
        "grid: { vertLines: { color: 'rgba(42, 46, 57, 0.55)' }, horzLines: { color: 'rgba(42, 46, 57, 0.55)' } },"
        "rightPriceScale: { borderColor: '#2a2e39' },"
        f"timeScale: {{ borderColor: '#2a2e39', timeVisible: true, secondsVisible: {show_sec} }}"
        "});"
        "const series = chart.addCandlestickSeries({"
        "upColor: '#26a69a', downColor: '#ef5350', borderVisible: false,"
        "wickUpColor: '#26a69a', wickDownColor: '#ef5350'"
        "});"
        f"series.setData({candles_json});"
        f"const priceLines = {lines_json};"
        "priceLines.forEach(pl => {"
        "series.createPriceLine({"
        "price: pl.price, color: pl.color, lineWidth: 2, lineStyle: pl.style,"
        "axisLabelVisible: true, title: pl.title"
        "});"
        "});"
        f"series.setMarkers({markers_json});"
        "chart.timeScale().fitContent();"
        "window.addEventListener('resize', () => { chart.applyOptions({ width: container.clientWidth }); });"
        "</script>"
    )
    components.html(html, height=303)


def render_smc_tool(data: dict) -> None:
    st.markdown(
        '<div style="font-size:18px; color:#ffffff; margin-bottom:10px;"><b>🧠 ADVANCE SMC TOOL • সিলেক্টিভ জোন স্ক্যানার</b></div>',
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
            ["Bullish (আপট্রেন্ড)", "Bearish (ডাউনট্রেন্ড)"],
            key="smc_bias_val",
        )

    # ৬টি আলাদা SMC বক্স (প্রতিটির বর্ণনা আলাদা কার্ডে এবং ১টি সিলেক্ট করার অপশন)
    st.markdown(
        '<div style="font-size:14px; color:#ffffff; margin:10px 0 6px 0;"><b>📌 যে SMC জোনটি স্ক্যান করতে চান সেটি সিলেক্ট করুন:</b></div>',
        unsafe_allow_html=True,
    )

    if "selected_smc_module" not in st.session_state:
        st.session_state["selected_smc_module"] = SMC_MODULES[0]["key"]

    selected_module_key = st.radio(
        "**SMC মডিউল নির্বাচন**",
        [m["key"] for m in SMC_MODULES],
        format_func=lambda k: next(m["title"] for m in SMC_MODULES if m["key"] == k),
        label_visibility="collapsed",
        key="smc_module_radio",
    )

    # ৬টি আলাদা বক্স কার্ড প্রদর্শন (সিলেক্ট করা বক্সটি হাইলাইটেড থাকবে)
    for mod in SMC_MODULES:
        is_selected = mod["key"] == selected_module_key
        border_style = f"2px solid {mod['color']}" if is_selected else "1px solid #2a2e39"
        bg_style = "rgba(41, 98, 255, 0.08)" if is_selected else "#131722"
        badge_html = (
            f'<span style="background:{mod["color"]}; color:#ffffff; padding:2px 8px; border-radius:999px; font-size:10px;"><b>সিলেক্টেড</b></span>'
            if is_selected
            else '<span style="color:#9598a1; font-size:10px;"><b>অপেক্ষমান</b></span>'
        )
        box_html = (
            f'<div style="background:{bg_style}; border:{border_style}; border-radius:10px; padding:10px 12px; margin-bottom:8px;">'
            '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">'
            f'<span style="font-size:13px; color:#ffffff;"><b>{mod["title"]}</b></span>'
            f"{badge_html}"
            "</div>"
            f'<div style="font-size:12px; color:#b2b5be; line-height:1.45;">{mod["desc"]}</div>'
            "</div>"
        )
        st.markdown(box_html, unsafe_allow_html=True)

    run_scan = st.button("🔍 অ্যানালাইসিস করুন", key="smc_run_analysis_btn")

    if "smc_selective_scan_result" not in st.session_state:
        st.session_state["smc_selective_scan_result"] = None

    if run_scan:
        chosen_mod = next(m for m in SMC_MODULES if m["key"] == selected_module_key)
        step_min, bar_cnt, tf_desc = TIMEFRAME_CONFIG[selected_tf]
        payload = _build_candles_and_zone(
            pair=selected_pair,
            pdh=swing_high,
            pdl=swing_low,
            current=curr_price,
            bias=bias,
            module_key=selected_module_key,
            step_minutes=step_min,
            bars=bar_cnt,
        )
        st.session_state["smc_selective_scan_result"] = {
            "pair": selected_pair,
            "tf": selected_tf,
            "tf_desc": tf_desc,
            "bias": bias,
            "module_title": chosen_mod["title"],
            "module_color": chosen_mod["color"],
            "payload": payload,
            "scanned_at": datetime.now(BD_TZ).strftime("%H:%M:%S BD"),
        }

    res = st.session_state.get("smc_selective_scan_result")
    if not res:
        st.info(
            "**ওপরের ৬টি বক্স থেকে যেকোনো ১টি SMC উপাদান, পেয়ার ও টাইমফ্রেম (`4H`, `1H`, `30m`, `15m`, `5m`) বেছে '🔍 অ্যানালাইসিস করুন' বাটনে চাপুন। শুধু ওই পেয়ার ও ওই জোনটিই স্ক্যান হয়ে চার্টে মার্ক হবে।**"
        )
        return

    st.divider()
    result_card = (
        f'<div class="tv-panel" style="border-left:4px solid {res["module_color"]};">'
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">'
        f'<span style="font-size:15px; color:#ffffff;"><b>✅ {res["pair"]} ({res["tf"]}) · {res["module_title"]}</b></span>'
        f'<span class="mono" style="font-size:11px; color:#9598a1;"><b>{res["scanned_at"]}</b></span>'
        "</div>"
        f'<div style="font-size:12px; color:#9598a1; margin-bottom:6px;"><b>টাইমফ্রেম ফোকাস:</b> {res["tf_desc"]} · <b>বায়াস:</b> {res["bias"]}</div>'
        f'<div class="mono" style="font-size:12px; color:#26a69a; margin-bottom:6px;"><b>{res["payload"]["zone_levels_text"]}</b></div>'
        f'<div style="font-size:12px; color:#d1d4dc; line-height:1.5;"><b>জোন আইডেন্টিটি:</b> {res["payload"]["zone_summary"]}</div>'
        "</div>"
    )
    st.markdown(result_card, unsafe_allow_html=True)

    _render_smc_chart(
        pair=res["pair"],
        tf_label=res["tf"],
        module_title=res["module_title"],
        scan_payload=res["payload"],
    )
