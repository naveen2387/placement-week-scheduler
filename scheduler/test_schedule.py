import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from scheduler.schedule import PlacementScheduler, time_to_minutes, is_overlapping

def load_schedule_and_metadata():
    if not os.path.exists("data/schedule.json"):
        scheduler = PlacementScheduler("data/companies.json", "data/students.json", "data/rooms.json")
        scheduler.run()
        scheduler.save_output("data/schedule.json")
        
    with open("data/schedule.json", "r") as f:
        schedule_data = json.load(f)
    with open("data/rooms.json", "r") as f:
        rooms_data = json.load(f)
    with open("data/companies.json", "r") as f:
        companies_data = json.load(f)
        
    return schedule_data, rooms_data, companies_data

def test_zero_student_double_bookings():
    schedule_data, _, _ = load_schedule_and_metadata()
    scheduled = schedule_data["scheduled"]
    
    # Group by (student_id, day)
    by_student_day = {}
    for item in scheduled:
        key = (item["student_id"], item["day"])
        st = time_to_minutes(item["start_time"])
        et = time_to_minutes(item["end_time"])
        by_student_day.setdefault(key, []).append((st, et, item["interview_id"]))
        
    clashes = []
    for (student_id, day), intervals in by_student_day.items():
        for i in range(len(intervals)):
            for j in range(i + 1, len(intervals)):
                st1, et1, id1 = intervals[i]
                st2, et2, id2 = intervals[j]
                if is_overlapping(st1, et1, st2, et2):
                    clashes.append(f"Student {student_id} on Day {day}: {id1} ({st1}-{et1}) overlaps with {id2} ({st2}-{et2})")
                    
    assert len(clashes) == 0, f"Found student double-bookings:\n" + "\n".join(clashes)

def test_zero_room_double_bookings():
    schedule_data, rooms_data, _ = load_schedule_and_metadata()
    scheduled = schedule_data["scheduled"]
    room_capacity_map = {r["room_id"]: r["capacity_panels"] for r in rooms_data}
    
    # Group by (room_id, day)
    by_room_day = {}
    for item in scheduled:
        key = (item["room_id"], item["day"])
        st = time_to_minutes(item["start_time"])
        et = time_to_minutes(item["end_time"])
        by_room_day.setdefault(key, []).append((st, et))
        
    room_violations = []
    for (room_id, day), intervals in by_room_day.items():
        capacity = room_capacity_map[room_id]
        # Check every minute
        min_start = min(st for st, et in intervals)
        max_end = max(et for st, et in intervals)
        for t in range(min_start, max_end):
            simultaneous = sum(1 for st, et in intervals if st <= t < et)
            if simultaneous > capacity:
                room_violations.append(
                    f"Room {room_id} on Day {day} at minute {t}: {simultaneous} interviews exceeds panel capacity {capacity}"
                )
                
    assert len(room_violations) == 0, f"Found room over-bookings:\n" + "\n".join(room_violations)

def test_zero_panel_double_bookings():
    schedule_data, _, _ = load_schedule_and_metadata()
    scheduled = schedule_data["scheduled"]
    
    # Group by (company_id, panel_no, day)
    by_company_panel_day = {}
    for item in scheduled:
        key = (item["company_id"], item["panel_no"], item["day"])
        st = time_to_minutes(item["start_time"])
        et = time_to_minutes(item["end_time"])
        by_company_panel_day.setdefault(key, []).append((st, et, item["interview_id"]))
        
    panel_clashes = []
    for (company_id, panel_no, day), intervals in by_company_panel_day.items():
        for i in range(len(intervals)):
            for j in range(i + 1, len(intervals)):
                st1, et1, id1 = intervals[i]
                st2, et2, id2 = intervals[j]
                if is_overlapping(st1, et1, st2, et2):
                    panel_clashes.append(
                        f"Company {company_id} Panel {panel_no} on Day {day}: {id1} ({st1}-{et1}) overlaps with {id2} ({st2}-{et2})"
                    )
                    
    assert len(panel_clashes) == 0, f"Found panel double-bookings:\n" + "\n".join(panel_clashes)

def test_company_window_and_room_availability():
    schedule_data, rooms_data, companies_data = load_schedule_and_metadata()
    scheduled = schedule_data["scheduled"]
    company_map = {c["company_id"]: c for c in companies_data}
    room_map = {r["room_id"]: r for r in rooms_data}
    
    violations = []
    for item in scheduled:
        comp = company_map[item["company_id"]]
        room = room_map[item["room_id"]]
        st = time_to_minutes(item["start_time"])
        et = time_to_minutes(item["end_time"])
        slot_st = time_to_minutes(comp["slot_start"])
        slot_et = time_to_minutes(comp["slot_end"])
        
        if item["day"] != comp["day"]:
            violations.append(f"Interview {item['interview_id']} scheduled on day {item['day']}, but company operates on day {comp['day']}")
        if item["day"] not in room["available_days"]:
            violations.append(f"Interview {item['interview_id']} scheduled in room {item['room_id']} on day {item['day']} which is not in room available_days")
        if st < slot_st or et > slot_et:
            violations.append(f"Interview {item['interview_id']} ({item['start_time']}-{item['end_time']}) outside company window ({comp['slot_start']}-{comp['slot_end']})")
            
    assert len(violations) == 0, f"Found window/room availability violations:\n" + "\n".join(violations)

def main():
    print("Running test suite for Placement Scheduler...")
    test_zero_student_double_bookings()
    print("[PASS] Zero student double-bookings.")
    test_zero_room_double_bookings()
    print("[PASS] Zero room double-bookings.")
    test_zero_panel_double_bookings()
    print("[PASS] Zero panel double-bookings.")
    test_company_window_and_room_availability()
    print("[PASS] All company window & room availability constraints satisfied.")
    
    schedule_data, _, _ = load_schedule_and_metadata()
    print("\nMETRICS BLOCK FROM REAL DATASET:")
    print(json.dumps(schedule_data["metrics"], indent=2))

if __name__ == "__main__":
    main()
