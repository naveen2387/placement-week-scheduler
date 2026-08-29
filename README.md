# Placement Week Scheduler (PLACEMINT PRO)

An automated placement season scheduling engine and real-time disruption replanning coordinator dashboard built for engineering college placement cells.

Designed to replace chaotic whiteboard placement scheduling by guaranteeing **zero student clashes**, optimizing room panel utilization, and managing live interview disruptions (delays, panel drops, student withdrawals, room outages) with minimal schedule churn.

---

## ⚡ Key Features

- **Realistic Dataset Generator**: Produces 35 companies (across Priority Tiers 1–3), 800 eligible candidates across 6 branches, and 20 interview rooms.
- **Feasible Scheduler**: Greedy first-fit heuristic prioritizing constraint tightness (Priority Tier, shortlist target, candidate CGPA). Guarantees **zero student double-bookings**, zero room over-allocations, and zero panel clashes.
- **Surgical Replanner under Disruption**:
  1. `company_late`: Shifts non-started interviews later by $N$ hours; moves window-exceeded slots to unscheduled.
  2. `panel_drops`: Reassigns interviews to active panels/open rooms without disturbing unaffected schedules.
  3. `student_withdraws`: Cancels candidate interviews and promotes top-CGPA waitlisted candidates into freed slots.
  4. `room_unavailable`: Reassigns room interviews on that day to alternate available rooms.
- **Coordinator Dashboard (PLACEMINT PRO)**: Real-time dark mode Streamlit command center featuring KPI cards, a visual timetable matrix, a near-miss conflict radar, session audit log, and one-click preset crisis triggers.

---

## 🚀 Quickstart & Setup

### 1. Installation
Clone the repository and install dependencies from `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 2. Generate Dataset
Generate the 35-company, 800-candidate, 20-room placement dataset:
```bash
python generator/generate_data.py
```

### 3. Run Feasible Scheduler
Compute the baseline schedule (outputs `data/schedule.json`):
```bash
python scheduler/schedule.py
```

### 4. Run Test Suites
Execute unit tests for scheduler and replanner:
```bash
python scheduler/test_schedule.py
python replanner/test_replan.py
```

### 5. Run Live Defense Integration Test
Execute the compound multi-disruption integration sequence (3h mass recruiter delay + panel drop + 15 student withdrawals):
```bash
python test_integration.py
```

### 6. Launch Coordinator Dashboard
Start the interactive Streamlit command center:
```bash
python -m streamlit run dashboard/app.py
```

---

## 📋 Known Limitations & Edge Cases

- **Discrete 15-Minute Slot Granularity**: Time slots are evaluated in 15-minute discrete steps. Non-standard interview durations or arbitrary off-grid start times are rounded to grid boundaries.
- **Fixed 4-Day Operating Horizon**: Disruption handling cannot shift an interview to a subsequent day outside the company's assigned operating day; excessive delays fall back to unscheduled rather than multi-day deferral.
- **Single-Pass Greedy Heuristic vs. Global ILP Solver**: The greedy first-fit strategy is optimized for $O(N \log N)$ real-time execution speed rather than finding a globally optimal Pareto frontier across all companies simultaneously.
- **Static Room Panel Capacities**: Room capacities are modeled as fixed panel limits per day rather than dynamic physical room partitioning or furniture reconfigurations.

---

## 🔗 Links

- Hosted dashboard: `<add Streamlit Community Cloud link here>`
- Video walkthrough: `<add Drive link here>`
