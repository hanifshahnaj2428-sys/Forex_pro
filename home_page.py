from datetime import datetime
import pytz
import streamlit as st

BD_TZ = pytz.timezone("Asia/Dhaka")

SESSIONS = [
    ("সিডনি (Sydney)", 3, 12),
    ("টোকিও (Tokyo)", 6, 15),
    ("লন্ডন (London)", 14, 23),
    ("নিউ ইয়র্ক (New York)", 19, 4),  # ১৯:০০ BD -> পরদিন ০৪:০০ BD
]


def _is_in_range(hour: int, start: int, end: int) -> bool:
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def _price_badge(current: float, pdh: float, pdl: float) -> str:
    if pdh <= pdl:
        return "মাঝামাঝি (Mid-Range)"
    if current > pdh:
        return "PDH ব্রেক"
    if current < pdl:
        return "PDL ব্রেক"
    span = pdh - pdl
    pos = (current - pdl) / span
    if pos >= 0.8:
        return "PDH-এর কাছে"
    if pos <= 0.2:
        return "PDL-এর কাছে"
    return "মাঝামাঝি (Mid-Range)"


def render_home(data: dict) -> None:
    now_bd = datetime.now(BD_TZ)
    hour = now_bd.hour

    st.subheader("**বিডি টার্মিনাল • UTC+6**")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown(f"### **{now_bd.strftime('%H:%M:%S')}**")
        st.markdown(f"**{now_bd.strftime('%a, %d %b %Y')}**")
    with c2:
        overlap_active = _is_in_range(hour, 19, 23)
        if overlap_active:
            st.success("**লন্ডন ও নিউ ইয়র্ক ওভারল্যাপ: চালু**")
        else:
            st.markdown("**ওভারল্যাপ সময়:** **১৯:০০ – ২৩:০০ BD**")

    st.markdown("#### **মার্কেট সেশনসমূহ**")
    cols = st.columns(2)
    for idx, (name, start, end) in enumerate(SESSIONS):
        is_open = _is_in_range(hour, start, end)
        status_text = "**খোলা (OPEN)**" if is_open else "**বন্ধ (CLOSED)**"
        with cols[idx % 2]:
            st.markdown(
                f"**{name}** — {status_text}  \n"
                f"**{start:02d}:০০ – {end:02d}:০০ BD**",
                unsafe_allow_html=True,
            )

    st.divider()
    st.markdown("#### **PDH / PDL ওয়াচলিস্ট**")
    active_pairs = [(k, v) for k, v in data["pairs"].items() if v.get("active", True)]
    if not active_pairs:
        st.info("**কোনো পেয়ার সক্রিয় নেই। সেটিংস থেকে পেয়ার চালু করুন।**")
    else:
        for pair, cfg in active_pairs:
            pdh = float(cfg["pdh"])
            pdl = float(cfg["pdl"])
            curr = float(cfg["current"])
            badge = _price_badge(curr, pdh, pdl)
            progress = 0.5 if pdh == pdl else max(0.0, min(1.0, (curr - pdl) / (pdh - pdl)))

            with st.container(border=True):
                top_l, top_r = st.columns([2, 1])
                top_l.markdown(f"**{pair}** · **{cfg.get('name', '')}**")
                top_r.markdown(f"**{curr}**  \n**{badge}**")
                st.progress(progress)
                b_l, b_r = st.columns(2)
                b_l.markdown(f"**PDL:** **{pdl}**")
                b_r.markdown(f"**PDH:** **{pdh}**")

    st.divider()
    st.markdown("#### **ইকোনমিক নিউজ অ্যালার্ট**")
    alerts = data.get("news_alerts", [])
    if alerts:
        for item in alerts:
            with st.container(border=True):
                st.markdown(
                    f"**কারেন্সি:** **{item.get('currency', '')}** · "
                    f"**ইমপ্যাক্ট:** **{item.get('impact', 'High')}** · "
                    f"**সময়:** **{item.get('time', '')} BD**"
                )
                st.markdown(f"**ইভেন্ট:** **{item.get('event', '')}**")
    else:
        st.markdown("**বর্তমানে কোনো সক্রিয় নিউজ অ্যালার্ট নেই।**")
