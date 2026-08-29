import json
import os
import random

def generate_placement_data(seed=42):
    random.seed(seed)
    os.makedirs("data", exist_ok=True)

    # 1. Generate 20 Rooms (as specified in Mirai Labs Assessment PDF)
    # Rooms across 4 floors (R101-R105, R201-R205, R301-R305, R401-R405)
    rooms = []
    for floor in [1, 2, 3, 4]:
        for idx in range(1, 6):
            r_id = f"R{floor:01d}{idx:02d}"
            cap = random.choice([2, 3, 4, 5])
            rooms.append({
                "room_id": r_id,
                "capacity_panels": cap,
                "available_days": [1, 2, 3, 4]
            })

    with open("data/rooms.json", "w") as f:
        json.dump(rooms, f, indent=2)

    # 2. Generate 35 Companies (as specified in Mirai Labs Assessment PDF)
    # Priority Tier 1 (Mass Recruiters, Days 1-2): 8 companies, 4-8 panels, 30-min interviews, targets 60-120
    # Priority Tier 2 (Core Companies, Days 2-3): 15 companies, 2-5 panels, 45-min interviews, targets 25-50
    # Priority Tier 3 (Niche / Product, Days 3-4): 12 companies, 1-3 panels, 60-min interviews, targets 10-25

    branches_all = ["CSE", "ECE", "ISE", "MECH", "EEE", "CIVIL"]
    companies = []

    # Tier 1 Mass Recruiters (8 companies)
    for i in range(1, 9):
        c_id = f"C{i:03d}"
        day = 1 if i <= 5 else 2
        companies.append({
            "company_id": c_id,
            "name": f"MassRecruiter {i}",
            "day": day,
            "priority_tier": 1,
            "panels": random.choice([4, 5, 6, 8]),
            "interview_duration_min": 30,
            "cgpa_cutoff": round(random.uniform(6.0, 6.8), 1),
            "slot_start": "09:00",
            "slot_end": "17:00",
            "shortlist_target": random.randint(70, 120),
            "branches_preferred": list(branches_all)
        })

    # Tier 2 Core Companies (15 companies)
    for i in range(9, 24):
        c_id = f"C{i:03d}"
        day = 2 if i <= 16 else 3
        companies.append({
            "company_id": c_id,
            "name": f"CoreTech {i-8}",
            "day": day,
            "priority_tier": 2,
            "panels": random.choice([2, 3, 4, 5]),
            "interview_duration_min": 45,
            "cgpa_cutoff": round(random.uniform(7.0, 7.8), 1),
            "slot_start": "09:00",
            "slot_end": "17:00",
            "shortlist_target": random.randint(30, 60),
            "branches_preferred": random.sample(branches_all, random.randint(3, 5))
        })

    # Tier 3 Niche / Product Companies (12 companies)
    for i in range(24, 36):
        c_id = f"C{i:03d}"
        day = 3 if i <= 29 else 4
        companies.append({
            "company_id": c_id,
            "name": f"ProductLab {i-23}",
            "day": day,
            "priority_tier": 3,
            "panels": random.choice([2, 3]),
            "interview_duration_min": 60,
            "cgpa_cutoff": round(random.uniform(8.0, 8.8), 1),
            "slot_start": "09:30",
            "slot_end": "16:30",
            "shortlist_target": random.randint(12, 30),
            "branches_preferred": random.sample(["CSE", "ECE", "ISE"], random.randint(2, 3))
        })

    with open("data/companies.json", "w") as f:
        json.dump(companies, f, indent=2)

    # 3. Generate 800 Eligible Students (as specified in Mirai Labs Assessment PDF)
    students = []
    num_students = 800

    for i in range(1, num_students + 1):
        s_id = f"S{i:04d}"
        name = f"Candidate {i}"
        cgpa = round(random.uniform(6.0, 9.9), 2)
        branch = random.choice(branches_all)

        # Shortlist logic reflecting real placement dynamics:
        # High CGPA students appear on 4-8 company shortlists across tiers.
        # Moderate CGPA students appear on 2-5 company shortlists.
        shortlisted_by = []
        for comp in companies:
            if cgpa >= comp["cgpa_cutoff"] and branch in comp["branches_preferred"]:
                # Tier 1 mass recruiters shortlist broadly
                if comp["priority_tier"] == 1:
                    prob = 0.55 if cgpa >= 7.0 else 0.40
                elif comp["priority_tier"] == 2:
                    prob = 0.35 if cgpa >= 7.8 else 0.20
                else:
                    prob = 0.45 if cgpa >= 8.5 else 0.10

                if random.random() < prob:
                    shortlisted_by.append(comp["company_id"])

        students.append({
            "student_id": s_id,
            "name": name,
            "cgpa": cgpa,
            "branch": branch,
            "shortlisted_by": shortlisted_by
        })

    with open("data/students.json", "w") as f:
        json.dump(students, f, indent=2)

    total_shortlist_pairs = sum(len(s["shortlisted_by"]) for s in students)
    print(f"[SUCCESS] Generated exact Mirai Labs dataset:")
    print(f"  - Companies : {len(companies)} (Tiers 1-3)")
    print(f"  - Students  : {len(students)} eligible candidates")
    print(f"  - Rooms     : {len(rooms)} interview rooms")
    print(f"  - Shortlists: {total_shortlist_pairs} total (company, student) pair requests")

if __name__ == "__main__":
    generate_placement_data()
