from datetime import datetime
import pytz
import streamlit as st

BD_TZ = pytz.timezone("Asia/Dhaka")

SESSIONS = [
    ("Sydney", 3, 12),
    ("Tokyo", 6, 15),
    ("London", 14, 23),
    ("New York", 19, 4),  # 19:00 BD -> 04:00 BD next day
]


def _is_in_range(hour: int, start: int, end: int) -> bool:
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def _price_badge(current: float, pdh: float, pdl: float) -> str:
    if pdh <= pdl:
        return "Mid-Range"
    if current > pdh:
        return "PDH Break"
    if current < pdl:
        return "PDL Break"
    span = pdh - pdl
    pos = (current - pdl) / span
    if pos >= 0.8:
        return "Near PDH"
    if pos <= 0.2:
        return "Near PDL"
    return "Mid-Range"


def render_home(data: dict) -> None:
    now_bd = datetime.now(BD_TZ)
    hour = now_bd.hour

    st.subheader("BD Terminal • UTC+6")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown(f"### {now_bd.strftime('%H:%M:%S')}")
        st.caption(now_bd.strftime("%a, %d %b %Y"))
    with c2:
        overlap_active = _is_in_range(hour, 19, 23)
        if overlap_active:
            st.success("London & NY Overlap: ACTIVE")
        else:
            st.caption("Overlap: 19:00 – 23:00 BD")

    st.markdown("#### Market Sessions")
    cols = st.columns(2)
    for idx, (name, start, end) in enumerate(SESSIONS):
        is_open = _is_in_range(hour, start, end)
        status_text = "OPEN" if is_open else "CLOSED"
        with cols[idx % 2]:
            st.markdown(
                f"**{name}** — `{status_text}`  \n"
                f"<small>{start:02d}:00 – {end:02d}:00 BD</small>",
                unsafe_allow_html=True,
            )

    st.divider()
    st.markdown("#### PDH / PDL Watchlist")
    active_pairs = [(k, v) for k, v in data["pairs"].items() if v.get("active", True)]
    if not active_pairs:
        st.info("কোনো পেয়ার সক্রিয় নেই। Settings থেকে পেয়ার চালু করুন।")
    else:
        for pair, cfg in active_pairs:
            pdh = float(cfg["pdh"])
            pdl = float(cfg["pdl"])
            curr = float(cfg["current"])
            badge = _price_badge(curr, pdh, pdl)
            progress = 0.5 if pdh == pdl else max(0.0, min(1.0, (curr - pdl) / (pdh - pdl)))

            with st.container(border=True):
                top_l, top_r = st.columns([2, 1])
                top_l.markdown(f"**{pair}** · <small>{cfg.get('name', '')}</small>", unsafe_allow_html=True)
                top_r.markdown(f"**{curr}**  \n`{badge}`")
                st.progress(progress)
                b_l, b_r = st.columns(2)
                b_l.caption(f"PDL: {pdl}")
                b_r.caption(f"PDH: {pdh}")

    st.divider()
    st.markdown("#### Economic News Alerts")
    alerts = data.get("news_alerts", [])
    if alerts:
        for item in alerts:
            with st.container(border=True):
                st.markdown(
                    f"**{item.get('currency', '')}** · `{item.get('impact', 'High')}` · "
                    f"**{item.get('time', '')} BD**"
                )
                st.write(item.get("event", ""))
    else:
        st.caption("বর্তমানে কোনো সক্রিয় নিউজ অ্যালার্ট নেই।")
