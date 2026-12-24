"""Creates synthetic university data (same seed gives same data)."""
import os, random
import pandas as pd

SIZES = {  # courses, students, exam rooms, labs, instructors, days
    "small": (8, 60, 4, 2, 6, 4),
    "medium": (16, 200, 6, 3, 10, 5),
    "large": (32, 500, 10, 5, 18, 7),
}
TIMES = ["09:00", "12:00", "15:00"]

def generate(size="medium", seed=42):
    nc, ns, nr, nl, ni, nd = SIZES[size]
    rng = random.Random(seed)
    ids = [f"C{i+1:02d}" for i in range(nc)]
    groups = [ids[i:i+4] for i in range(0, nc, 4)]
    students = []
    for s in range(ns):
        g = s % len(groups)
        taken = list(groups[g])
        if rng.random() < 0.3:  # elective from another group
            taken.append(rng.choice([c for c in ids if c not in taken]))
        students.append((f"S{s+1:03d}", f"G{g+1}", ";".join(taken)))
    caps = [110, 90, 80, 60]
    return {
        "courses": pd.DataFrame([(c, f"Course {c}", f"I{i % ni + 1:02d}", "yes" if i % 2 == 0 else "no")
                                 for i, c in enumerate(ids)], columns=["course_id", "course_name", "instructor_id", "has_lab"]),
        "students": pd.DataFrame(students, columns=["student_id", "group", "courses"]),
        "rooms": pd.DataFrame([(f"R{i+1}", caps[i % 4], "exam") for i in range(nr)] +
                              [(f"LAB{i+1}", 30, "lab") for i in range(nl)], columns=["room_id", "capacity", "type"]),
        "instructors": pd.DataFrame([(f"I{i+1:02d}", f"Instructor {i+1}") for i in range(ni)],
                                    columns=["instructor_id", "name"]),
        "time_slots": pd.DataFrame([(f"T{d*3+p+1:02d}", d + 1, p + 1, t) for d in range(nd) for p, t in enumerate(TIMES)],
                                   columns=["slot_id", "day", "period", "time"]),
    }

if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    for name, df in generate("medium").items():
        df.to_csv(f"data/{name}.csv", index=False)
    print("CSV files written to data/")
