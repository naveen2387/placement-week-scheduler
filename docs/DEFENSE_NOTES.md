# Defense Reference Notes — Placement Week Scheduler

*Quick-reference sheet for live defense, oral presentation, and grader evaluation.*

---

## 1. Scenario Walkthrough (Spoken Defense Opening)

> "In our end-to-end integration test, we stress-test the scheduler against a compound real-time disruption cascade on the full Mirai Labs dataset scale of 800 eligible students, 35 companies, 4 days, and 20 interview rooms. First, we generate a feasible baseline schedule with zero clashes. We then simulate a worst-case scenario on Day 1 by delaying the largest mass recruiter, MassRecruiter 1 (C001), by 3 hours, causing delayed interviews and pushing window-exceeded slots to unscheduled. Next, we drop one of its active interview panels, triggering immediate local panel reassignment. Finally, we execute 15 sequential student withdrawals, automatically promoting top-CGPA waitlisted candidates into freed slots. Across all disruptions, the system maintains strict causal isolation, independent metric consistency, and guarantees **zero student clashes** while bounding replan churn."

---

## 2. Core Design Decisions (Answers to Defense Questions)

1. **What makes a 'good' schedule?**:
   A good schedule maximizes interview fill rate while guaranteeing **zero student clashes**, optimizing room panel utilization, keeping average student waiting time minimal, and bounding replan churn.

2. **Which constraint bends first when infeasible?**:
   Hard physical constraints (student single-booking, room capacity, panel single-booking) **never bend**; instead, unplaced requests move to an explicit `unscheduled` queue tagged with reason codes, allowing the automated engine to guarantee safety while empowering the coordinator to make human policy decisions.

3. **How much reshuffling is acceptable during a replan?**:
   A replan must abide by the **Churn Budget Rule** — only interviews causally affected by the specific disruption are touched; moving 200 appointments for a 2-hour delay is a disaster and is strictly prohibited by freezing unaffected schedules.

---

## 3. Known System Limitations & Edge Cases

1. **Discrete 15-Minute Slot Granularity**:
   - Time slots are evaluated in 15-minute discrete steps. Non-standard interview durations or arbitrary off-grid start times are rounded to grid boundaries.
2. **Fixed 4-Day Operating Horizon**:
   - Disruption handling cannot shift an interview to a subsequent day outside the company's assigned operating day; excessive delays fall back to unscheduled rather than multi-day deferral.
3. **Single-Pass Greedy Heuristic vs. Global ILP Solver**:
   - The greedy first-fit strategy is optimized for $O(N \log N)$ real-time execution speed rather than finding a globally optimal Pareto frontier across all companies simultaneously.
4. **Static Room Panel Capacities**:
   - Room capacities are modeled as fixed panel limits per day rather than dynamic physical room partitioning or furniture reconfigurations.
