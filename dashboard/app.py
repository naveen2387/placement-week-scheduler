import copy
import datetime
import json
import os
import sys
import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from scheduler.schedule import time_to_minutes, minutes_to_time, is_overlapping
from replanner.replan import (
    company_late, panel_drops, student_withdraws, room_unavailable,
    load_context_data, recompute_schedule_metrics
)

# Set Page Config
st.set_page_config(
    page_title="PLACEMINT PRO — Placement Command Center",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------------------------------------------------------------
# SENIOR FRONTEND DESIGN SYSTEM & CUSTOM CSS OVERRIDES
# -----------------------------------------------------------------------------
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Main App Background */
    .stApp {
        background-color: #0B0F19;
        color: #F1F5F9;
    }

    /* HIDE / BLEND STREAMLIT TOP HEADER BAR */
    header[data-testid="stHeader"], [data-testid="stHeader"] {
        background-color: #0B0F19 !important;
        height: 0px !important;
    }

    /* BLOCK CONTAINER PADDING FIX */
    .block-container {
        padding-top: 2.8rem !important;
        padding-bottom: 3rem !important;
        max-width: 98% !important;
    }

    /* SIDEBAR OVERRIDES — Dark Theme Unification */
    section[data-testid="stSidebar"] {
        background-color: #0E131F !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
    }

    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] label {
        color: #F1F5F9 !important;
    }

    /* Sidebar Container Card */
    .sidebar-card {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 10px;
        padding: 14px 16px;
        margin-bottom: 18px;
    }
    
    .sidebar-card-title {
        color: #F8FAFC;
        font-weight: 700;
        font-size: 0.95rem;
        margin-bottom: 4px;
    }
    
    .sidebar-card-desc {
        color: #94A3B8;
        font-size: 0.8rem;
        line-height: 1.35;
    }

    /* EXPANDER HEADER OVERRIDES — Fix Invisible White Header Bug */
    div[data-testid="stExpander"] {
        background: linear-gradient(135deg, rgba(22, 29, 42, 0.85) 0%, rgba(15, 21, 31, 0.95) 100%) !important;
        border: 1px solid rgba(99, 102, 241, 0.3) !important;
        border-radius: 10px !important;
        margin-bottom: 16px !important;
    }

    div[data-testid="stExpander"] summary {
        background-color: #161D2A !important;
        border-radius: 8px !important;
        padding: 10px 14px !important;
    }

    div[data-testid="stExpander"] summary:hover {
        background-color: #1E293B !important;
    }

    div[data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] p,
    div[data-testid="stExpander"] summary span,
    div[data-testid="stExpander"] summary div,
    div[data-testid="stExpander"] summary svg {
        color: #F8FAFC !important;
        fill: #F8FAFC !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
    }

    /* HIGH-CONTRAST TAB NAVIGATION OVERRIDES */
    button[data-baseweb="tab"] {
        color: #94A3B8 !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        padding: 10px 18px !important;
        border-radius: 6px 6px 0 0 !important;
        transition: color 0.15s ease !important;
    }

    button[data-baseweb="tab"]:hover {
        color: #F8FAFC !important;
    }

    button[aria-selected="true"] {
        color: #F8FAFC !important;
        border-bottom: 3px solid #6366F1 !important;
        background: rgba(99, 102, 241, 0.12) !important;
    }

    div[data-baseweb="tab-border"] {
        background-color: rgba(255, 255, 255, 0.1) !important;
    }

    /* BUTTON STYLING OVERRIDES */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #4F46E5 0%, #3B82F6 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 10px 18px !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        box-shadow: 0 4px 14px rgba(79, 70, 229, 0.4) !important;
        transition: all 0.2s ease !important;
    }

    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(79, 70, 229, 0.6) !important;
    }

    div.stButton > button[kind="secondary"] {
        background: rgba(255, 255, 255, 0.05) !important;
        color: #E2E8F0 !important;
        border: 1px solid rgba(255, 255, 255, 0.15) !important;
        border-radius: 8px !important;
        padding: 8px 14px !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        transition: all 0.2s ease !important;
    }

    div.stButton > button[kind="secondary"]:hover {
        background: rgba(255, 255, 255, 0.1) !important;
        border-color: rgba(99, 102, 241, 0.5) !important;
        color: #FFFFFF !important;
    }

    /* Slider Accent Override */
    div[data-baseweb="slider"] [role="slider"] {
        background-color: #6366F1 !important;
        border-color: #6366F1 !important;
    }

    div[data-baseweb="slider"] div[style*="background-color"] {
        background-color: #4F46E5 !important;
    }

    /* Radio Button Accent */
    div[role="radiogroup"] label div[data-aria-checked="true"] {
        background-color: #6366F1 !important;
    }

    /* Glassmorphism KPI Card System */
    .glass-kpi {
        background: linear-gradient(135deg, rgba(22, 29, 42, 0.85) 0%, rgba(15, 21, 31, 0.95) 100%);
        backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        transition: border-color 0.2s ease;
    }
    
    .glass-kpi:hover {
        border-color: rgba(99, 102, 241, 0.35);
    }

    .kpi-label {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94A3B8;
        margin-bottom: 6px;
    }

    .kpi-value {
        font-size: 2.1rem;
        font-weight: 800;
        line-height: 1.1;
    }

    .kpi-sub {
        font-size: 0.8rem;
        color: #64748B;
        margin-top: 4px;
    }

    .text-emerald { color: #10B981; }
    .text-sky { color: #38BDF8; }
    .text-indigo { color: #818CF8; }
    .text-amber { color: #F59E0B; }
    .text-rose { color: #F43F5E; }

    /* Operational Status Badge */
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.3);
        color: #34D399;
        padding: 6px 14px;
        border-radius: 9999px;
        font-size: 0.82rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        white-space: nowrap;
    }

    .status-dot {
        width: 8px;
        height: 8px;
        background-color: #10B981;
        border-radius: 50%;
        box-shadow: 0 0 10px #10B981;
    }

    /* Notification Tag Pills */
    .pill-tag {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 0.82rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        margin: 3px;
        transition: transform 0.15s ease;
    }

    .student-pill {
        background: rgba(99, 102, 241, 0.15);
        border: 1px solid rgba(99, 102, 241, 0.35);
        color: #818CF8;
    }

    .company-pill {
        background: rgba(14, 165, 233, 0.15);
        border: 1px solid rgba(14, 165, 233, 0.35);
        color: #38BDF8;
    }

    /* Hero Diff Banner */
    .diff-hero-card {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.85) 0%, rgba(15, 23, 42, 0.95) 100%);
        border: 1px solid rgba(99, 102, 241, 0.35);
        border-left: 6px solid #6366F1;
        padding: 18px 22px;
        border-radius: 10px;
        margin-bottom: 22px;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
    }

    /* Audit Log Item */
    .audit-item {
        background: rgba(15, 23, 42, 0.6);
        border-left: 3px solid #38BDF8;
        padding: 10px 14px;
        border-radius: 6px;
        margin-bottom: 8px;
        font-size: 0.85rem;
    }
    </style>
""", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# DATA LOAD & SESSION STATE MANAGEMENT
# -----------------------------------------------------------------------------
def load_initial_data():
    with open("data/schedule.json", "r") as f:
        schedule = json.load(f)
    companies, students, rooms = load_context_data()
    return schedule, companies, students, rooms

if "schedule" not in st.session_state:
    sched, comps, studs, rms = load_initial_data()
    st.session_state.schedule = sched
    st.session_state.companies = comps
    st.session_state.students = studs
    st.session_state.rooms = rms
    st.session_state.cumulative_churn = 0
    st.session_state.last_diff = None
    st.session_state.audit_log = []

def reset_dashboard():
    sched, comps, studs, rms = load_initial_data()
    st.session_state.schedule = sched
    st.session_state.companies = comps
    st.session_state.students = studs
    st.session_state.rooms = rms
    st.session_state.cumulative_churn = 0
    st.session_state.last_diff = None
    st.session_state.audit_log = []
    st.rerun()

schedule = st.session_state.schedule
companies = st.session_state.companies
students = st.session_state.students
rooms = st.session_state.rooms

company_map = {c["company_id"]: c for c in companies}
student_map = {s["student_id"]: s for s in students}
room_map = {r["room_id"]: r for r in rooms}

live_metrics = recompute_schedule_metrics(
    schedule["scheduled"], students, companies, rooms, st.session_state.cumulative_churn
)

def log_audit_action(action_name: str, details: str, churn: int):
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    st.session_state.audit_log.insert(0, {
        "time": timestamp,
        "action": action_name,
        "details": details,
        "churn": churn
    })

# -----------------------------------------------------------------------------
# TOP NAVBAR HEADER
# -----------------------------------------------------------------------------
nav_col1, nav_col2 = st.columns([3, 2])

with nav_col1:
    st.markdown("""
        <div style="display: flex; align-items: center; gap: 14px; padding-top: 4px;">
            <div style="background: linear-gradient(135deg, #4F46E5, #3B82F6); padding: 10px 16px; border-radius: 12px; font-size: 1.35rem; font-weight: 800; color: white; box-shadow: 0 4px 14px rgba(79, 70, 229, 0.4); white-space: nowrap;">
                ⚡ PLACEMINT PRO
            </div>
            <div>
                <h1 style="margin: 0; font-size: 1.5rem; font-weight: 800; color: #F8FAFC; line-height: 1.35; white-space: nowrap;">Placement Command Center</h1>
                <div style="color: #94A3B8; font-size: 0.85rem; line-height: 1.3; margin-top: 2px;">Real-Time Feasible Scheduler & Surgical Disruption Engine</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with nav_col2:
    status_col, reset_col = st.columns([1.8, 1])
    with status_col:
        st.markdown("""
            <div style="text-align: right; padding-top: 10px;">
                <div class="status-pill">
                    <div class="status-dot"></div>
                    SYSTEM OPERATIONAL
                </div>
            </div>
        """, unsafe_allow_html=True)
    with reset_col:
        st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
        if st.button("🔄 Reset Baseline", type="secondary", use_container_width=True):
            reset_dashboard()

st.markdown("<div style='margin-bottom: 22px;'></div>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# TOP METRICS KPI BAR
# -----------------------------------------------------------------------------
kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)

with kpi_col1:
    fill_pct = live_metrics['fill_rate_overall'] * 100
    st.markdown(f"""
        <div class="glass-kpi">
            <div class="kpi-label">Fill Rate (Overall)</div>
            <div class="kpi-value text-sky">{fill_pct:.1f}%</div>
            <div class="kpi-sub">{len(schedule['scheduled'])} scheduled / {len(schedule['scheduled'])+len(schedule['unscheduled'])} total pairs</div>
        </div>
    """, unsafe_allow_html=True)

with kpi_col2:
    clashes = live_metrics["student_clash_count"]
    clash_class = "text-emerald" if clashes == 0 else "text-rose"
    clash_sub = "Zero Student Clashes Guaranteed" if clashes == 0 else f"CRITICAL: {clashes} Active Conflicts!"
    st.markdown(f"""
        <div class="glass-kpi">
            <div class="kpi-label">Student Clash Count</div>
            <div class="kpi-value {clash_class}">{clashes}</div>
            <div class="kpi-sub">{clash_sub}</div>
        </div>
    """, unsafe_allow_html=True)

with kpi_col3:
    util_pct = live_metrics['room_utilization'] * 100
    st.markdown(f"""
        <div class="glass-kpi">
            <div class="kpi-label">Room Utilization</div>
            <div class="kpi-value text-indigo">{util_pct:.1f}%</div>
            <div class="kpi-sub">{len(rooms)} Active Interview Rooms</div>
        </div>
    """, unsafe_allow_html=True)

with kpi_col4:
    churn = st.session_state.cumulative_churn
    st.markdown(f"""
        <div class="glass-kpi">
            <div class="kpi-label">Replan Churn (Session)</div>
            <div class="kpi-value text-amber">{churn}</div>
            <div class="kpi-sub">Bounded Churn Operations</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='margin-bottom: 25px;'></div>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# SIDEBAR / SURGICAL DISRUPTION CONTROL CENTER & PRESET TRIGGERS
# -----------------------------------------------------------------------------
st.sidebar.markdown("""
    <div class="sidebar-card">
        <div class="sidebar-card-title">🛠️ Disruption Control Engine</div>
        <div class="sidebar-card-desc">Surgical replanning triggers bounded by strict Churn Budget rules.</div>
    </div>
""", unsafe_allow_html=True)

# CRISIS PRESET QUICK-TRIGGERS
with st.sidebar.expander("🚨 Preset Crisis Quick-Triggers", expanded=True):
    st.caption("One-click live defense scenario simulations:")
    
    tier1_companies = [c for c in companies if c["priority_tier"] == 1]
    top_mass_recruiter = max(tier1_companies, key=lambda c: c["shortlist_target"])
    c1_id = top_mass_recruiter["company_id"]

    if st.button(f"⚡ 1. Mass Recruiter 3h Delay ({c1_id})", use_container_width=True):
        diff = company_late(st.session_state.schedule, c1_id, 3.0, companies, students, rooms)
        st.session_state.schedule = diff["_mutated_schedule"]
        st.session_state.cumulative_churn += diff["churn_count"]
        st.session_state.last_diff = diff
        log_audit_action("Company Delay", f"{c1_id} delayed by 3.0 hours", diff["churn_count"])
        st.toast(f"🚨 {c1_id} delayed 3h! {len(diff['moved'])} moved, {len(diff['cancelled'])} unscheduled.", icon="✅")
        st.rerun()

    if st.button(f"⚡ 2. Drop Panel 1 of {c1_id}", use_container_width=True):
        diff = panel_drops(st.session_state.schedule, c1_id, 1, companies, students, rooms)
        st.session_state.schedule = diff["_mutated_schedule"]
        st.session_state.cumulative_churn += diff["churn_count"]
        st.session_state.last_diff = diff
        log_audit_action("Panel Drop", f"{c1_id} Panel 1 dropped", diff["churn_count"])
        st.toast(f"❌ Panel 1 of {c1_id} dropped! {len(diff['moved'])} reassigned.", icon="✅")
        st.rerun()

    if st.button("⚡ 3. Top Candidate Offer Withdrawal", use_container_width=True):
        active_studs = sorted(list(set(item["student_id"] for item in schedule["scheduled"])))
        if active_studs:
            top_stud = active_studs[0]
            diff = student_withdraws(st.session_state.schedule, top_stud, companies, students, rooms)
            st.session_state.schedule = diff["_mutated_schedule"]
            st.session_state.cumulative_churn += diff["churn_count"]
            st.session_state.last_diff = diff
            log_audit_action("Student Withdraw", f"{top_stud} withdrew", diff["churn_count"])
            st.toast(f"🎓 {top_stud} withdrew! {len(diff['newly_scheduled'])} waitlist candidates refilled.", icon="✅")
            st.rerun()

    if st.button("⚡ 4. Room R101 Power Outage (Day 1)", use_container_width=True):
        diff = room_unavailable(st.session_state.schedule, "R101", 1, companies, students, rooms)
        st.session_state.schedule = diff["_mutated_schedule"]
        st.session_state.cumulative_churn += diff["churn_count"]
        st.session_state.last_diff = diff
        log_audit_action("Room Outage", "R101 Day 1 outage", diff["churn_count"])
        st.toast(f"🚪 R101 Day 1 outage! {len(diff['moved'])} interviews moved to alternate rooms.", icon="✅")
        st.rerun()

st.sidebar.divider()

disruption_type = st.sidebar.radio(
    "Select Action Mode:",
    ["🕒 Company Delay", "❌ Panel Drop", "🚫 Student Withdraw", "🚪 Room Outage"]
)

st.sidebar.divider()

if "Company Delay" in disruption_type:
    st.sidebar.markdown("### 🕒 Company Delay Trigger")
    comp_ids = [c["company_id"] for c in companies]
    selected_comp = st.sidebar.selectbox("Target Company", comp_ids, format_func=lambda cid: f"{cid} — {company_map[cid]['name']}")
    hours_late = st.sidebar.slider("Delay Duration (Hours)", min_value=0.5, max_value=5.0, value=2.0, step=0.5)

    affected_cnt = sum(1 for item in schedule["scheduled"] if item["company_id"] == selected_comp)
    st.sidebar.caption(f"🔍 **Pre-Flight Estimate**: ~{affected_cnt} interviews affected")

    if st.sidebar.button("Apply Delay Shift", type="primary", use_container_width=True):
        diff = company_late(st.session_state.schedule, selected_comp, hours_late, companies, students, rooms)
        st.session_state.schedule = diff["_mutated_schedule"]
        st.session_state.cumulative_churn += diff["churn_count"]
        st.session_state.last_diff = diff
        log_audit_action("Company Delay", f"{selected_comp} delayed {hours_late}h", diff["churn_count"])
        st.toast(f"🕒 Company {selected_comp} delayed {hours_late}h cleanly!", icon="✅")
        st.rerun()

elif "Panel Drop" in disruption_type:
    st.sidebar.markdown("### ❌ Panel Drop Trigger")
    comp_ids = [c["company_id"] for c in companies]
    selected_comp = st.sidebar.selectbox("Target Company", comp_ids, format_func=lambda cid: f"{cid} — {company_map[cid]['name']}")
    comp_obj = company_map[selected_comp]
    panel_no = st.sidebar.selectbox("Panel Number", list(range(1, comp_obj["panels"] + 1)))

    affected_cnt = sum(1 for item in schedule["scheduled"] if item["company_id"] == selected_comp and item["panel_no"] == panel_no)
    st.sidebar.caption(f"🔍 **Pre-Flight Estimate**: ~{affected_cnt} interviews affected on Panel {panel_no}")

    if st.sidebar.button("Drop Panel", type="primary", use_container_width=True):
        diff = panel_drops(st.session_state.schedule, selected_comp, panel_no, companies, students, rooms)
        st.session_state.schedule = diff["_mutated_schedule"]
        st.session_state.cumulative_churn += diff["churn_count"]
        st.session_state.last_diff = diff
        log_audit_action("Panel Drop", f"{selected_comp} Panel {panel_no} dropped", diff["churn_count"])
        st.toast(f"❌ Panel {panel_no} of {selected_comp} dropped!", icon="✅")
        st.rerun()

elif "Student Withdraw" in disruption_type:
    st.sidebar.markdown("### 🚫 Student Withdrawal Trigger")
    active_students = sorted(list(set(item["student_id"] for item in schedule["scheduled"])))
    selected_student = st.sidebar.selectbox(
        "Target Student",
        active_students if active_students else ["None"],
        format_func=lambda sid: f"{sid} ({student_map[sid]['name']} — CGPA {student_map[sid]['cgpa']})" if sid != "None" else "None"
    )

    if selected_student != "None":
        affected_cnt = sum(1 for item in schedule["scheduled"] if item["student_id"] == selected_student)
        st.sidebar.caption(f"🔍 **Pre-Flight Estimate**: ~{affected_cnt} scheduled interviews for {selected_student}")

    if st.sidebar.button("Withdraw Student", type="primary", use_container_width=True):
        if selected_student != "None":
            diff = student_withdraws(st.session_state.schedule, selected_student, companies, students, rooms)
            st.session_state.schedule = diff["_mutated_schedule"]
            st.session_state.cumulative_churn += diff["churn_count"]
            st.session_state.last_diff = diff
            log_audit_action("Student Withdraw", f"{selected_student} withdrew", diff["churn_count"])
            st.toast(f"🎓 Student {selected_student} withdrawn!", icon="✅")
            st.rerun()

elif "Room Outage" in disruption_type:
    st.sidebar.markdown("### 🚪 Room Outage Trigger")
    room_ids = [r["room_id"] for r in rooms]
    selected_room = st.sidebar.selectbox("Target Room", room_ids)
    selected_day = st.sidebar.selectbox("Outage Day", [1, 2, 3, 4])

    affected_cnt = sum(1 for item in schedule["scheduled"] if item["room_id"] == selected_room and item["day"] == selected_day)
    st.sidebar.caption(f"🔍 **Pre-Flight Estimate**: ~{affected_cnt} interviews in {selected_room} on Day {selected_day}")

    if st.sidebar.button("Mark Room Unavailable", type="primary", use_container_width=True):
        diff = room_unavailable(st.session_state.schedule, selected_room, selected_day, companies, students, rooms)
        st.session_state.schedule = diff["_mutated_schedule"]
        st.session_state.cumulative_churn += diff["churn_count"]
        st.session_state.last_diff = diff
        log_audit_action("Room Outage", f"{selected_room} Day {selected_day} outage", diff["churn_count"])
        st.toast(f"🚪 Room {selected_room} marked unavailable on Day {selected_day}!", icon="✅")
        st.rerun()

# -----------------------------------------------------------------------------
# HERO DIFF ACTION RESULT DISPLAY & NOTIFICATION TAG PILLS
# -----------------------------------------------------------------------------
if st.session_state.last_diff is not None:
    diff = st.session_state.last_diff
    m_cnt = len(diff["moved"])
    c_cnt = len(diff["cancelled"])
    u_cnt = len(diff["newly_unscheduled"])
    s_cnt = len(diff["newly_scheduled"])
    n_studs = len(diff["people_to_notify"]["students"])
    n_comps = len(diff["people_to_notify"]["companies"])

    st.markdown(f"""
        <div class="diff-hero-card">
            <div style="font-size: 1.15rem; font-weight: 800; color: #F8FAFC; margin-bottom: 6px; display: flex; align-items: center; gap: 10px;">
                <span>⚡ Disruption Action Result:</span>
                <span style="background: rgba(99, 102, 241, 0.2); border: 1px solid rgba(99, 102, 241, 0.4); color: #818CF8; padding: 2px 10px; border-radius: 6px; font-size: 0.9rem; font-family: 'JetBrains Mono', monospace;">{diff['disruption']['type'].upper()}</span>
            </div>
            <div style="color: #CBD5E1; font-size: 0.95rem; line-height: 1.5;">
                <b>{m_cnt}</b> interviews moved &nbsp;•&nbsp; 
                <b>{c_cnt}</b> cancelled &nbsp;•&nbsp; 
                <b>{u_cnt}</b> newly unscheduled &nbsp;•&nbsp; 
                <b>{s_cnt}</b> waitlist promotions &nbsp;•&nbsp; 
                <b style="color: #F59E0B;">{diff['churn_count']}</b> churn ops
            </div>
        </div>
    """, unsafe_allow_html=True)

    d_tab1, d_tab2, d_tab3, d_tab4, d_tab5 = st.tabs([
        f"Moved ({m_cnt})", f"Cancelled ({c_cnt})", f"Newly Unscheduled ({u_cnt})", f"Waitlist Refills ({s_cnt})", f"People to Notify ({n_studs + n_comps})"
    ])

    with d_tab1:
        if moved_items := diff["moved"]:
            rows = []
            for item in moved_items:
                b = item["before"]
                a = item["after"]
                rows.append({
                    "Interview ID": item["interview_id"],
                    "Company": f"{b['company_id']} ({company_map[b['company_id']]['name']})",
                    "Student": f"{b['student_id']} ({student_map[b['student_id']]['name']})",
                    "Original Slot": f"{b['room_id']} P{b['panel_no']} ({b['start_time']}-{b['end_time']})",
                    "Reassigned Slot": f"{a['room_id']} P{a['panel_no']} ({a['start_time']}-{a['end_time']})"
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        else:
            st.info("No interviews were required to move.")

    with d_tab2:
        if cancelled_items := diff["cancelled"]:
            st.dataframe(pd.DataFrame({"Cancelled Interview ID": cancelled_items}), use_container_width=True)
        else:
            st.info("No interviews cancelled.")

    with d_tab3:
        if unsched_items := diff["newly_unscheduled"]:
            st.dataframe(pd.DataFrame(unsched_items), use_container_width=True)
        else:
            st.info("No interviews pushed to unscheduled.")

    with d_tab4:
        if new_sched_items := diff["newly_scheduled"]:
            st.dataframe(pd.DataFrame(new_sched_items), use_container_width=True)
        else:
            st.info("No waitlisted candidates promoted.")

    with d_tab5:
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            st.markdown(f"#### 🎓 Students to Notify ({n_studs})")
            if s_list := diff["people_to_notify"]["students"]:
                pills_html = "".join([f'<span class="pill-tag student-pill">{sid}</span>' for sid in s_list])
                st.markdown(f'<div style="margin-top: 8px;">{pills_html}</div>', unsafe_allow_html=True)
            else:
                st.info("No students require notification.")

        with p_col2:
            st.markdown(f"#### 🏢 Companies to Notify ({n_comps})")
            if c_list := diff["people_to_notify"]["companies"]:
                pills_html = "".join([f'<span class="pill-tag company-pill">{cid}</span>' for cid in c_list])
                st.markdown(f'<div style="margin-top: 8px;">{pills_html}</div>', unsafe_allow_html=True)
            else:
                st.info("No companies require notification.")

    st.markdown("<div style='margin-bottom: 25px;'></div>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# MAIN APP TABS: TIMETABLE, INSPECTOR, RADAR, AUDIT LOG
# -----------------------------------------------------------------------------
tab_matrix, tab_inspector, tab_radar, tab_audit = st.tabs([
    "🗓️ Visual Timetable Grid", "📋 Live Schedule Inspector", "⚠️ Near-Miss Conflict Radar", "📜 Session Audit Trail"
])

# -----------------------------------------------------------------------------
# TAB 1: VISUAL TIMETABLE MATRIX (CALENDAR GRID VIEW)
# -----------------------------------------------------------------------------
with tab_matrix:
    st.subheader("Visual Placement Timetable Matrix")
    st.caption("Real-time visual schedule calendar mapping Time Slots vs. Rooms")

    matrix_day = st.selectbox("Select Day to View", [1, 2, 3, 4], index=0, key="matrix_day_select")
    day_interviews = [item for item in schedule["scheduled"] if item["day"] == matrix_day]

    time_slots = [minutes_to_time(m) for m in range(8 * 60 + 30, 17 * 60 + 30, 30)]
    room_ids = sorted([r["room_id"] for r in rooms if matrix_day in r["available_days"]])

    matrix_data = {r: ["—"] * len(time_slots) for r in room_ids}

    for item in day_interviews:
        r_id = item["room_id"]
        if r_id in matrix_data:
            st_min = time_to_minutes(item["start_time"])
            et_min = time_to_minutes(item["end_time"])

            chip_text = f"{item['company_id']}: {item['student_id']} (P{item['panel_no']})"

            for idx, slot_str in enumerate(time_slots):
                slot_m = time_to_minutes(slot_str)
                if st_min <= slot_m < et_min:
                    if matrix_data[r_id][idx] == "—":
                        matrix_data[r_id][idx] = chip_text
                    else:
                        matrix_data[r_id][idx] += " | " + chip_text

    df_matrix = pd.DataFrame(matrix_data, index=time_slots)
    st.dataframe(df_matrix, use_container_width=True, height=500)

# -----------------------------------------------------------------------------
# TAB 2: LIVE SCHEDULE INSPECTOR TABLE
# -----------------------------------------------------------------------------
with tab_inspector:
    st.subheader("Schedule Record Search & Inspector")

    f_col1, f_col2, f_col3, f_col4 = st.columns(4)
    with f_col1:
        f_day = st.selectbox("Day Filter", ["All", 1, 2, 3, 4], key="insp_day")
    with f_col2:
        f_comp = st.selectbox("Company Filter", ["All"] + sorted(list(set(item["company_id"] for item in schedule["scheduled"]))), key="insp_comp")
    with f_col3:
        f_room = st.selectbox("Room Filter", ["All"] + sorted(list(set(item["room_id"] for item in schedule["scheduled"]))), key="insp_room")
    with f_col4:
        f_search = st.text_input("Search Student ID", "", key="insp_search")

    filtered = schedule["scheduled"]
    if f_day != "All":
        filtered = [item for item in filtered if item["day"] == int(f_day)]
    if f_comp != "All":
        filtered = [item for item in filtered if item["company_id"] == f_comp]
    if f_room != "All":
        filtered = [item for item in filtered if item["room_id"] == f_room]
    if f_search.strip():
        filtered = [item for item in filtered if f_search.strip().lower() in item["student_id"].lower()]

    rows = []
    for item in filtered:
        c_obj = company_map[item["company_id"]]
        s_obj = student_map[item["student_id"]]
        rows.append({
            "Interview ID": item["interview_id"],
            "Day": item["day"],
            "Company": f"{c_obj['name']} ({item['company_id']})",
            "Priority Tier": f"Tier {c_obj['priority_tier']}",
            "Student": f"{s_obj['name']} ({item['student_id']})",
            "CGPA": s_obj["cgpa"],
            "Branch": s_obj["branch"],
            "Room": item["room_id"],
            "Panel": f"Panel {item['panel_no']}",
            "Time Window": f"{item['start_time']} - {item['end_time']}"
        })

    df_insp = pd.DataFrame(rows)
    if not df_insp.empty:
        st.dataframe(df_insp, use_container_width=True, height=450)
        st.caption(f"Showing {len(df_insp)} of {len(schedule['scheduled'])} total scheduled records.")
    else:
        st.info("No schedule records match the current filter selection.")

# -----------------------------------------------------------------------------
# TAB 3: NEAR-MISS CONFLICT RADAR
# -----------------------------------------------------------------------------
with tab_radar:
    st.subheader("Near-Miss Conflict Radar")
    st.caption("Identifies students scheduled for consecutive interviews within 30 minutes on the same day.")

    near_misses = []
    by_stud_day = {}
    for item in schedule["scheduled"]:
        key = (item["student_id"], item["day"])
        st_min = time_to_minutes(item["start_time"])
        et_min = time_to_minutes(item["end_time"])
        by_stud_day.setdefault(key, []).append({
            "interview_id": item["interview_id"],
            "company_id": item["company_id"],
            "room_id": item["room_id"],
            "st_min": st_min,
            "et_min": et_min,
            "start_time": item["start_time"],
            "end_time": item["end_time"]
        })

    for (stud_id, day), items in by_stud_day.items():
        if len(items) > 1:
            sorted_items = sorted(items, key=lambda x: x["st_min"])
            for i in range(len(sorted_items) - 1):
                it1 = sorted_items[i]
                it2 = sorted_items[i + 1]
                gap = it2["st_min"] - it1["et_min"]
                if 0 <= gap <= 30:
                    s_obj = student_map[stud_id]
                    severity = "CRITICAL" if gap == 0 else "WARNING"
                    near_misses.append({
                        "Risk Level": severity,
                        "Student": f"{s_obj['name']} ({stud_id})",
                        "CGPA": s_obj["cgpa"],
                        "Day": day,
                        "First Interview": f"{company_map[it1['company_id']]['name']} ({it1['room_id']}) {it1['start_time']}-{it1['end_time']}",
                        "Second Interview": f"{company_map[it2['company_id']]['name']} ({it2['room_id']}) {it2['start_time']}-{it2['end_time']}",
                        "Transition Gap": f"{gap} mins"
                    })

    if near_misses:
        st.warning(f"Detected {len(near_misses)} near-miss transition buffers under 30 minutes.")
        df_nm = pd.DataFrame(near_misses)
        st.dataframe(df_nm, use_container_width=True)
    else:
        st.success("No near-miss transition buffers detected across current schedule.")

# -----------------------------------------------------------------------------
# TAB 4: LIVE SESSION AUDIT TRAIL
# -----------------------------------------------------------------------------
with tab_audit:
    st.subheader("Live Session Audit Trail")
    st.caption("Timestamped history of all disruption replan triggers executed during this session.")

    if st.session_state.audit_log:
        for entry in st.session_state.audit_log:
            st.markdown(f"""
                <div class="audit-item">
                    <span style="color: #64748B; font-family: monospace;">[{entry['time']}]</span> &nbsp;
                    <strong style="color: #818CF8;">{entry['action']}</strong> — {entry['details']} &nbsp;
                    <span style="color: #F59E0B;">(Churn: {entry['churn']} ops)</span>
                </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No disruption actions have been executed in this session yet.")
