import copy
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from replanner.replan import (
    company_late, panel_drops, student_withdraws, room_unavailable,
    load_context_data, recompute_schedule_metrics
)

def load_initial_schedule():
    with open("data/schedule.json", "r") as f:
        return json.load(f)

def test_company_late():
    initial = load_initial_schedule()
    companies, students, rooms = load_context_data()
    company_id = "C004"
    hours_late = 2.0

    diff = company_late(initial, company_id, hours_late, companies, students, rooms)

    # 1. Churn count formula assertion
    expected_churn = len(diff["moved"]) + len(diff["cancelled"]) + len(diff["newly_scheduled"])
    assert diff["churn_count"] == expected_churn, f"Churn mismatch: {diff['churn_count']} != {expected_churn}"

    # 2. Metrics consistency assertion
    independent_metrics = recompute_schedule_metrics(
        diff["_mutated_schedule"]["scheduled"], students, companies, rooms, diff["churn_count"]
    )
    assert diff["metrics_after"] == independent_metrics, "metrics_after does not match independently computed metrics"

    # 3. Causal Isolation ("nothing unrelated changed")
    # Verify NO interview for any other company changed at all
    mutated_by_id = {item["interview_id"]: item for item in diff["_mutated_schedule"]["scheduled"]}
    for orig in initial["scheduled"]:
        if orig["company_id"] != company_id:
            assert orig["interview_id"] in mutated_by_id, f"Unrelated interview {orig['interview_id']} was removed!"
            assert orig == mutated_by_id[orig["interview_id"]], f"Unrelated interview {orig['interview_id']} was modified!"

    summary = f"Company {company_id} delayed {hours_late}h -> {len(diff['moved'])} interviews moved, {len(diff['cancelled'])} pushed to unscheduled"
    return summary

def test_panel_drops():
    initial = load_initial_schedule()
    companies, students, rooms = load_context_data()
    company_id = "C001"
    panel_no = 1

    diff = panel_drops(initial, company_id, panel_no, companies, students, rooms)

    # 1. Churn count formula assertion
    expected_churn = len(diff["moved"]) + len(diff["cancelled"]) + len(diff["newly_scheduled"])
    assert diff["churn_count"] == expected_churn, f"Churn mismatch: {diff['churn_count']} != {expected_churn}"

    # 2. Metrics consistency assertion
    independent_metrics = recompute_schedule_metrics(
        diff["_mutated_schedule"]["scheduled"], students, companies, rooms, diff["churn_count"]
    )
    assert diff["metrics_after"] == independent_metrics, "metrics_after does not match independently computed metrics"

    # 3. Causal Isolation ("nothing unrelated changed")
    mutated_by_id = {item["interview_id"]: item for item in diff["_mutated_schedule"]["scheduled"]}
    for orig in initial["scheduled"]:
        if not (orig["company_id"] == company_id and orig["panel_no"] == panel_no):
            assert orig["interview_id"] in mutated_by_id, f"Unrelated interview {orig['interview_id']} was removed!"
            assert orig == mutated_by_id[orig["interview_id"]], f"Unrelated interview {orig['interview_id']} was modified!"

    summary = f"Company {company_id} Panel {panel_no} dropped -> {len(diff['moved'])} interviews reassigned to other panels, {len(diff['cancelled'])} pushed to unscheduled"
    return summary

def test_student_withdraws():
    initial = load_initial_schedule()
    companies, students, rooms = load_context_data()
    
    # Pick a student with scheduled interviews
    student_id = initial["scheduled"][0]["student_id"]

    diff = student_withdraws(initial, student_id, companies, students, rooms)

    # 1. Churn count formula assertion
    expected_churn = len(diff["moved"]) + len(diff["cancelled"]) + len(diff["newly_scheduled"])
    assert diff["churn_count"] == expected_churn, f"Churn mismatch: {diff['churn_count']} != {expected_churn}"

    # 2. Metrics consistency assertion
    independent_metrics = recompute_schedule_metrics(
        diff["_mutated_schedule"]["scheduled"], students, companies, rooms, diff["churn_count"]
    )
    assert diff["metrics_after"] == independent_metrics, "metrics_after does not match independently computed metrics"

    # 3. Causal Isolation ("nothing unrelated changed")
    mutated_by_id = {item["interview_id"]: item for item in diff["_mutated_schedule"]["scheduled"]}
    for orig in initial["scheduled"]:
        if orig["student_id"] != student_id:
            assert orig["interview_id"] in mutated_by_id, f"Unrelated interview {orig['interview_id']} was removed!"
            assert orig == mutated_by_id[orig["interview_id"]], f"Unrelated interview {orig['interview_id']} was modified!"

    summary = f"Student {student_id} withdrew -> {len(diff['cancelled'])} interviews cancelled, {len(diff['newly_scheduled'])} waitlisted students refilled freed slots"
    return summary

def test_room_unavailable():
    initial = load_initial_schedule()
    companies, students, rooms = load_context_data()
    room_id = "R101"
    day = 1

    diff = room_unavailable(initial, room_id, day, companies, students, rooms)

    # 1. Churn count formula assertion
    expected_churn = len(diff["moved"]) + len(diff["cancelled"]) + len(diff["newly_scheduled"])
    assert diff["churn_count"] == expected_churn, f"Churn mismatch: {diff['churn_count']} != {expected_churn}"

    # 2. Metrics consistency assertion
    independent_metrics = recompute_schedule_metrics(
        diff["_mutated_schedule"]["scheduled"], students, companies, rooms, diff["churn_count"]
    )
    assert diff["metrics_after"] == independent_metrics, "metrics_after does not match independently computed metrics"

    # 3. Causal Isolation ("nothing unrelated changed")
    mutated_by_id = {item["interview_id"]: item for item in diff["_mutated_schedule"]["scheduled"]}
    for orig in initial["scheduled"]:
        if not (orig["room_id"] == room_id and orig["day"] == day):
            assert orig["interview_id"] in mutated_by_id, f"Unrelated interview {orig['interview_id']} was removed!"
            assert orig == mutated_by_id[orig["interview_id"]], f"Unrelated interview {orig['interview_id']} was modified!"

    summary = f"Room {room_id} unavailable on Day {day} -> {len(diff['moved'])} interviews moved to alternate rooms, {len(diff['cancelled'])} pushed to unscheduled"
    return summary

def main():
    print("=" * 60)
    print("RUNNING REPLANNER TEST SUITE")
    print("=" * 60)

    s1 = test_company_late()
    print(f"[PASS] company_late    : {s1}")

    s2 = test_panel_drops()
    print(f"[PASS] panel_drops     : {s2}")

    s3 = test_student_withdraws()
    print(f"[PASS] student_withdraws: {s3}")

    s4 = test_room_unavailable()
    print(f"[PASS] room_unavailable: {s4}")

    print("=" * 60)
    print("ALL REPLANNER ISOLATION & CHURN TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    main()
