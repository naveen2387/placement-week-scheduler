import copy
import json
import os
import random
import sys
from typing import Dict, List, Any

from generator.generate_data import generate_placement_data
from scheduler.schedule import PlacementScheduler, time_to_minutes, is_overlapping
from replanner.replan import (
    company_late, panel_drops, student_withdraws,
    load_context_data, recompute_schedule_metrics
)

def run_integration_test():
    # Set seed for reproducible simulation
    random.seed(42)

    # 1. Dataset Generation / Loading
    if not (os.path.exists("data/companies.json") and os.path.exists("data/students.json") and os.path.exists("data/rooms.json")):
        generate_placement_data(seed=42)

    companies, students, rooms = load_context_data()

    # 2. Run Feasible Scheduler & Assert Zero Initial Clashes
    scheduler = PlacementScheduler("data/companies.json", "data/students.json", "data/rooms.json")
    scheduler.run()
    initial_output = scheduler.save_output("data/schedule.json")
    
    assert initial_output["metrics"]["student_clash_count"] == 0, "Initial schedule has student clashes!"

    current_schedule = copy.deepcopy(initial_output)

    # Track cumulative statistics across disruption sequence
    total_moved = 0
    total_newly_unscheduled = 0
    total_newly_scheduled = 0
    total_cancelled = 0
    session_churn = 0

    # 3. Identify biggest Day-1 Mass Recruiter (priority_tier == 1 with highest shortlist_target)
    tier1_companies = [c for c in companies if c["priority_tier"] == 1]
    top_mass_recruiter = max(tier1_companies, key=lambda c: (c["shortlist_target"], -int(c["company_id"][1:])))
    comp_id = top_mass_recruiter["company_id"]

    # 4. Disruption Step 1: Company Late (3 Hours)
    diff1 = company_late(current_schedule, comp_id, hours_late=3.0, companies_data=companies, students_data=students, rooms_data=rooms)
    current_schedule = diff1["_mutated_schedule"]
    total_moved += len(diff1["moved"])
    total_cancelled += len(diff1["cancelled"])
    total_newly_unscheduled += len(diff1["newly_unscheduled"])
    total_newly_scheduled += len(diff1["newly_scheduled"])
    session_churn += diff1["churn_count"]

    # 5. Disruption Step 2: Panel Drop (Panel 1 of the mass recruiter)
    panel_to_drop = 1
    diff2 = panel_drops(current_schedule, comp_id, panel_no=panel_to_drop, companies_data=companies, students_data=students, rooms_data=rooms)
    current_schedule = diff2["_mutated_schedule"]
    total_moved += len(diff2["moved"])
    total_cancelled += len(diff2["cancelled"])
    total_newly_unscheduled += len(diff2["newly_unscheduled"])
    total_newly_scheduled += len(diff2["newly_scheduled"])
    session_churn += diff2["churn_count"]

    # 6. Disruption Step 3: Sequential 15 Student Withdrawals
    # Find 15 distinct students who currently have at least 1 interview
    scheduled_students = sorted(list(set(item["student_id"] for item in current_schedule["scheduled"])))
    assert len(scheduled_students) >= 15, "Fewer than 15 active students available for withdrawal!"
    
    withdraw_sample = random.sample(scheduled_students, 15)

    last_diff = None
    for stud_id in withdraw_sample:
        diff_stud = student_withdraws(current_schedule, stud_id, companies_data=companies, students_data=students, rooms_data=rooms)
        current_schedule = diff_stud["_mutated_schedule"]
        total_moved += len(diff_stud["moved"])
        total_cancelled += len(diff_stud["cancelled"])
        total_newly_unscheduled += len(diff_stud["newly_unscheduled"])
        total_newly_scheduled += len(diff_stud["newly_scheduled"])
        session_churn += diff_stud["churn_count"]
        last_diff = diff_stud

    # 7. Recompute Metrics independently from final schedule state
    final_metrics_independent = recompute_schedule_metrics(
        current_schedule["scheduled"], students, companies, rooms, session_churn
    )

    assert last_diff is not None
    # Verify fill rates, clash count, utilization, and replan_churn
    assert final_metrics_independent["fill_rate_overall"] == last_diff["metrics_after"]["fill_rate_overall"], \
        f"Fill rate mismatch: {final_metrics_independent['fill_rate_overall']} vs {last_diff['metrics_after']['fill_rate_overall']}"
    assert final_metrics_independent["student_clash_count"] == last_diff["metrics_after"]["student_clash_count"], \
        f"Clash count mismatch: {final_metrics_independent['student_clash_count']} vs {last_diff['metrics_after']['student_clash_count']}"

    # 8. Assert zero student clashes on final schedule
    assert final_metrics_independent["student_clash_count"] == 0, \
        f"Final schedule has {final_metrics_independent['student_clash_count']} student clashes!"

    # 9. Print Spoken-Word Defense Summary
    print("=" * 70)
    print("DEFENSE REHEARSAL & INTEGRATION TEST SUMMARY")
    print("=" * 70)
    print(f"Target Mass Recruiter Company  : {top_mass_recruiter['name']} ({comp_id})")
    print(f"Total Disruptions Simulated    : 1 Company Delay (3h) + 1 Panel Drop + 15 Student Withdrawals")
    print("-" * 70)
    print(f"Total Interviews Moved        : {total_moved}")
    print(f"Total Newly Unscheduled       : {total_newly_unscheduled}")
    print(f"Total Waitlist Promotions      : {total_newly_scheduled}")
    print(f"Total Session Replan Churn    : {session_churn}")
    print("-" * 70)
    print("FINAL RECOMPUTED METRICS BLOCK:")
    print(json.dumps(final_metrics_independent, indent=2))
    print("=" * 70)
    print("[SUCCESS] All integration test assertions passed with ZERO clashes!")

if __name__ == "__main__":
    run_integration_test()
