# Placement Week Scheduler — System Decisions & Specification

This document defines the formal rules, metrics formulas, constraint hierarchy, error code mappings, and defense decision rationale for the Mirai Labs Placement Week Scheduling System.

---

## 1. Constraint Priority Rules (Hard Constraints)

All scheduled interviews MUST strictly satisfy the following hard constraints without exception:

1. **Student Single-Booking (No Student Clash)**:
   - A student can be scheduled for at most one interview at any given minute across all companies and rooms.
   - If Student $S$ has an interview $[T_1, T_2)$ on Day $D$, no other interview for $S$ may overlap with $[T_1, T_2)$.

2. **Room Capacity Bounds (No Room Double-Booking)**:
   - A room $R$ has a maximum panel capacity $C_R = \text{capacity\_panels}$.
   - At any minute $t$ on Day $D$, the total number of simultaneous interviews conducted in room $R$ across all companies must not exceed $C_R$.

3. **Company Panel Single-Booking (No Panel Clash)**:
   - A company $C$ operates $P_C = \text{panels}$ interview panels indexed $1 \dots P_C$.
   - Each panel $p \in [1, P_C]$ of company $C$ can host at most one interview at any given minute.

4. **Time Window & Operating Bounds**:
   - An interview for company $C$ on Day $D = C.\text{day}$ with duration $M = C.\text{interview\_duration\_min}$ starting at $T_{\text{start}}$ and ending at $T_{\text{end}} = T_{\text{start}} + M$ must satisfy:
     $$C.\text{slot\_start} \le T_{\text{start}} < T_{\text{end}} \le C.\text{slot\_end}$$
   - The assigned room $R$ must have $D \in R.\text{available\_days}$.

---

## 2. Answers to Mirai Labs Defense Questions (PDF Page 2)

### Question 1: What does a 'good' schedule mean?
A **'good' schedule** is one that maximizes candidate interview volume (**Fill Rate**) while guaranteeing **Zero Student Clashes** ($0$), optimizing **Room Utilization**, and minimizing **Average Student Waiting Time** and **Replan Churn**.
We report 6 quantitative metrics:
1. `fill_rate_overall`
2. `fill_rate_by_company`
3. `fill_rate_by_day`
4. `student_clash_count` (Must be 0)
5. `room_utilization`
6. `avg_student_waiting_time_min`

### Question 2: When the schedule is infeasible, which constraint bends first — and who should decide that?
- **Hard Constraints NEVER Bend**: Student single-booking, room capacity, and panel single-booking are non-negotiable. Bending a student clash creates physical impossibilities (a student in 2 rooms at once).
- **What Bends**: Instead of bending hard constraints or dropping requests silently, the system moves unplaced pairs to an explicit `unscheduled` list tagged with transparent reason codes (`room_capacity_exhausted`, `time_conflict_with_higher_priority_interview`, `outside_company_window`).
- **Who Decides**: The **system enforces automated zero-clash safety**, while presenting the categorized `unscheduled` queue to the **Placement Coordinator**, empowering the human coordinator to make informed policy decisions (e.g. extending company slot hours or opening extra rooms).

### Question 3: How much reshuffling is acceptable during a replan?
- Moving 200 appointments to fix a 2-hour delay is technically valid and practically a disaster.
- **The Churn Budget Rule**: A replan may **only touch interviews causally affected** by the specific disruption.
- `replan_churn` is measured strictly as:
  $$\text{replan\_churn} = \text{len(moved)} + \text{len(cancelled)} + \text{len(newly\_scheduled)}$$
- Unaffected interviews remain 100% frozen in place.

---

## 3. Greedy Scheduling Ordering & Strategy

To maximize fill rate while maintaining zero clashes, companies and students are processed in order of constraint tightness:

### A. Company Processing Order
1. **Primary Sort Key**: `priority_tier` ascending (1 = Mass Recruiter, 2 = Core, 3 = Niche). Mass recruiters have largest candidate pools and tightest volume constraints, so they are scheduled first.
2. **Secondary Sort Key**: `shortlist_target` descending. Companies shortlisting more students are scheduled earlier within the same tier.
3. **Tertiary Sort Key**: `company_id` ascending (tie-breaker).

### B. Student Processing Order (Within Company)
1. **Primary Sort Key**: `cgpa` descending. High-performing students are prioritized for first-fit placement.
2. **Secondary Sort Key**: `student_id` ascending (tie-breaker).

---

## 4. Unscheduled Reason Classification

When a (Company, Student) pair cannot be scheduled, it is appended to `unscheduled` with one of the following exact reason codes:

1. `"outside_company_window"`
2. `"time_conflict_with_higher_priority_interview"`
3. `"room_capacity_exhausted"`
4. `"company_delay_exceeded_window"`
5. `"panel_dropped_no_capacity"`
6. `"no_alternate_room"`
