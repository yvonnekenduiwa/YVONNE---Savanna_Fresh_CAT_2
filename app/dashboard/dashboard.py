"""Savanna Fresh Cold-Chain Monitoring - live BI dashboard (Streamlit).

The dashboard presents itself as the Savanna Fresh application: framework
chrome (toolbar, deploy button, menu, footer) is suppressed where Streamlit
allows it, and every visible control is a working application control.

Every number on this page is read from the SQLite database written by the
stream processor (or queried live from the broker for connectivity/lag).
Run with:  streamlit run app/dashboard/dashboard.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Streamlit executes this file directly, so make the project importable.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.common.config import get_settings
from app.common.timeutil import fmt_ts, now_iso, now_utc, parse_ts, seconds_between
from app.database import db
from app.dashboard import data_access as da

EAT = timezone(timedelta(hours=3))
THRESHOLD = get_settings().temperature_threshold_c
REFRESH_SECONDS = 5
NBSP = "\u00a0"

PAGES = [
    "Overview",
    "Storage rooms",
    "Sensors",
    "Temperature history",
    "Event monitoring",
    "Alerts & incidents",
    "Notifications",
    "System health",
    "Business KPIs",
    "Settings",
]

st.set_page_config(page_title="Savanna Fresh Cold-Chain Monitoring", page_icon="❄", layout="wide")

CSS = """
<style>
/* ---- Product identity: suppress framework chrome ---------------------- */
/* Note: the toolbar is NOT hidden - with toolbarMode="minimal" it contains
   only the sidebar expand control, which mobile users need for navigation. */
#MainMenu, footer, [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="manage-app-button"] { display: none !important; }
[data-testid="stHeader"] { background: transparent; }

/* ---- Typography -------------------------------------------------------- */
html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"],
h1, h2, h3, h4, p, label, button, input, select, textarea, td, th {
    font-family: "Segoe UI", "Inter", Arial, Helvetica, sans-serif !important;
}
h1 { font-size: 1.4rem !important; letter-spacing: -0.02em; }
h2 { font-size: 1.12rem !important; letter-spacing: -0.01em; margin-top: .6rem !important; }
h3 { font-size: .98rem !important; }

/* ---- Palette ----------------------------------------------------------- */
:root { --ink:#102a3a; --muted:#5c7284; --line:#e3e8ec; --accent:#0b6e8a;
        --bad:#b83227; --ok:#2e8b57; --warn:#b7791f; --panel:#ffffff; }
.stApp { background: #f5f7f9; }
.block-container { padding-top: 1rem; padding-bottom: 2.2rem; max-width: 1460px; }

/* ---- Sidebar navigation ------------------------------------------------ */
[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid var(--line); }
[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: .3rem .55rem; border-radius: 8px; margin: .05rem 0; width: 100%; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: #eef3f6; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: #0b6e8a; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #ffffff !important; font-weight: 700; }
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child { display: none; }
[data-testid="stSidebar"] [role="radiogroup"] p { font-size: .9rem; color: var(--ink); }

/* ---- Mobile ergonomics ------------------------------------------------- */
/* Keep the native sidebar toggle comfortably tappable whenever the sidebar
   can be collapsed (phones and tablets); desktop keeps the compact default. */
@media (max-width: 1023px) {
    [data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"] button {
        min-width: 44px; min-height: 44px;
    }
}

/* ---- Header ------------------------------------------------------------ */
.sf-header { display:flex; justify-content:space-between; align-items:flex-end;
  border-bottom:2px solid var(--ink); padding-bottom:.55rem; margin-bottom:.9rem; }
.sf-title { font-size:1.5rem; font-weight:800; color:var(--ink); letter-spacing:-0.02em; line-height:1.15; }
.sf-title span { color: var(--accent); }
.sf-sub { color:var(--muted); font-size:.82rem; margin-top:.15rem; }
.sf-clock { text-align:right; color:var(--muted); font-size:.78rem; }
.sf-clock b { color:var(--ink); font-size:.9rem; }

/* ---- Data-as-of strip -------------------------------------------------- */
.asof { display:flex; gap:1.5rem; flex-wrap:wrap; background:#102a3a; color:#fff;
  border-radius:10px; padding:.7rem 1.05rem; margin:.2rem 0 .9rem 0; }
.asof .cell { min-width: 130px; }
.asof .l { color:#9fb4c2; font-size:.66rem; text-transform:uppercase; letter-spacing:.08em; }
.asof b { font-size:.94rem; font-weight:600; }
.asof .lag-ok { color:#7ee2a8; } .asof .lag-warn { color:#ffd479; } .asof .lag-bad { color:#ff8a7a; }

/* ---- Cards ------------------------------------------------------------- */
.kpi { background:var(--panel); border:1px solid var(--line); border-left:4px solid var(--accent);
  border-radius:10px; padding:.62rem .82rem; min-height:80px; box-shadow: 0 1px 2px rgba(16,42,58,.04); }
.kpi .v { font-size:1.4rem; font-weight:800; color:var(--ink); line-height:1.25; white-space: nowrap; }
.kpi .l { color:var(--muted); font-size:.7rem; text-transform:uppercase; letter-spacing:.07em; margin-top:.15rem; }
.kpi .h { color:var(--muted); font-size:.72rem; margin-top:.2rem; }
.kpi.bad { border-left-color:var(--bad); } .kpi.ok { border-left-color:var(--ok); }
.kpi.warn { border-left-color:var(--warn); } .kpi.muted { border-left-color:#9fb0bc; }

.badge { display:inline-block; padding:.08rem .48rem; border-radius:999px; font-size:.71rem; font-weight:700; }
.badge-ok { background:#e1f2e8; color:var(--ok); } .badge-bad { background:#f9e4e1; color:var(--bad); }
.badge-warn { background:#fbf0d9; color:var(--warn); } .badge-muted { background:#edf1f4; color:var(--muted); }

.sf-table { width:100%; border-collapse:collapse; background:#fff; border:1px solid var(--line);
  border-radius:10px; overflow:hidden; font-size:.84rem; }
.sf-table th { text-align:left; background:#eef3f6; color:var(--ink); padding:.42rem .55rem;
  font-size:.71rem; text-transform:uppercase; letter-spacing:.05em; white-space:nowrap; }
.sf-table td { padding:.4rem .55rem; border-top:1px solid var(--line); color:#22394a; vertical-align:top; }
.sf-table tr:hover td { background:#f7fafb; }
.num { white-space: nowrap; font-variant-numeric: tabular-nums; }

.sf-alert { background:#fff; border:1px solid #efc7c1; border-left:5px solid var(--bad);
  border-radius:10px; padding:.7rem .95rem; margin-bottom:.55rem; }
.sf-alert.warn { border-color:#ecd9b4; border-left-color:var(--warn); }
.sf-alert .t { font-weight:800; font-size:.98rem; color:var(--bad); }
.sf-alert.warn .t { color:var(--warn); }
.sf-alert .m { color:var(--muted); font-size:.79rem; margin-top:.15rem; }
.note { color:var(--muted); font-size:.79rem; }
.sf-brand { margin-bottom:.6rem; }
.sf-brand .n { font-weight:800; font-size:1.08rem; color:var(--ink); letter-spacing:-.01em; }
.sf-brand .n span { color:var(--accent); }
.sf-brand .s { color:var(--muted); font-size:.75rem; }
.sf-sidefoot { color:var(--muted); font-size:.72rem; border-top:1px solid var(--line); padding-top:.5rem; }
</style>
"""


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def eat(value) -> str:
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return "never"
    return parse_ts(value).astimezone(EAT).strftime("%Y-%m-%d %H:%M:%S EAT")


def fmt_temp(value, digits: int = 1) -> str:
    if value is None or pd.isna(value):
        return "-"
    return f"{value:.{digits}f}{NBSP}°C"


def to_eat_series(series: pd.Series) -> pd.Series:
    """UTC-naive timestamps from SQLite -> Nairobi display time (fixed +03:00)."""
    return pd.to_datetime(series) + pd.Timedelta(hours=3)


def kpi(label: str, value, kind: str = "", hint: str = "") -> str:
    hint_html = f'<div class="h">{hint}</div>' if hint else ""
    return (f'<div class="kpi {kind}"><div class="v">{value}</div>'
            f'<div class="l">{label}</div>{hint_html}</div>')


def badge(status: str | None) -> str:
    mapping = {
        "NORMAL": "badge-ok", "BREACH": "badge-bad",
        "NO DATA": "badge-muted", "ACTIVE": "badge-ok", "STALE": "badge-warn", "OFFLINE": "badge-bad",
        "CONFIRMED": "badge-bad", "OPEN": "badge-warn", "RESOLVED": "badge-ok",
        "SENT": "badge-ok", "SIMULATED": "badge-warn", "FAILED": "badge-bad",
        "RUNNING": "badge-ok", "STOPPED": "badge-muted", "ERROR": "badge-bad",
        "UNKNOWN": "badge-muted", "NOT_CONFIGURED": "badge-warn",
        "NO RECENT HEARTBEAT": "badge-warn", "DELIVERY NOT CONFIRMED": "badge-muted",
    }
    if not status:
        return '<span class="badge badge-muted">-</span>'
    return f'<span class="badge {mapping.get(status, "badge-muted")}">{status}</span>'


def html_table(df: pd.DataFrame) -> str:
    return df.to_html(escape=True, index=False, classes="sf-table", border=0)


def get_conn():
    return da.connect()


def observe(conn) -> None:
    """Record dashboard availability for latency measurement (one write per refresh)."""
    try:
        db.observe_visible_events(conn)
        conn.commit()
    except Exception:
        # Never leave an open write transaction behind - that would block the
        # whole pipeline until this process exits.
        try:
            conn.rollback()
        except Exception:
            pass


@st.cache_data(ttl=10, show_spinner=False)
def broker_status(_tick: int) -> dict:
    """Live broker connectivity + per-partition lag (cached for 10 s)."""
    from app.broker import admin
    settings = get_settings()
    out: dict = {"reachable": admin.broker_reachable(), "error": None, "topics": {}, "lag": {}}
    if not out["reachable"]:
        return out
    try:
        for topic in (settings.topic_events, settings.topic_processed, settings.topic_alerts):
            for d in admin.describe_topics([topic]):
                out["topics"][topic] = len(d["partitions"])
        for tp in admin.group_partition_state(settings.consumer_group, settings.topic_events):
            out["lag"][tp.partition] = {"committed": tp.committed, "end": tp.end, "lag": tp.lag}
    except Exception as exc:  # broker down mid-query
        out["error"] = str(exc)[:300]
    return out


def refresh_tick() -> int:
    return int(datetime.now(timezone.utc).timestamp()) // 10


# ---------------------------------------------------------------------------
# Shared header + freshness strip
# ---------------------------------------------------------------------------

def render_header(conn) -> None:
    st.markdown(
        '<div class="sf-header"><div>'
        '<div class="sf-title">Savanna Fresh <span>| Cold-Chain Monitoring</span></div>'
        '<div class="sf-sub">Temperature intelligence for refrigerated storage rooms</div>'
        '</div><div class="sf-clock">' + eat(now_iso()) +
        '<br><span>Nairobi (EAT)</span></div></div>',
        unsafe_allow_html=True,
    )
    fresh = da.freshness(conn)
    lag = fresh["lag_seconds"]
    if lag is None:
        lag_html = '<span class="lag-bad">no sensor data yet</span>'
    elif lag < 60:
        lag_html = f'<span class="lag-ok">{lag:.0f}{NBSP}s old</span>'
    elif lag < 300:
        lag_html = f'<span class="lag-warn">{lag:.0f}{NBSP}s old</span>'
    else:
        lag_html = f'<span class="lag-bad">{lag:.0f}{NBSP}s old</span>'
    st.markdown(
        f"""
        <div class="asof">
          <div class="cell"><div class="l">DATA AS OF · dashboard refresh</div><b>{eat(now_iso())}</b></div>
          <div class="cell"><div class="l">Latest sensor event</div><b>{eat(fresh['latest_event_time'])}</b></div>
          <div class="cell"><div class="l">Latest ingestion</div><b>{eat(fresh['latest_ingestion_time'])}</b></div>
          <div class="cell"><div class="l">Latest processing</div><b>{eat(fresh['latest_processing_time'])}</b></div>
          <div class="cell"><div class="l">Sensor data age</div><b>{lag_html}</b></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("What do these timestamps mean?", expanded=False):
        st.markdown(
            "- **Data as of / dashboard refresh** - when this page was rendered. The dashboard "
            "refreshes every 5 s; this says nothing about when sensors last reported.\n"
            "- **Latest sensor event** - `event_time` of the newest reading (when the measurement happened).\n"
            "- **Latest ingestion** - when that reading reached the producer.\n"
            "- **Latest processing** - when the stream processor wrote it to the database.\n"
            "- **Sensor data age** - now minus latest sensor event. Green < 1 min, amber < 5 min, red beyond. "
            "The dashboard can be fresh while sensor data is old - for example when the producer is stopped."
        )


def empty_state(message: str, hint: str = "") -> None:
    st.info(message + (f"\n\n{hint}" if hint else ""))


def service_row(conn, name: str, label: str) -> None:
    info = da.service_status(conn, name)
    st.markdown(f"**{label}** {badge(info['status'])}", unsafe_allow_html=True)
    if info["updated_at"]:
        st.caption(f"last heartbeat {eat(info['updated_at'])} ({info['age_seconds']:.0f}s ago)")
    else:
        st.caption("no heartbeat recorded")
    if info["detail"]:
        st.caption(info["detail"][:150])


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_overview(conn, filters) -> None:
    ov = da.overview(conn)
    rooms = da.current_room_temperatures(conn)
    breached = int((rooms["status"] == "BREACH").sum()) if not rooms.empty else 0
    normal = int((rooms["status"] == "NORMAL").sum()) if not rooms.empty else 0
    cols = st.columns(5)
    cols[0].markdown(kpi("Storage rooms", ov["rooms"]), unsafe_allow_html=True)
    cols[1].markdown(kpi("Sensors reporting", f'{ov["active_sensors"]}/{ov["sensors"]}', hint="within 10 min"),
                     unsafe_allow_html=True)
    cols[2].markdown(kpi("Rooms normal", normal, "ok"), unsafe_allow_html=True)
    cols[3].markdown(kpi("Rooms breached", breached, "bad" if breached else ""), unsafe_allow_html=True)
    cols[4].markdown(kpi("Confirmed alerts active", ov["active_alerts"], "bad" if ov["active_alerts"] else ""),
                     unsafe_allow_html=True)

    cols = st.columns(3)
    cols[0].markdown(kpi("Unconfirmed breaches", ov["open_breaches"], "warn" if ov["open_breaches"] else "",
                         hint="open, under 5 min"), unsafe_allow_html=True)
    cols[1].markdown(kpi("Resolved incidents", ov["resolved_alerts"]), unsafe_allow_html=True)
    latest = ov["latest_event"]
    cols[2].markdown(kpi("Latest reading", fmt_temp(latest["temperature_celsius"]) if latest else "-"),
                     unsafe_allow_html=True)
    if latest:
        st.caption(f"Latest event from {latest['sensor_id']} ({latest['storage_room_id']}) at {eat(latest['event_time'])}")

    st.subheader("Current temperature by storage room")
    if rooms.empty or rooms["temperature_celsius"].isna().all():
        empty_state("No sensor readings yet.", "Start the system: scripts\\start_system.ps1")
    else:
        view = rooms.copy()
        view["Temperature"] = view["temperature_celsius"].apply(fmt_temp)
        view["Status"] = view["status"]
        view["Target"] = view.apply(lambda r: f"{r['target_min_c']:g} to {r['target_max_c']:g}{NBSP}°C", axis=1)
        view["Last reading"] = view["event_time"].apply(eat)
        view = view[["storage_room_id", "room_name", "branch_name", "Temperature", "Target", "Status", "Last reading"]]
        view.columns = ["Room", "Name", "Branch", "Temperature", "Target range", "Status", "Last reading"]
        st.markdown(html_table(view), unsafe_allow_html=True)

    st.subheader("Active breaches")
    inc = da.incidents(conn, only_active=True)
    if inc.empty:
        st.success("No active temperature breaches.")
    else:
        for _, row in inc.iterrows():
            minutes = int(row["duration_seconds"] // 60)
            cls = "warn" if row["status"] == "OPEN" else ""
            state = "unconfirmed breach" if row["status"] == "OPEN" else "confirmed incident"
            st.markdown(
                f'<div class="sf-alert {cls}"><div class="t">{row["room_name"]} · {state} · peak {fmt_temp(row["peak_temperature"])}</div>'
                f'<div class="m">{row["incident_id"]} · started {eat(row["started_at"])} · {minutes} min · '
                f'notification: {row["notification_status"] or "none"}</div></div>',
                unsafe_allow_html=True,
            )


def page_rooms(conn, filters) -> None:
    st.subheader("Storage rooms")
    rooms = da.storage_rooms_overview(conn)
    if rooms.empty:
        empty_state("No storage rooms configured.")
        return
    cols = st.columns(4)
    cols[0].markdown(kpi("Rooms", len(rooms)), unsafe_allow_html=True)
    cols[1].markdown(kpi("Total capacity", f"{rooms['capacity_litres'].sum():,} L"), unsafe_allow_html=True)
    cols[2].markdown(kpi("Rooms normal", int((rooms["status"] == "NORMAL").sum()), "ok"), unsafe_allow_html=True)
    cols[3].markdown(kpi("Rooms breached", int((rooms["status"] == "BREACH").sum()), "bad"), unsafe_allow_html=True)

    view = rooms.copy()
    view["Latest temp"] = view["latest_temp"].apply(fmt_temp)
    view["Target"] = view.apply(lambda r: f"{r['target_min_c']:g} to {r['target_max_c']:g}{NBSP}°C", axis=1)
    view["Last event"] = view["last_event"].apply(eat)
    view = view[["storage_room_id", "room_name", "branch_name", "city", "Target", "capacity_litres",
                 "sensors", "readings", "Latest temp", "status", "Last event"]]
    view.columns = ["Room", "Name", "Branch", "City", "Target range", "Capacity (L)", "Sensors",
                    "Readings", "Latest temp", "Status", "Last event"]
    st.markdown(html_table(view), unsafe_allow_html=True)

    st.subheader("Room sensor mapping")
    sensors = da.sensors_overview(conn)
    if sensors.empty:
        empty_state("No sensors registered.")
    else:
        mapping = sensors[["sensor_id", "storage_room_id", "room_name", "branch_name", "last_event"]].copy()
        mapping["last_event"] = mapping["last_event"].apply(eat)
        mapping.columns = ["Sensor", "Room ID", "Room", "Branch", "Last reading"]
        st.markdown(html_table(mapping), unsafe_allow_html=True)


def page_sensors(conn, filters) -> None:
    st.subheader("Sensor monitoring")
    sensors = da.sensors_overview(conn)
    if sensors.empty:
        empty_state("No sensors registered.")
        return
    cols = st.columns(4)
    cols[0].markdown(kpi("Sensors", len(sensors)), unsafe_allow_html=True)
    cols[1].markdown(kpi("Active", int((sensors["status"] == "ACTIVE").sum()), "ok", hint="reading < 60 s old"),
                     unsafe_allow_html=True)
    cols[2].markdown(kpi("Stale", int((sensors["status"] == "STALE").sum()), "warn", hint="60 s - 10 min"),
                     unsafe_allow_html=True)
    cols[3].markdown(kpi("Offline", int((sensors["status"].isin(["OFFLINE", "NO DATA"])).sum()), "bad",
                         hint="> 10 min or never"), unsafe_allow_html=True)

    view = sensors.copy()
    view["Last reading"] = view["last_event"].apply(eat)
    view["Age"] = view["age_seconds"].apply(lambda a: "-" if a is None else f"{a:.0f} s")
    view = view[["sensor_id", "sensor_type", "storage_room_id", "room_name", "branch_name", "readings",
                 "Last reading", "Age", "status"]]
    view.columns = ["Sensor", "Type", "Room ID", "Room", "Branch", "Readings", "Last reading", "Age", "Status"]
    st.markdown(html_table(view), unsafe_allow_html=True)
    st.caption("Status is derived from each sensor's own last temperature reading - never from the "
               "producer or consumer heartbeat. A running pipeline can still have an offline sensor.")


def page_temperature(conn, filters) -> None:
    st.subheader("Temperature history")
    minutes = st.session_state.get("minutes", 60)
    stats = da.temperature_stats(conn, **filters, minutes=minutes)
    c = st.columns(4)
    c[0].markdown(kpi("Readings", stats["count"], hint=f"last {minutes} min"), unsafe_allow_html=True)
    c[1].markdown(kpi("Average", fmt_temp(stats["avg"])), unsafe_allow_html=True)
    c[2].markdown(kpi("Minimum", fmt_temp(stats["min"])), unsafe_allow_html=True)
    c[3].markdown(kpi("Maximum", fmt_temp(stats["max"]),
                      "bad" if stats["max"] is not None and stats["max"] > THRESHOLD else ""), unsafe_allow_html=True)

    hist = da.temperature_history(conn, **filters, minutes=minutes)
    if hist.empty:
        empty_state("No readings for the selected filters.", "Adjust the filters or start the producer.")
        return
    hist["Time (EAT)"] = to_eat_series(hist["event_time"])
    fig = px.line(hist, x="Time (EAT)", y="temperature_celsius", color="storage_room_id",
                  labels={"Time (EAT)": "Event time (EAT)", "temperature_celsius": f"Temperature{NBSP}°C",
                          "storage_room_id": "Room"})
    fig.add_hline(y=THRESHOLD, line_dash="dash", line_color="#b83227",
                  annotation_text=f"Breach threshold {THRESHOLD:g}{NBSP}°C", annotation_position="top left")
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=30, b=10),
                      legend=dict(orientation="h", y=-0.25), paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      hovermode="x unified")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Five-minute tumbling-window aggregates")
    windows = da.window_aggregates(conn, **filters)
    if windows.empty:
        empty_state("No closed windows yet.",
                    "Windows close once the watermark passes their end (allowed out-of-orderness: 120 s).")
        return
    grouped = windows.groupby("window_start").apply(
        lambda g: pd.Series({
            "avg": (g["avg_temperature"] * g["readings"]).sum() / max(g["readings"].sum(), 1),
            "max": g["max_temperature"].max(),
            "min": g["min_temperature"].min(),
        }),
        include_groups=False,
    ).reset_index()
    grouped["Time (EAT)"] = to_eat_series(grouped["window_start"])
    wfig = go.Figure()
    wfig.add_trace(go.Bar(x=grouped["Time (EAT)"], y=grouped["avg"], name="Weighted average",
                         marker_color="#0b6e8a"))
    wfig.add_trace(go.Scatter(x=grouped["Time (EAT)"], y=grouped["max"], mode="markers",
                             name="Maximum", marker=dict(color="#b83227", symbol="diamond", size=8)))
    wfig.add_trace(go.Scatter(x=grouped["Time (EAT)"], y=grouped["min"], mode="markers",
                             name="Minimum", marker=dict(color="#2e8b57", symbol="triangle-up", size=8)))
    wfig.add_hline(y=THRESHOLD, line_dash="dash", line_color="#b83227")
    wfig.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10),
                       xaxis_title="Window start (EAT)", yaxis_title=f"Temperature{NBSP}°C",
                       paper_bgcolor="#ffffff", plot_bgcolor="#ffffff")
    st.plotly_chart(wfig, width="stretch")

    table = windows.copy()
    table["Start (EAT)"] = to_eat_series(table["window_start"]).dt.strftime("%H:%M")
    table["End (EAT)"] = to_eat_series(table["window_end"]).dt.strftime("%H:%M")
    for col in ("avg_temperature", "min_temperature", "max_temperature"):
        table[col] = table[col].apply(fmt_temp)
    table = table[["Start (EAT)", "End (EAT)", "sensor_id", "storage_room_id", "avg_temperature",
                   "min_temperature", "max_temperature", "readings", "late_events"]]
    table.columns = ["Start", "End", "Sensor", "Room", "Avg", "Min", "Max", "Readings", "Late"]
    st.dataframe(table, hide_index=True, width="stretch")


def page_events(conn, filters) -> None:
    st.subheader("Event monitoring")
    counts = da.pipeline_counts(conn)
    c = st.columns(4)
    c[0].markdown(kpi("Events stored", counts["events_processed"]), unsafe_allow_html=True)
    c[1].markdown(kpi("Late events", counts["late_events"], "warn" if counts["late_events"] else "",
                      hint="window already closed"), unsafe_allow_html=True)
    c[2].markdown(kpi("Duplicates dropped", counts["duplicate_events"], hint="same event id"), unsafe_allow_html=True)
    c[3].markdown(kpi("Invalid rejected", counts["rejected_events"], "warn" if counts["rejected_events"] else ""),
                  unsafe_allow_html=True)

    breakdown = da.event_type_breakdown(conn)
    if not breakdown.empty:
        fig = px.bar(breakdown, x="event_type", y="events",
                     labels={"event_type": "Event type", "events": "Events"})
        fig.update_layout(height=220, margin=dict(l=10, r=10, t=10, b=10),
                          paper_bgcolor="#ffffff", plot_bgcolor="#ffffff")
        st.plotly_chart(fig, width="stretch")

    st.subheader("Latest events")
    events = da.recent_events(conn, **filters, limit=25)
    if events.empty:
        empty_state("No events yet.")
    else:
        view = events.copy()
        view["temperature_celsius"] = view["temperature_celsius"].apply(fmt_temp)
        view["event_time"] = to_eat_series(view["event_time"]).dt.strftime("%Y-%m-%d %H:%M:%S")
        view.columns = ["Event time (EAT)", "Sensor", "Room", "Temperature", "Type", "Mode"]
        st.dataframe(view, hide_index=True, width="stretch")

    with st.expander("Late events (arrived after their window closed)", expanded=False):
        late = da.late_event_log(conn)
        if late.empty:
            st.success("No late events recorded.")
        else:
            st.dataframe(late, hide_index=True, width="stretch")

    with st.expander("Duplicate deliveries (dropped)", expanded=False):
        dups = da.duplicate_event_log(conn)
        if dups.empty:
            st.success("No duplicates recorded.")
        else:
            st.dataframe(dups, hide_index=True, width="stretch")

    with st.expander("Rejected invalid events", expanded=False):
        rejected = da.rejected_events(conn)
        if rejected.empty:
            st.success("No invalid events recorded.")
        else:
            st.dataframe(rejected, hide_index=True, width="stretch")


def page_alerts(conn, filters) -> None:
    st.subheader("Active temperature breaches")
    active = da.incidents(conn, only_active=True)
    if active.empty:
        st.success("No active breaches.")
    else:
        for _, row in active.iterrows():
            minutes = int(row["duration_seconds"] // 60)
            cls = "warn" if row["status"] == "OPEN" else ""
            state = "unconfirmed breach (< 5 min)" if row["status"] == "OPEN" else "confirmed incident"
            st.markdown(
                f'<div class="sf-alert {cls}"><div class="t">{row["room_name"]} · {state} · peak {fmt_temp(row["peak_temperature"])}</div>'
                f'<div class="m">{row["incident_id"]} · started {eat(row["started_at"])} · {minutes} min · '
                f'notification: {row["notification_status"] or "none"}</div></div>',
                unsafe_allow_html=True,
            )

    with st.expander("How to read incident states", expanded=False):
        st.markdown(
            "- **OPEN** - a breach is in progress but has lasted less than 5 minutes. No SMS is sent.\n"
            "- **CONFIRMED** - sustained above 8 °C for at least 5 minutes: this is an active alert.\n"
            "- **RESOLVED** - temperature returned to range (or the excursion ended). Resolved incidents keep "
            "their history.\n"
            "- **Notification** - `SIMULATED` when no recipient is configured, `SENT` when the sandbox accepted the "
            "request, `FAILED` on API failure, `none` when the breach never confirmed.\n"
            "- **Duration** is the incident span; the stored *breach duration* measures the last breach reading "
            "minus the first, which can be slightly shorter than the incident span."
        )

    unack = da.unacknowledged_confirmed(conn)
    if not unack.empty:
        st.subheader("Acknowledge alerts")
        options = {f'{row["incident_id"]} · {row["room_name"]}': row["incident_id"]
                   for _, row in unack.iterrows()}
        choice = st.selectbox("Confirmed incident awaiting acknowledgement", list(options), key="ack_choice")
        if st.button("Acknowledge", key="ack_button"):
            if db.acknowledge_incident(conn, options[choice]):
                st.success(f"Acknowledged {options[choice]}")
                st.rerun()

    st.subheader("Incident log")
    inc = da.incidents(conn)
    if inc.empty:
        empty_state("No incidents recorded yet.")
        return
    view = inc.copy()
    view["Started"] = view["started_at"].apply(eat)
    view["Resolved"] = view["resolved_at"].apply(eat)
    view["Duration (min)"] = (view["duration_seconds"] / 60).round(1)
    view["Peak"] = view["peak_temperature"].apply(fmt_temp)
    view = view[["incident_id", "room_name", "Started", "Resolved", "Duration (min)", "Peak",
                 "status", "notification_status", "resolution_reason"]]
    view.columns = ["Incident", "Room", "Started", "Resolved", "Duration (min)", "Peak",
                    "Status", "Notification", "Resolution"]
    st.dataframe(view, hide_index=True, width="stretch")


def page_notifications(conn, filters) -> None:
    st.subheader("SMS notifications")
    mode = da.sms_mode()
    summary = da.notification_summary(conn)

    cols = st.columns(4)
    cols[0].markdown(kpi("Notifications", sum(summary.values())), unsafe_allow_html=True)
    cols[1].markdown(kpi("Accepted by sandbox", summary.get("SENT", 0), "ok" if summary.get("SENT") else ""),
                     unsafe_allow_html=True)
    cols[2].markdown(kpi("Simulated (no API call)", summary.get("SIMULATED", 0),
                         "warn" if summary.get("SIMULATED") else ""), unsafe_allow_html=True)
    cols[3].markdown(kpi("Failed", summary.get("FAILED", 0), "bad" if summary.get("FAILED") else ""),
                     unsafe_allow_html=True)

    st.markdown(f"**Integration mode:** {badge(mode['mode'])} - {mode['explanation']}", unsafe_allow_html=True)
    detail = st.columns(4)
    detail[0].markdown(kpi("SMS enabled", str(mode["enabled"]), hint="SMS_ENABLED"),
                       unsafe_allow_html=True)
    detail[1].markdown(kpi("Credentials", "configured" if mode["credentials"] else "missing",
                           hint="API key is never shown"), unsafe_allow_html=True)
    detail[2].markdown(kpi("Recipient", "configured" if mode["recipient"] else "not configured",
                           hint="AT_RECIPIENT_PHONE"), unsafe_allow_html=True)
    detail[3].markdown(kpi("Environment", "sandbox" if mode["sandbox"] else "custom",
                           hint="not live SMS"), unsafe_allow_html=True)

    notif = da.notifications(conn)
    if notif.empty:
        empty_state("No notifications recorded yet.")
    else:
        st.dataframe(notif, hide_index=True, width="stretch")

    st.markdown(
        "**What the statuses mean**\n"
        "- `SIMULATED` - no Africa's Talking API call was made. The message text and the reason are stored locally.\n"
        "- `SENT` - the sandbox API accepted the request. Africa's Talking sandbox messages are simulated: "
        "this is **not** proof that a handset received anything.\n"
        "- `FAILED` - an API call was attempted and failed; the error is stored.\n"
        "- Delivery confirmation is **not** provided by the sandbox, so the application never claims it."
    )
    st.caption(f"Africa's Talking API base: {mode['base_url']} (an API endpoint, not a web page - "
               f"it is shown as text on purpose).")


def page_health(conn, filters) -> None:
    st.subheader("System health")
    status = broker_status(refresh_tick())
    counts = da.pipeline_counts(conn)

    c = st.columns(3)
    with c[0]:
        st.markdown(f"**Kafka broker** {badge('RUNNING' if status['reachable'] else 'ERROR')}",
                    unsafe_allow_html=True)
        if status["reachable"]:
            st.caption(f"reachable at {get_settings().kafka_bootstrap}")
            for t, n in status["topics"].items():
                st.caption(f"{t}: {n} partitions")
        else:
            st.caption("NOT reachable - start it with scripts\\start_broker.ps1")
    with c[1]:
        service_row(conn, "producer", "Producer")
    with c[2]:
        service_row(conn, "consumer", "Stream consumer")

    st.caption("Service status comes from heartbeats; a heartbeat older than 60 s is shown as "
               "'NO RECENT HEARTBEAT' instead of RUNNING. Sensor status is independent and lives on the Sensors page.")

    c = st.columns(4)
    c[0].markdown(kpi("Events stored", counts["events_processed"]), unsafe_allow_html=True)
    c[1].markdown(kpi("Late events", counts["late_events"], "warn" if counts["late_events"] else ""),
                  unsafe_allow_html=True)
    c[2].markdown(kpi("Duplicates dropped", counts["duplicate_events"]), unsafe_allow_html=True)
    c[3].markdown(kpi("Processing errors", counts["processing_errors"],
                      "bad" if counts["processing_errors"] else "ok"), unsafe_allow_html=True)

    st.subheader("Consumer group offsets and lag")
    st.caption(f"Group: {get_settings().consumer_group} · Topic: {get_settings().topic_events}")
    if status.get("lag"):
        lag_df = pd.DataFrame([
            {"Partition": p, "Committed": v["committed"], "End offset": v["end"], "Lag": v["lag"]}
            for p, v in sorted(status["lag"].items())
        ])
        st.dataframe(lag_df, hide_index=True, width="stretch")
        st.caption(f"Total lag: {int(lag_df['Lag'].fillna(0).sum())} (messages produced but not yet consumed)")
    else:
        empty_state("No committed offsets yet (or the broker is unreachable).")

    st.subheader("Recent committed offsets")
    offsets = da.offset_log(conn)
    if offsets.empty:
        empty_state("No commits logged yet.")
    else:
        st.dataframe(offsets, hide_index=True, width="stretch")

    st.subheader("Recent processing errors")
    errors = da.recent_errors(conn)
    if errors.empty:
        st.success("No processing errors recorded.")
    else:
        st.dataframe(errors, hide_index=True, width="stretch")

    st.subheader("End-to-end latency (last 60 minutes)")
    st.caption("Latency = dashboard observation time − event time. Sampling comes from live dashboard "
               "refreshes and from scripts\\run_latency_test.ps1; the full history is in reports\\latency_report.md.")
    summary = da.latency_summary(conn, mode="live", minutes=60)
    c = st.columns(5)
    for col, label, key in zip(c, ["p50", "p95", "average", "max", "samples"],
                              ["p50_ms", "p95_ms", "avg_ms", "max_ms", "count"]):
        value = summary[key]
        if key == "count":
            col.markdown(kpi(label, value), unsafe_allow_html=True)
        else:
            col.markdown(kpi(label, f"{value:.0f} ms" if value is not None else "-"), unsafe_allow_html=True)
    samples = da.latency_samples(conn, mode="live", limit=500, minutes=60)
    if not samples.empty:
        samples["event_time"] = pd.to_datetime(samples["event_time"])
        fig = px.histogram(samples, x="e2e_latency_ms", nbins=40,
                          labels={"e2e_latency_ms": "end-to-end latency (ms)"})
        fig.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10),
                          paper_bgcolor="#ffffff", plot_bgcolor="#ffffff")
        st.plotly_chart(fig, width="stretch")


def page_business_kpis(conn, filters) -> None:
    """Business KPI page driven by the governed semantic layer (additive page)."""
    from app.analytics import governance as gov
    from app.analytics import metrics as mt

    st.subheader("Business KPIs")
    st.caption("Governed metrics from metrics/metrics.yml, read from the analytical warehouse. "
               "The operational database is not modified.")

    analytics_db = get_settings().db_path.parent / "analytics.db"
    if not analytics_db.exists():
        empty_state("The analytical warehouse has not been built yet.",
                    "Run: python -m app.analytics.build")
        return
    try:
        catalogue = mt.load_metrics()
        metric_conn = mt.connect(analytics_db)
        audit_conn = mt.connect(analytics_db, readonly=False)
    except Exception as exc:
        st.warning(f"Semantic layer unavailable: {exc}")
        return
    try:
        role = gov.Role(st.selectbox("Demo role (access control)", [r.value for r in gov.Role], key="kpi_role"))
        policy = gov.policy_for(role)
        branch = filters.get("branch")

        state = metric_conn.execute(
            "SELECT last_run_id, status, updated_at FROM analytics_build_state WHERE id = 1"
        ).fetchone()
        if state:
            st.caption(f"DATA AS OF {eat(state['updated_at'])} · build {state['last_run_id']} · {state['status']}")

        visible = {mid: m for mid, m in catalogue.items()
                   if m.is_implemented and gov.can_access_metric(role, m)}
        denied = [mid for mid, m in catalogue.items()
                  if m.is_implemented and not gov.can_access_metric(role, m)]
        gov.audit(audit_conn, actor="demo-user", role=role.value, action="KPI_PAGE_VIEW",
                  object_name="Business KPIs", details=f"visible={len(visible)} denied={len(denied)}")
        if denied:
            gov.audit(audit_conn, actor="demo-user", role=role.value, action="METRIC_ACCESS_DENIED",
                      object_name=", ".join(denied), outcome="DENIED")

        if policy.branch_scoped and not branch:
            st.warning("This role is branch-scoped: select a Branch in the sidebar to see branch-scoped metrics.")

        def scoped_filters(metric):
            if not policy.branch_scoped:
                return {}
            if not branch:
                return None
            return gov.scope_metric_filters(metric_conn, metric, role, branch)

        def value(metric_id: str):
            if metric_id not in visible:
                return None
            metric_filters = scoped_filters(catalogue[metric_id])
            if metric_filters is None:
                return None
            frame = mt.query(metric_id, filters=metric_filters or None,
                             conn=metric_conn, metrics=catalogue)
            return None if frame.empty else float(frame["value"].iloc[0])

        def fmt(metric_id: str, v) -> str:
            if v is None:
                return "-"
            unit = catalogue[metric_id].unit
            if unit == "KES":
                return f"KES {v:,.0f}"
            if unit == "ms":
                return f"{v:,.0f} ms"
            if unit == "%":
                return f"{v:,.1f}%"
            if unit == "minutes":
                return f"{v:,.1f} min"
            return f"{v:,.1f}"

        card_ids = [mid for mid in ("M-01", "M-02", "M-03", "M-04") if mid in visible]
        if card_ids:
            cols = st.columns(len(card_ids))
            for col, metric_id in zip(cols, card_ids):
                col.markdown(kpi(catalogue[metric_id].name, fmt(metric_id, value(metric_id)),
                                 hint=catalogue[metric_id].target), unsafe_allow_html=True)
        if denied:
            st.caption(f"Restricted for {role.value}: " + ", ".join(denied))

        st.subheader("Compliance by storage room")
        if "M-02" in visible:
            chart_filters = scoped_filters(catalogue["M-02"])
            if chart_filters is None:
                empty_state("Select a branch to view this chart.")
            else:
                frame = mt.query("M-02", dimensions=["room_name"], filters=chart_filters or None,
                                 conn=metric_conn, metrics=catalogue)
                if frame.empty:
                    empty_state("No compliance data yet.")
                else:
                    fig = px.bar(frame, x="room_name", y="value",
                                 labels={"room_name": "", "value": "Compliance %"},
                                 color="value", color_continuous_scale=["#c0392b", "#f39c12", "#2e8b57"],
                                 range_color=(0, 100))
                    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                                      coloraxis_showscale=False, paper_bgcolor="rgba(0,0,0,0)",
                                      plot_bgcolor="rgba(0,0,0,0)")
                    st.plotly_chart(fig, width="stretch")

        st.subheader("Gross Profit - two governed definitions")
        if "M-14" in visible and "M-15" in visible:
            commercial, finance = value("M-14"), value("M-15")
            cols = st.columns(3)
            cols[0].markdown(kpi("Gross Profit - Commercial", fmt("M-14", commercial),
                                 hint="Revenue - COGS"), unsafe_allow_html=True)
            cols[1].markdown(kpi("Gross Profit - Finance", fmt("M-15", finance),
                                 hint="Revenue - COGS - Logistics - Spoilage"), unsafe_allow_html=True)
            cols[2].markdown(kpi("Definition gap", f"KES {(commercial or 0) - (finance or 0):,.0f}",
                                 hint="Logistics + Spoilage"), unsafe_allow_html=True)
        else:
            st.caption("Commercial metrics are restricted for this role.")

        st.subheader("Certified metric catalogue")
        rows = []
        for metric in visible.values():
            rows.append({
                "ID": metric.id,
                "KPI": metric.name,
                "Value": fmt(metric.id, value(metric.id)),
                "Unit": metric.unit,
                "Owner": metric.owner,
                "Definition": metric.description,
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        planned = [m.id for m in catalogue.values() if not m.is_implemented]
        if planned:
            st.caption("Planned metrics (not yet computable): " + ", ".join(planned))

        with st.expander("Audit log (last 10 access events)"):
            st.dataframe(gov.recent_audit(audit_conn, 10), hide_index=True, width="stretch")
    finally:
        metric_conn.close()
        audit_conn.close()

def page_settings(conn, filters) -> None:
    st.subheader("Settings & configuration")
    st.caption("Effective configuration read from .env (secrets are never displayed). "
               "Change values in .env and restart the services.")
    config = pd.DataFrame(da.configuration_summary())
    st.dataframe(config, hide_index=True, width="stretch")

    st.subheader("Service endpoints")
    st.markdown(
        f"- Kafka broker: `{get_settings().kafka_bootstrap}`\n"
        f"- Dashboard: `http://localhost:8501`\n"
        f"- Database: `{da.display_path(get_settings().db_path)}` (relative to the project folder)"
    )

    st.subheader("Alert rule")
    st.markdown(
        f"- Alert when temperature is above **{THRESHOLD:g}{NBSP}°C** for at least "
        f"**{get_settings().breach_sustain_seconds // 60} minutes** of event time.\n"
        "- One SMS per confirmed incident; recovery resolves the incident.\n"
        "- Recovery requires a reading at or below 7.5 °C (0.5 °C hysteresis against sensor noise)."
    )

    st.subheader("Operations")
    st.markdown(
        "- Start: `scripts\\start_system.ps1` (or `START_SAVANNA_FRESH.bat`)\n"
        "- Stop: `scripts\\stop_system.ps1` (or `STOP_SAVANNA_FRESH.bat`)\n"
        "- Tests: `scripts\\run_tests.ps1`\n"
        "- Recovery demo: `scripts\\run_recovery_test.ps1`\n"
        "- Latency measurement: `scripts\\run_latency_test.ps1`\n"
        "- SMS test: `scripts\\test_sms.ps1`\n"
        "- Reset demo data: `scripts\\reset_demo_data.ps1` (destructive, demo data only)"
    )


PAGE_RENDERERS = {
    "Overview": page_overview,
    "Storage rooms": page_rooms,
    "Sensors": page_sensors,
    "Temperature history": page_temperature,
    "Event monitoring": page_events,
    "Alerts & incidents": page_alerts,
    "Notifications": page_notifications,
    "System health": page_health,
    "Business KPIs": page_business_kpis,
    "Settings": page_settings,
}


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    conn = get_conn()

    with st.sidebar:
        st.markdown('<div class="sf-brand"><div class="n">Savanna <span>Fresh</span></div>'
                    '<div class="s">Cold-Chain Monitoring</div></div>', unsafe_allow_html=True)
        page = st.radio("Navigation", PAGES, label_visibility="collapsed")
        st.markdown("---")
        st.caption("FILTERS")
        options = da.filter_options(conn)
        branch = st.selectbox("Branch", ["All"] + options["branches"])
        room = st.selectbox("Storage room", ["All"] + options["rooms"])
        sensor = st.selectbox("Sensor", ["All"] + options["sensors"])
        minutes = st.slider("History window (minutes)", 15, 240, 60, 15)
        auto = st.toggle("Auto-refresh (5 s)", value=True)
        if st.button("Refresh now", width="stretch"):
            st.rerun()
        st.session_state["minutes"] = minutes
        st.markdown("---")
        st.markdown('<div class="sf-sidefoot">Threshold 8 °C · alert after 5 sustained minutes · '
                    'watermark lateness 120 s</div>', unsafe_allow_html=True)

    filters = {
        "branch": None if branch == "All" else branch,
        "room": None if room == "All" else room,
        "sensor": None if sensor == "All" else sensor,
    }
    render = PAGE_RENDERERS[page]

    if auto:
        @st.fragment(run_every=REFRESH_SECONDS)
        def _live():
            # Fragments run in a worker thread: own connection per run.
            live_conn = da.connect()
            try:
                observe(live_conn)
                render_header(live_conn)
                render(live_conn, filters)
            finally:
                live_conn.close()
        _live()
    else:
        observe(conn)
        render_header(conn)
        render(conn, filters)


main()
