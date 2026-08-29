import copy
import json
import os
import sys
from typing import Dict, List, Tuple, Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from scheduler.schedule import time_to_minutes, minutes_to_time, is_overlapping

def load_context_data():
    with open("data/companies.json", "r") as f:
        companies = json.load(f)
    with open("data/students.json", "r") as f:
        students = json.load(f)
    with open("data/rooms.json", "r") as f:
        rooms = json.load(f)
    return companies, students, rooms

def recompute_schedule_metrics(scheduled: List[Dict[str, Any]], students: List[Dict[str, Any]], companies: List[Dict[str, Any]], rooms: List[Dict[str, Any]], churn_count: int) -> Dict[str, Any]:
    total_pair_requests = sum(len(s.get("shortlisted_by", [])) for s in students)
    scheduled_cnt = len(scheduled)
    fill_rate_overall = round(scheduled_cnt / total_pair_requests, 4) if total_pair_requests > 0 else 0.0

    fill_rate_by_company = {}
    for comp in companies:
        c_id = comp["company_id"]
        shortlisted_cnt = sum(1 for s in students if c_id in s.get("shortlisted_by", []))
        sched_c_cnt = sum(1 for item in scheduled if item["company_id"] == c_id)
        rate = round(sched_c_cnt / shortlisted_cnt, 4) if shortlisted_cnt > 0 else 0.0
        fill_rate_by_company[c_id] = rate

    fill_rate_by_day = {}
    for d in [1, 2, 3, 4]:
        sched_d_cnt = sum(1 for item in scheduled if item["day"] == d)
        rate = round(sched_d_cnt / scheduled_cnt, 4) if scheduled_cnt > 0 else 0.0
        fill_rate_by_day[str(d)] = rate

    # Student clash count
    student_clash_count = 0
    stud_day_interviews: Dict[Tuple[str, int], List[Tuple[int, int]]] = {}
    for item in scheduled:
        key = (item["student_id"], item["day"])
        st = time_to_minutes(item["start_time"])
        et = time_to_minutes(item["end_time"])
        stud_day_interviews.setdefault(key, []).append((st, et))

    for key, intervals in stud_day_interviews.items():
        for i in range(len(intervals)):
            for j in range(i + 1, len(intervals)):
                if is_overlapping(intervals[i][0], intervals[i][1], intervals[j][0], intervals[j][1]):
                    student_clash_count += 1

    # Average student waiting time (gap between consecutive interviews on same day)
    total_waiting_mins = 0
    total_gaps_cnt = 0
    for key, intervals in stud_day_interviews.items():
        if len(intervals) > 1:
            sorted_intervals = sorted(intervals, key=lambda x: x[0])
            for k in range(len(sorted_intervals) - 1):
                gap = sorted_intervals[k+1][0] - sorted_intervals[k][1]
                if gap > 0:
                    total_waiting_mins += gap
                    total_gaps_cnt += 1

    avg_student_waiting_time_min = round(total_waiting_mins / total_gaps_cnt, 2) if total_gaps_cnt > 0 else 0.0

    total_scheduled_minutes = sum(
        time_to_minutes(item["end_time"]) - time_to_minutes(item["start_time"])
        for item in scheduled
    )
    total_room_capacity_minutes = sum(
        r["capacity_panels"] * 8 * 60
        for r in rooms
        for _ in r["available_days"]
    )
    room_utilization = round(total_scheduled_minutes / total_room_capacity_minutes, 4) if total_room_capacity_minutes > 0 else 0.0

    return {
        "fill_rate_overall": fill_rate_overall,
        "fill_rate_by_company": fill_rate_by_company,
        "fill_rate_by_day": fill_rate_by_day,
        "student_clash_count": student_clash_count,
        "room_utilization": room_utilization,
        "avg_student_waiting_time_min": avg_student_waiting_time_min,
        "replan_churn": churn_count
    }

def company_late(
    schedule: Dict[str, Any],
    company_id: str,
    hours_late: float,
    companies_data: List[Dict[str, Any]] = None,
    students_data: List[Dict[str, Any]] = None,
    rooms_data: List[Dict[str, Any]] = None
) -> Dict[str, Any]:
    if companies_data is None or students_data is None or rooms_data is None:
        companies_data, students_data, rooms_data = load_context_data()

    sched_copy = copy.deepcopy(schedule)
    company = next(c for c in companies_data if c["company_id"] == company_id)
    slot_end_min = time_to_minutes(company["slot_end"])
    delay_min = int(hours_late * 60)
    day = company["day"]

    moved = []
    cancelled = []
    newly_unscheduled = []
    affected_students = set()

    scheduled_list = sched_copy["scheduled"]
    new_scheduled_list = []

    # Other non-affected interviews for fast clash checking
    other_interviews = [item for item in scheduled_list if item["company_id"] != company_id]
    comp_interviews = [item for item in scheduled_list if item["company_id"] == company_id]

    for item in comp_interviews:
        affected_students.add(item["student_id"])
        before = copy.deepcopy(item)
        st_min = time_to_minutes(item["start_time"]) + delay_min
        et_min = time_to_minutes(item["end_time"]) + delay_min

        # Check if shifted time causes a student clash with another scheduled interview
        student_clash = any(
            other["student_id"] == item["student_id"] and other["day"] == day and
            is_overlapping(st_min, et_min, time_to_minutes(other["start_time"]), time_to_minutes(other["end_time"]))
            for other in other_interviews
        )

        if et_min > slot_end_min or student_clash:
            cancelled.append(item["interview_id"])
            reason = "company_delay_exceeded_window" if et_min > slot_end_min else "time_conflict_with_higher_priority_interview"
            newly_unscheduled.append({
                "company_id": company_id,
                "student_id": item["student_id"],
                "reason": reason
            })
        else:
            item["start_time"] = minutes_to_time(st_min)
            item["end_time"] = minutes_to_time(et_min)
            after = copy.deepcopy(item)
            moved.append({
                "interview_id": item["interview_id"],
                "before": before,
                "after": after
            })
            new_scheduled_list.append(item)

    sched_copy["scheduled"] = other_interviews + new_scheduled_list
    sched_copy["unscheduled"].extend(newly_unscheduled)

    newly_scheduled = []
    churn_count = len(moved) + len(cancelled) + len(newly_scheduled)
    metrics_after = recompute_schedule_metrics(sched_copy["scheduled"], students_data, companies_data, rooms_data, churn_count)

    return {
        "disruption": {"type": "company_late", "params": {"company_id": company_id, "hours_late": hours_late}},
        "moved": moved,
        "cancelled": cancelled,
        "newly_unscheduled": newly_unscheduled,
        "newly_scheduled": newly_scheduled,
        "people_to_notify": {
            "students": sorted(list(affected_students)),
            "companies": [company_id]
        },
        "churn_count": churn_count,
        "metrics_after": metrics_after,
        "_mutated_schedule": sched_copy
    }

def panel_drops(
    schedule: Dict[str, Any],
    company_id: str,
    panel_no: int,
    companies_data: List[Dict[str, Any]] = None,
    students_data: List[Dict[str, Any]] = None,
    rooms_data: List[Dict[str, Any]] = None
) -> Dict[str, Any]:
    if companies_data is None or students_data is None or rooms_data is None:
        companies_data, students_data, rooms_data = load_context_data()

    sched_copy = copy.deepcopy(schedule)
    company = next(c for c in companies_data if c["company_id"] == company_id)
    day = company["day"]
    duration = company["interview_duration_min"]
    slot_start_min = time_to_minutes(company["slot_start"])
    slot_end_min = time_to_minutes(company["slot_end"])
    total_panels = company["panels"]
    active_panels = [p for p in range(1, total_panels + 1) if p != panel_no]

    moved = []
    cancelled = []
    newly_unscheduled = []
    affected_students = set()

    scheduled_list = sched_copy["scheduled"]
    unaffected = []
    to_reassign = []

    for item in scheduled_list:
        if item["company_id"] == company_id and item["panel_no"] == panel_no:
            to_reassign.append(item)
            affected_students.add(item["student_id"])
        else:
            unaffected.append(item)

    current_scheduled = list(unaffected)
    eligible_rooms = [r for r in rooms_data if day in r["available_days"]]

    for item in to_reassign:
        before = copy.deepcopy(item)
        stud_id = item["student_id"]
        reassigned = False

        possible_starts = list(range(slot_start_min, slot_end_min - duration + 1, 15))

        for s_start in possible_starts:
            s_end = s_start + duration

            # Student free check
            stud_free = not any(
                it["student_id"] == stud_id and it["day"] == day and
                is_overlapping(s_start, s_end, time_to_minutes(it["start_time"]), time_to_minutes(it["end_time"]))
                for it in current_scheduled
            )
            if not stud_free:
                continue

            for r in eligible_rooms:
                r_id = r["room_id"]
                cap = r["capacity_panels"]

                # Room capacity check
                simultaneous = sum(
                    1 for it in current_scheduled
                    if it["room_id"] == r_id and it["day"] == day and
                    is_overlapping(s_start, s_end, time_to_minutes(it["start_time"]), time_to_minutes(it["end_time"]))
                )
                if simultaneous >= cap:
                    continue

                for p_alt in active_panels:
                    panel_busy = any(
                        it["company_id"] == company_id and it["panel_no"] == p_alt and it["day"] == day and
                        is_overlapping(s_start, s_end, time_to_minutes(it["start_time"]), time_to_minutes(it["end_time"]))
                        for it in current_scheduled
                    )
                    if not panel_busy:
                        item["panel_no"] = p_alt
                        item["room_id"] = r_id
                        item["start_time"] = minutes_to_time(s_start)
                        item["end_time"] = minutes_to_time(s_end)
                        after = copy.deepcopy(item)

                        current_scheduled.append(item)
                        moved.append({
                            "interview_id": item["interview_id"],
                            "before": before,
                            "after": after
                        })
                        reassigned = True
                        break
                if reassigned:
                    break
            if reassigned:
                break

        if not reassigned:
            cancelled.append(item["interview_id"])
            newly_unscheduled.append({
                "company_id": company_id,
                "student_id": stud_id,
                "reason": "panel_dropped_no_capacity"
            })

    sched_copy["scheduled"] = current_scheduled
    sched_copy["unscheduled"].extend(newly_unscheduled)

    newly_scheduled = []
    churn_count = len(moved) + len(cancelled) + len(newly_scheduled)
    metrics_after = recompute_schedule_metrics(sched_copy["scheduled"], students_data, companies_data, rooms_data, churn_count)

    return {
        "disruption": {"type": "panel_drops", "params": {"company_id": company_id, "panel_no": panel_no}},
        "moved": moved,
        "cancelled": cancelled,
        "newly_unscheduled": newly_unscheduled,
        "newly_scheduled": newly_scheduled,
        "people_to_notify": {
            "students": sorted(list(affected_students)),
            "companies": [company_id]
        },
        "churn_count": churn_count,
        "metrics_after": metrics_after,
        "_mutated_schedule": sched_copy
    }

def student_withdraws(
    schedule: Dict[str, Any],
    student_id: str,
    companies_data: List[Dict[str, Any]] = None,
    students_data: List[Dict[str, Any]] = None,
    rooms_data: List[Dict[str, Any]] = None
) -> Dict[str, Any]:
    if companies_data is None or students_data is None or rooms_data is None:
        companies_data, students_data, rooms_data = load_context_data()

    sched_copy = copy.deepcopy(schedule)
    student_map = {s["student_id"]: s for s in students_data}

    freed_interviews = []
    retained_scheduled = []

    for item in sched_copy["scheduled"]:
        if item["student_id"] == student_id:
            freed_interviews.append(item)
        else:
            retained_scheduled.append(item)

    cancelled = [item["interview_id"] for item in freed_interviews]
    moved = []
    newly_unscheduled = []
    newly_scheduled = []
    affected_companies = set()
    notified_students = set([student_id])

    current_scheduled = list(retained_scheduled)
    current_unscheduled = list(sched_copy["unscheduled"])

    for freed in freed_interviews:
        comp_id = freed["company_id"]
        affected_companies.add(comp_id)
        day = freed["day"]
        s_start = time_to_minutes(freed["start_time"])
        s_end = time_to_minutes(freed["end_time"])

        waitlisted = [u for u in current_unscheduled if u["company_id"] == comp_id]
        waitlisted_sorted = sorted(
            waitlisted,
            key=lambda u: (-student_map.get(u["student_id"], {}).get("cgpa", 0.0), u["student_id"])
        )

        for wait_item in waitlisted_sorted:
            w_stud_id = wait_item["student_id"]

            # Strict check: student W must be free from ANY overlapping interviews on day
            w_free = not any(
                it["student_id"] == w_stud_id and it["day"] == day and
                is_overlapping(s_start, s_end, time_to_minutes(it["start_time"]), time_to_minutes(it["end_time"]))
                for it in current_scheduled
            )

            if w_free:
                new_interview = {
                    "interview_id": f"INT-{comp_id}-{w_stud_id}-REFILL",
                    "company_id": comp_id,
                    "student_id": w_stud_id,
                    "room_id": freed["room_id"],
                    "panel_no": freed["panel_no"],
                    "day": day,
                    "start_time": freed["start_time"],
                    "end_time": freed["end_time"]
                }
                current_scheduled.append(new_interview)
                newly_scheduled.append(new_interview)
                current_unscheduled.remove(wait_item)
                notified_students.add(w_stud_id)
                break

    sched_copy["scheduled"] = current_scheduled
    sched_copy["unscheduled"] = current_unscheduled

    churn_count = len(moved) + len(cancelled) + len(newly_scheduled)
    metrics_after = recompute_schedule_metrics(sched_copy["scheduled"], students_data, companies_data, rooms_data, churn_count)

    return {
        "disruption": {"type": "student_withdraws", "params": {"student_id": student_id}},
        "moved": moved,
        "cancelled": cancelled,
        "newly_unscheduled": newly_unscheduled,
        "newly_scheduled": newly_scheduled,
        "people_to_notify": {
            "students": sorted(list(notified_students)),
            "companies": sorted(list(affected_companies))
        },
        "churn_count": churn_count,
        "metrics_after": metrics_after,
        "_mutated_schedule": sched_copy
    }

def room_unavailable(
    schedule: Dict[str, Any],
    room_id: str,
    day: int,
    companies_data: List[Dict[str, Any]] = None,
    students_data: List[Dict[str, Any]] = None,
    rooms_data: List[Dict[str, Any]] = None
) -> Dict[str, Any]:
    if companies_data is None or students_data is None or rooms_data is None:
        companies_data, students_data, rooms_data = load_context_data()

    sched_copy = copy.deepcopy(schedule)
    alternate_rooms = [r for r in rooms_data if r["room_id"] != room_id and day in r["available_days"]]

    moved = []
    cancelled = []
    newly_unscheduled = []
    affected_students = set()
    affected_companies = set()

    scheduled_list = sched_copy["scheduled"]
    unaffected = []
    to_reassign = []

    for item in scheduled_list:
        if item["room_id"] == room_id and item["day"] == day:
            to_reassign.append(item)
            affected_students.add(item["student_id"])
            affected_companies.add(item["company_id"])
        else:
            unaffected.append(item)

    current_scheduled = list(unaffected)

    for item in to_reassign:
        before = copy.deepcopy(item)
        st_min = time_to_minutes(item["start_time"])
        et_min = time_to_minutes(item["end_time"])

        reassigned_room = None
        for r in alternate_rooms:
            r_id = r["room_id"]
            cap = r["capacity_panels"]
            simultaneous = sum(
                1 for it in current_scheduled
                if it["room_id"] == r_id and it["day"] == day and
                is_overlapping(st_min, et_min, time_to_minutes(it["start_time"]), time_to_minutes(it["end_time"]))
            )
            if simultaneous < cap:
                reassigned_room = r_id
                break

        if reassigned_room:
            item["room_id"] = reassigned_room
            after = copy.deepcopy(item)
            current_scheduled.append(item)
            moved.append({
                "interview_id": item["interview_id"],
                "before": before,
                "after": after
            })
        else:
            cancelled.append(item["interview_id"])
            newly_unscheduled.append({
                "company_id": item["company_id"],
                "student_id": item["student_id"],
                "reason": "no_alternate_room"
            })

    sched_copy["scheduled"] = current_scheduled
    sched_copy["unscheduled"].extend(newly_unscheduled)

    newly_scheduled = []
    churn_count = len(moved) + len(cancelled) + len(newly_scheduled)
    metrics_after = recompute_schedule_metrics(sched_copy["scheduled"], students_data, companies_data, rooms_data, churn_count)

    return {
        "disruption": {"type": "room_unavailable", "params": {"room_id": room_id, "day": day}},
        "moved": moved,
        "cancelled": cancelled,
        "newly_unscheduled": newly_unscheduled,
        "newly_scheduled": newly_scheduled,
        "people_to_notify": {
            "students": sorted(list(affected_students)),
            "companies": sorted(list(affected_companies))
        },
        "churn_count": churn_count,
        "metrics_after": metrics_after,
        "_mutated_schedule": sched_copy
    }
