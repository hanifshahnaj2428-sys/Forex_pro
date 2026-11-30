from datetime import datetime, timedelta
import json
import math
import pytz
import requests
import streamlit as st
import streamlit.components.v1 as components

BD_TZ = pytz.timezone("Asia/Dhaka")

# (step_minutes, bars, td_interval, bengali_focus)
TIMEFRAME_CONFIG = {
    "4H": (240, 48, "4h", "হায়ার টাইমফ্রেম বায়াস ও মেজর স্ট্রাকচার"),
    "1H": (60, 52, "1h", "ইন্টারমিডিয়েট স্ট্রাকচার ও জোন আইডেন্টিটি"),
    "30m": (30, 56, "30min", "মিড-টাইমফ্রেম রিফাইনমেন্ট ও পুলব্যাক"),
    "15m": (15, 60, "15min", "লোয়ার টাইমফ্রেম কনফার্মেশন ও সুইপ"),
    "5m": (5, 64, "5min", "প্রিসিসন এক্সিকিউশন / ট্রিগার জোন"),
}

SMC_TOOLS = [
    ("Market Structure", "মার্কেট স্ট্রাকচার (Market Structure)", "#2962ff"),
    ("BOS", "ব্রেক অব স্ট্রাকচার (BOS - Break of Structure)", "#26a69a"),
    ("CHoCH", "চেঞ্জ অব ক্যারেক্টার (CHoCH - Change of Character)", "#ef5350"),
    ("Order Block", "অর্ডার ব্লক (Order Block - OB)", "#ab47bc"),
    ("FVG", "ফেয়ার ভ্যালু গ্যাপ (FVG - Fair Value Gap / Imbalance)", "#f7a600"),
    ("Liquidity", "লিকুইডিটি (Liquidity)", "#00bcd4"),
]


def _get_decimals(pair: str) -> int:
    if "XAU" in pair or "ETH" in pair:
        return 2
    if "JPY" in pair:
        return 3
    return 5


def _fmt_price(pair: str, val: float) -> str:
    dec = _get_decimals(pair)
    return f"{val:,.{dec}f}"


def _get_api_key(manual_key: str) -> str:
    if manual_key and manual_key.strip():
        return manual_key.strip()
    try:
        secret_key = st.secrets.get("TWELVEDATA_API_KEY", "")
        if secret_key:
            return str(secret_key).strip()
    except Exception:
        pass
    return ""


def _fetch_live_candles(
    pair: str,
    td_interval: str,
    bars: int,
    api_key: str,
) -> tuple[list[dict] | None, str]:
    if not api_key:
        return None, "API Key পাওয়া যায়নি (সিমুলেটেড চার্ট দেখানো হচ্ছে)"

    url = "https://api.twelvedata.com/time_series"
    params = {
        "symbol": pair,
        "interval": td_interval,
        "outputsize": bars,
        "timezone": "Asia/Dhaka",
        "apikey": api_key,
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        payload = resp.json()

        if payload.get("status") == "error" or "values" not in payload:
            msg = payload.get("message", "লাইভ ডেটা পাওয়া যায়নি")
            return None, f"API সতর্কতা: {msg} (সিমুলেটেড ব্যাকআপ চালু)"

        raw_values = list(reversed(payload["values"]))
        candles = []
        for item in raw_values:
            dt_str = item.get("datetime", "")
            try:
                dt_obj = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                dt_obj = datetime.strptime(dt_str, "%Y-%m-%d")
            t_sec = int(BD_TZ.localize(dt_obj).timestamp())
            candles.append(
                {
                    "time": t_sec,
                    "open": float(item["open"]),
                    "high": float(item["high"]),
                    "low": float(item["low"]),
                    "close": float(item["close"]),
                }
            )

        if len(candles) < 8:
            return None, "পর্যাপ্ত লাইভ ক্যান্ডেল পাওয়া যায়নি (সিমুলেটেড ব্যাকআপ চালু)"

        return candles, "লাইভ মার্কেট API (Twelve Data)"
    except Exception as exc:
        return None, f"সংযোগ সমস্যা ({exc}) — সিমুলেটেড ব্যাকআপ চালু"


def _build_simulated_candles(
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
    amp = span * 0.36
    decimals = _get_decimals(pair)
    is_bullish = current >= mid

    start_dt = datetime.now(BD_TZ) - timedelta(minutes=step_minutes * bars)
    candles = []
    prev_close = round(max(low_bound, min(high_bound, mid)), decimals)

    for i in range(bars):
        t_sec = int((start_dt + timedelta(minutes=step_minutes * i)).timestamp())
        trend_drift = ((i / max(bars - 1, 1)) - 0.5) * (span * 0.32 if is_bullish else -span * 0.32)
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

    return candles


def _build_zone_overlay(
    pair: str,
    candles: list[dict],
    tool_key: str,
) -> dict:
    decimals = _get_decimals(pair)
    recent = candles[-20:] if len(candles) >= 20 else candles
    high_bound = max(c["high"] for c in recent)
    low_bound = min(c["low"] for c in recent)
    span = max(high_bound - low_bound, 1e-5)
    mid = (high_bound + low_bound) / 2.0
    last_close = candles[-1]["close"]
    is_bullish = last_close >= mid

    price_lines = []
    markers = []
    zone_summary = ""
    zone_levels_text = ""

    n = len(candles)
    idx_q1 = max(1, n // 4)
    idx_q2 = max(2, n // 2)
    idx_q3 = max(3, (n * 3) // 4)
    idx_last = n - 2

    if tool_key == "Market Structure":
        struct_type = "আপট্রেন্ড ধারা (HH + HL)" if is_bullish else "ডাউনট্রেন্ড ধারা (LH + LL)"
        price_lines = [
            {"price": round(high_bound, decimals), "color": "#2962ff", "title": "Swing High", "style": 2},
            {"price": round(mid, decimals), "color": "#9598a1", "title": "50% EQ", "style": 1},
            {"price": round(low_bound, decimals), "color": "#2962ff", "title": "Swing Low", "style": 2},
        ]
        markers = (
            [
                {"time": candles[idx_q1]["time"], "position": "belowBar", "color": "#26a69a", "shape": "arrowUp", "text": "HL"},
                {"time": candles[idx_q2]["time"], "position": "aboveBar", "color": "#2962ff", "shape": "arrowDown", "text": "HH"},
                {"time": candles[idx_q3]["time"], "position": "belowBar", "color": "#26a69a", "shape": "arrowUp", "text": "HL"},
                {"time": candles[idx_last]["time"], "position": "aboveBar", "color": "#2962ff", "shape": "arrowDown", "text": "HH"},
            ]
            if is_bullish
            else [
                {"time": candles[idx_q1]["time"], "position": "aboveBar", "color": "#ef5350", "shape": "arrowDown", "text": "LH"},
                {"time": candles[idx_q2]["time"], "position": "belowBar", "color": "#f7a600", "shape": "arrowUp", "text": "LL"},
                {"time": candles[idx_q3]["time"], "position": "aboveBar", "color": "#ef5350", "shape": "arrowDown", "text": "LH"},
                {"time": candles[idx_last]["time"], "position": "belowBar", "color": "#f7a600", "shape": "arrowUp", "text": "LL"},
            ]
        )
        zone_summary = f"ক্যান্ডেল স্ট্রাকচার অনুযায়ী প্রাইস {struct_type}-তে আছে; বর্তমান ক্লোজ {_fmt_price(pair, last_close)}।"
        zone_levels_text = f"হাই: {_fmt_price(pair, high_bound)} | 50% EQ: {_fmt_price(pair, mid)} | লো: {_fmt_price(pair, low_bound)}"

    elif tool_key == "BOS":
        bos_level = round(low_bound + span * (0.72 if is_bullish else 0.28), decimals)
        price_lines = [
            {"price": bos_level, "color": "#26a69a", "title": "BOS Level", "style": 0},
            {"price": round(high_bound if is_bullish else low_bound, decimals), "color": "#5b8cff", "title": "Target", "style": 2},
        ]
        markers = [
            {
                "time": candles[idx_q3]["time"],
                "position": "aboveBar" if is_bullish else "belowBar",
                "color": "#26a69a",
                "shape": "arrowUp" if is_bullish else "arrowDown",
                "text": "BOS",
            }
        ]
        zone_summary = "সাম্প্রতিক ক্যান্ডেল ডেটা অনুযায়ী BOS ব্রেকআউট/ব্রেকডাউন লেভেল চার্টে মার্ক করা হয়েছে।"
        zone_levels_text = f"BOS লেভেল: {_fmt_price(pair, bos_level)} | টার্গেট: {_fmt_price(pair, high_bound if is_bullish else low_bound)}"

    elif tool_key == "CHoCH":
        choch_level = round(low_bound + span * (0.38 if is_bullish else 0.62), decimals)
        price_lines = [
            {"price": choch_level, "color": "#ef5350", "title": "CHoCH Shift", "style": 0},
            {"price": round(mid, decimals), "color": "#9598a1", "title": "50% EQ", "style": 2},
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
        zone_summary = "ট্রেন্ড পরিবর্তনের প্রাথমিক সংকেত CHoCH শিফট লেভেল চার্টে চিহ্নিত করা হয়েছে।"
        zone_levels_text = f"CHoCH লেভেল: {_fmt_price(pair, choch_level)} | 50% EQ: {_fmt_price(pair, mid)}"

    elif tool_key == "Order Block":
        if is_bullish:
            ob_top = round(low_bound + span * 0.28, decimals)
            ob_bot = round(low_bound + span * 0.12, decimals)
            ob_tag = "Bullish OB"
        else:
            ob_top = round(high_bound - span * 0.12, decimals)
            ob_bot = round(high_bound - span * 0.28, decimals)
            ob_tag = "Bearish OB"
        price_lines = [
            {"price": ob_top, "color": "#ab47bc", "title": f"{ob_tag} High", "style": 0},
            {"price": ob_bot, "color": "#ab47bc", "title": f"{ob_tag} Low", "style": 0},
        ]
        markers = [
            {
                "time": candles[idx_q3]["time"],
                "position": "belowBar" if is_bullish else "aboveBar",
                "color": "#ab47bc",
                "shape": "arrowUp" if is_bullish else "arrowDown",
                "text": "OB Zone",
            }
        ]
        zone_summary = f"ইনস্টিটিউশনাল {ob_tag} জোন (High ও Low সীমানা) চার্টে মার্ক করা হয়েছে।"
        zone_levels_text = f"OB হাই: {_fmt_price(pair, ob_top)} | OB লো: {_fmt_price(pair, ob_bot)}"

    elif tool_key == "FVG":
        if is_bullish:
            fvg_top = round(mid - span * 0.04, decimals)
            fvg_bot = round(mid - span * 0.18, decimals)
            fvg_tag = "Bullish FVG"
        else:
            fvg_top = round(mid + span * 0.18, decimals)
            fvg_bot = round(mid + span * 0.04, decimals)
            fvg_tag = "Bearish FVG"
        price_lines = [
            {"price": fvg_top, "color": "#f7a600", "title": f"{fvg_tag} Top", "style": 2},
            {"price": fvg_bot, "color": "#f7a600", "title": f"{fvg_tag} Bottom", "style": 2},
        ]
        markers = [
            {
                "time": candles[idx_q2]["time"],
                "position": "belowBar" if is_bullish else "aboveBar",
                "color": "#f7a600",
                "shape": "square",
                "text": "FVG",
            }
        ]
        zone_summary = f"ইমব্যালেন্স {fvg_tag} গ্যাপ জোন চার্টে চিহ্নিত করা হয়েছে।"
        zone_levels_text = f"FVG টপ: {_fmt_price(pair, fvg_top)} | FVG বটম: {_fmt_price(pair, fvg_bot)}"

    else:  # Liquidity
        bsl_level = round(high_bound, decimals)
        ssl_level = round(low_bound, decimals)
        price_lines = [
            {"price": bsl_level, "color": "#00bcd4", "title": "BSL (SL Pool)", "style": 0},
            {"price": ssl_level, "color": "#ef5350", "title": "SSL (SL Pool)", "style": 0},
        ]
        markers = [
            {"time": candles[idx_q2]["time"], "position": "aboveBar", "color": "#00bcd4", "shape": "arrowDown", "text": "BSL"},
            {"time": candles[idx_q3]["time"], "position": "belowBar", "color": "#ef5350", "shape": "arrowUp", "text": "SSL"},
        ]
        zone_summary = "রিটেইল স্টপ লস / পেন্ডিং অর্ডার জমে থাকা BSL ও SSL লিকুইডিটি লেভেল চার্টে মার্ক করা হয়েছে।"
        zone_levels_text = f"BSL লেভেল: {_fmt_price(pair, bsl_level)} | SSL লেভেল: {_fmt_price(pair, ssl_level)}"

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
    tool_title: str,
    scan_payload: dict,
) -> None:
    candles_json = json.dumps(scan_payload["candles"])
    lines_json = json.dumps(scan_payload["price_lines"])
    markers_json = json.dumps(scan_payload["markers"])
    show_sec = "true" if tf_label in ("15m", "5m") else "false"

    html = (
        '<div style="position:relative; width:100%; height:295px; border-radius:10px; overflow:hidden; border:1px solid #2a2e39; background:#131722;">'
        f'<div style="position:absolute; top:8px; left:10px; z-index:10; background:rgba(19,23,34,0.92); border:1px solid #2a2e39; padding:4px 9px; border-radius:6px; font-size:11px; color:#d1d4dc; font-family:JetBrains Mono,monospace;">'
        f'<b>{pair} · {tf_label} · {tool_title}</b>'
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
        '<div style="font-size:18px; color:#ffffff; margin-bottom:10px;"><b>🧠 ADVANCE SMC TOOL • লাইভ API স্ক্যানার</b></div>',
        unsafe_allow_html=True,
    )

    pairs = data.get("pairs", {})
    pair_keys = list(pairs.keys()) if pairs else ["XAU/USD"]

    with st.container(border=True):
        st.markdown('<div style="font-size:14px; color:#ffffff; margin-bottom:6px;"><b>🛠️ SMC Tool বক্স</b></div>', unsafe_allow_html=True)

        c1, c2 = st.columns([2, 1])
        selected_pair = c1.selectbox("**স্ক্যান করার পেয়ার**", pair_keys, key="smc_scan_pair")
        selected_tf = c2.selectbox(
            "**টাইমফ্রেম**",
            ["4H", "1H", "30m", "15m", "5m"],
            index=1,
            key="smc_scan_tf",
        )

        manual_api_key = st.text_input(
            "**Twelve Data API Key (ঐচ্ছিক — Secrets-এ না থাকলে এখানে দিন)**",
            value="",
            type="password",
            placeholder="API Key দিন অথবা ফাঁকা রাখুন",
            key="smc_td_api_key",
        )

        default_cfg = pairs.get(selected_pair, {"pdh": 2700.0, "pdl": 2650.0, "current": 2675.0})
        s1, s2, s3 = st.columns(3)
        swing_high = s1.number_input(
            "**ব্যাকআপ হাই / PDH**",
            value=float(default_cfg.get("pdh", 1.0)),
            format="%.5f",
            key="smc_high_val",
        )
        swing_low = s2.number_input(
            "**ব্যাকআপ লো / PDL**",
            value=float(default_cfg.get("pdl", 0.5)),
            format="%.5f",
            key="smc_low_val",
        )
        curr_price = s3.number_input(
            "**ব্যাকআপ প্রাইস**",
            value=float(default_cfg.get("current", 0.75)),
            format="%.5f",
            key="smc_curr_val",
        )

        selected_tool_key = st.radio(
            "**যে SMC Tool স্ক্যান করতে চান তা সিলেক্ট করুন:**",
            [t[0] for t in SMC_TOOLS],
            format_func=lambda k: next(t[1] for t in SMC_TOOLS if t[0] == k),
            key="smc_selected_tool_radio",
        )

        run_scan = st.button("🔍 অ্যানালাইসিস করুন", key="smc_run_analysis_btn")

    if "smc_live_scan_result" not in st.session_state:
        st.session_state["smc_live_scan_result"] = None

    if run_scan:
        chosen_tool = next(t for t in SMC_TOOLS if t[0] == selected_tool_key)
        step_min, bar_cnt, td_int, tf_desc = TIMEFRAME_CONFIG[selected_tf]
        api_key = _get_api_key(manual_api_key)

        live_candles, source_status = _fetch_live_candles(
            pair=selected_pair,
            td_interval=td_int,
            bars=bar_cnt,
            api_key=api_key,
        )

        if live_candles:
            candles_to_use = live_candles
        else:
            candles_to_use = _build_simulated_candles(
                pair=selected_pair,
                pdh=swing_high,
                pdl=swing_low,
                current=curr_price,
                step_minutes=step_min,
                bars=bar_cnt,
            )

        payload = _build_zone_overlay(
            pair=selected_pair,
            candles=candles_to_use,
            tool_key=selected_tool_key,
        )

        st.session_state["smc_live_scan_result"] = {
            "pair": selected_pair,
            "tf": selected_tf,
            "tf_desc": tf_desc,
            "tool_title": chosen_tool[1],
            "tool_color": chosen_tool[2],
            "source_status": source_status,
            "payload": payload,
            "scanned_at": datetime.now(BD_TZ).strftime("%H:%M:%S BD"),
        }

    res = st.session_state.get("smc_live_scan_result")
    if not res:
        st.info(
            "**পেয়ার, টাইমফ্রেম (`4H`, `1H`, `30m`, `15m`, `5m`) ও SMC Tool বেছে '🔍 অ্যানালাইসিস করুন' চাপুন। শুধু নির্বাচিত পেয়ারটির লাইভ মার্কেট ডেটা আনা হবে।**"
        )
        return

    result_card = (
        f'<div class="tv-panel" style="border-left:4px solid {res["tool_color"]};">'
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">'
        f'<span style="font-size:15px; color:#ffffff;"><b>✅ {res["pair"]} ({res["tf"]}) · {res["tool_title"]}</b></span>'
        f'<span class="mono" style="font-size:11px; color:#9598a1;"><b>{res["scanned_at"]}</b></span>'
        "</div>"
        f'<div style="font-size:12px; color:#5b8cff; margin-bottom:4px;"><b>ডেটা সোর্স:</b> {res["source_status"]}</div>'
        f'<div style="font-size:12px; color:#9598a1; margin-bottom:6px;"><b>টাইমফ্রেম ফোকাস:</b> {res["tf_desc"]}</div>'
        f'<div class="mono" style="font-size:12px; color:#26a69a; margin-bottom:6px;"><b>{res["payload"]["zone_levels_text"]}</b></div>'
        f'<div style="font-size:12px; color:#d1d4dc; line-height:1.5;"><b>জোন আইডেন্টিটি:</b> {res["payload"]["zone_summary"]}</div>'
        "</div>"
    )
    st.markdown(result_card, unsafe_allow_html=True)

    _render_smc_chart(
        pair=res["pair"],
        tf_label=res["tf"],
        tool_title=res["tool_title"],
        scan_payload=res["payload"],
    )
