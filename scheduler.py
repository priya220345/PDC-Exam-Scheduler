"""Core logic: build events, greedy start, simulated annealing, validation."""
import math, random
import numpy as np
import pandas as pd

COLUMNS = {"courses": ["course_id", "course_name", "instructor_id", "has_lab"],
           "students": ["student_id", "group", "courses"], "rooms": ["room_id", "capacity", "type"],
           "instructors": ["instructor_id", "name"], "time_slots": ["slot_id", "day", "period", "time"]}

def build_problem(data):
    """Turn the tables into a list of events (exams and lab batches)."""
    for name, cols in COLUMNS.items():
        missing = set(cols) - set(data[name].columns)
        if missing or data[name].empty:
            raise ValueError(f"{name}.csv is empty or missing columns: {sorted(missing)}")
        if data[name][cols].isnull().any().any():
            raise ValueError(f"{name}.csv has blank cells")
        if name != "students" and data[name][cols[0]].duplicated().any():
            raise ValueError(f"{name}.csv has duplicate {cols[0]} values")
    if data["students"].student_id.duplicated().any():
        raise ValueError("students.csv has duplicate student_id values")
    courses, rooms = data["courses"], data["rooms"].to_dict("records")
    staff = [str(x) for x in data["instructors"].instructor_id]
    enrolled = {str(c): [] for c in courses.course_id}
    for row in data["students"].itertuples():
        for c in {x.strip() for x in str(row.courses).split(";") if x.strip()}:
            if c not in enrolled:
                raise ValueError(f"Student {row.student_id} has unknown course {c}")
            enrolled[c].append(str(row.student_id))
    lab_caps = [r["capacity"] for r in rooms if r["type"] == "lab"]
    events = []
    def add(course, kind, batch, students, teachers):
        kind_room = "lab" if kind == "Lab" else "exam"
        fits = [r["room_id"] for r in rooms if r["type"] == kind_room and r["capacity"] >= len(students)]
        if not fits:
            raise ValueError(f"No {kind_room} room can hold {course} ({len(students)} students)")
        events.append(dict(course=course, kind=kind, batch=batch, students=students, rooms=fits, staff=teachers))
    for c in courses.itertuples():
        cid, teacher = str(c.course_id), str(c.instructor_id)
        if teacher not in staff:
            raise ValueError(f"Course {cid} has unknown instructor {teacher}")
        group = enrolled[cid]
        if not group:
            continue
        add(cid, "Exam", "-", group, staff)  # any instructor may invigilate
        if str(c.has_lab).lower() == "yes":
            if not lab_caps or max(lab_caps) < 1:
                raise ValueError("A course needs a lab but there is no lab room")
            size = int(max(lab_caps))
            for b in range(0, len(group), size):
                add(cid, "Lab", f"B{b//size+1}", group[b:b+size], [teacher])
    sets = [set(e["students"]) for e in events]
    neighbors = [[j for j in range(len(events)) if j != i and sets[i] & sets[j]] for i in range(len(events))]
    by_student = {}
    for i, e in enumerate(events):
        for s in e["students"]:
            by_student.setdefault(s, []).append(i)
    slots = data["time_slots"].sort_values(["day", "period"]).to_dict("records")
    return dict(events=events, neighbors=neighbors, by_student=list(by_student.values()), slots=slots)

def penalty(problem, plan):
    """Soft constraint penalty (lower is better)."""
    slots, events = problem["slots"], problem["events"]
    total = 0.0
    for mine in problem["by_student"]:
        times = sorted((slots[plan[i][0]]["day"], slots[plan[i][0]]["period"]) for i in mine if plan[i])
        for (d1, p1), (d2, p2) in zip(times, times[1:]):
            if d1 == d2:
                total += 3 if p2 - p1 == 1 else p2 - p1 - 1  # back-to-back, or idle gap
    days = sorted({s["day"] for s in slots})
    exam_days = [slots[a[0]]["day"] for e, a in zip(events, plan) if a and e["kind"] == "Exam"]
    total += 5 * float(np.var([exam_days.count(d) for d in days])) * len(days)
    lab_slots = [a[0] for e, a in zip(events, plan) if a and e["kind"] == "Lab"]
    total += 2 * float(np.var([lab_slots.count(t) for t in range(len(slots))])) * len(slots)
    return total

def random_place(problem, plan, i, used_rooms, used_staff, rng):
    """Pick a random placement for event i that breaks no hard constraint."""
    event = problem["events"][i]
    blocked = {plan[j][0] for j in problem["neighbors"][i] if plan[j]}
    free = [t for t in range(len(problem["slots"])) if t not in blocked]
    rng.shuffle(free)
    for t in free:
        rooms = [r for r in event["rooms"] if (t, r) not in used_rooms]
        staff = [s for s in event["staff"] if (t, s) not in used_staff]
        if rooms and staff:
            return (t, rng.choice(rooms), rng.choice(staff))
    return None

def solve(problem, seed, iterations=1500):
    """One independent search: greedy start followed by simulated annealing."""
    rng = random.Random(seed)
    n = len(problem["events"])
    plan, used_rooms, used_staff = [None] * n, set(), set()

    def put(i, a):
        plan[i] = a
        if a:
            used_rooms.add((a[0], a[1]))
            used_staff.add((a[0], a[2]))

    def take(i):
        a, plan[i] = plan[i], None
        if a:
            used_rooms.discard((a[0], a[1]))
            used_staff.discard((a[0], a[2]))
        return a

    def cost():
        return penalty(problem, plan) + 10000 * plan.count(None)

    for i in sorted(range(n), key=lambda i: (-len(problem["neighbors"][i]), rng.random())):
        put(i, random_place(problem, plan, i, used_rooms, used_staff, rng))
    current = best = cost()
    best_plan, temperature = list(plan), 20.0
    for _ in range(iterations):
        i = rng.randrange(n)
        old = take(i)
        put(i, random_place(problem, plan, i, used_rooms, used_staff, rng))
        new = cost()
        if new <= current or rng.random() < math.exp((current - new) / temperature):
            current = new
            if new < best:
                best, best_plan = new, list(plan)
        else:  # reject: restore the old placement
            take(i)
            put(i, old)
        temperature = max(0.1, temperature * 0.997)
    return dict(seed=seed, cost=best, plan=best_plan, unscheduled=best_plan.count(None),
                penalty=penalty(problem, best_plan))

def to_table(problem, plan):
    rows = []
    for e, a in zip(problem["events"], plan):
        if a:
            s = problem["slots"][a[0]]
            rows.append(dict(day=s["day"], time=s["time"], slot_id=s["slot_id"], course_id=e["course"], type=e["kind"],
                             batch=e["batch"], room_id=a[1], instructor_id=a[2], students=len(e["students"]),
                             student_ids=";".join(e["students"])))
    return pd.DataFrame(rows).sort_values(["day", "time", "room_id"]).reset_index(drop=True)

def validate(table, problem, data):
    """Independent re-check of the finished timetable. Returns violation counts."""
    rooms = data["rooms"].set_index("room_id")
    pairs = table.assign(student=table.student_ids.str.split(";")).explode("student")
    return {
        "Student conflicts": int(pairs.duplicated(["slot_id", "student"]).sum()),
        "Room conflicts": int(table.duplicated(["slot_id", "room_id"]).sum()),
        "Instructor conflicts": int(table.duplicated(["slot_id", "instructor_id"]).sum()),
        "Capacity exceeded": int((table.students.values > rooms.loc[table.room_id, "capacity"].values).sum()),
        "Wrong room type": int(((table.type == "Lab").values != (rooms.loc[table.room_id, "type"] == "lab").values).sum()),
        "Unscheduled sessions": len(problem["events"]) - len(table),
    }
