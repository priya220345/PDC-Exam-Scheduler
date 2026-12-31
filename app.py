"""PDC Project: main app file. Run with:  streamlit run app.py

This file only handles the screen. The scheduling logic is in scheduler.py,
and sequential/parallel execution is in parallel_solver.py.
"""
import os

import pandas as pd
import streamlit as st

from benchmark import compare
from data_generator import SIZES, generate
from parallel_solver import run
from scheduler import COLUMNS, build_problem, to_table, validate


def sidebar():
    """Settings chosen by the user."""
    side = st.sidebar
    side.header("Settings")
    size = side.selectbox("Sample dataset", list(SIZES), index=1, format_func=str.title)
    workers = side.selectbox("Parallel workers", [1, 2, 4, 8, 10, 12, 14, 16], index=2,
                             help="Number of processes working at the same time.")
    tasks = side.slider("Independent searches", 4, 32, 8,
                        help="Each search starts with a different random seed. The best one wins.")
    steps = side.slider("Annealing steps per search", 200, 5000, 1500, 100,
                        help="More steps usually give a better timetable but take longer.")
    cores = os.cpu_count() or 1
    side.caption(f"This computer has {cores} CPU core(s).")
    if workers > cores:
        side.warning("More workers than cores may not make it faster.")
    if workers > tasks:
        side.warning(f"Only {tasks} workers can be busy. Increase independent searches to use all {workers}.")
    return size, workers, tasks, steps


def input_tab(size):
    """Start with sample data; an uploaded CSV replaces the matching table."""
    data = generate(size)
    st.write("Sample data is loaded. Upload a CSV to replace any table. "
             "Room type must be `lab` or `exam`; a student's courses are separated by `;`.")
    for name in COLUMNS:
        with st.expander(f"{name}.csv"):
            file = st.file_uploader(f"Upload {name}.csv", type="csv", key=name)
            if file:
                try:
                    data[name] = pd.read_csv(file)
                    st.success("Using your uploaded file.")
                except Exception as error:
                    st.error(f"Could not read this file, so sample data is used: {error}")
            st.dataframe(data[name], hide_index=True, height=220)
            st.download_button("Download this table", data[name].to_csv(index=False),
                               f"{name}.csv", "text/csv", key=f"download_{name}")
    return data


def overview_tab(data, problem):
    st.write("This project makes a timetable for exams and labs, and compares "
             "sequential and parallel execution.")
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Courses", len(data["courses"]))
    col2.metric("Students", len(data["students"]))
    col3.metric("Rooms and labs", len(data["rooms"]))
    col4.metric("Instructors", len(data["instructors"]))
    col5.metric("Sessions to schedule", len(problem["events"]))

    st.subheader("Steps")
    st.markdown("1. Choose the settings in the sidebar.\n"
                "2. Go to the Generate tab and run the scheduler.\n"
                "3. Check the Validation and Final results tabs.\n"
                "4. Go to the Performance tab to compare the speed.")
    st.subheader("Rules")
    st.write("**Hard rules:** no student, room or instructor clashes, room capacity is not exceeded, "
             "and labs are held in lab rooms.")
    st.write("**Soft goals:** fewer back-to-back sessions and gaps, and an even spread of sessions.")


def generate_tab(problem, workers, tasks, steps):
    st.write("Both buttons run the same searches. Parallel shares them between processes.")
    left, right = st.columns(2)
    mode = None
    if left.button("Run sequential", key="sequential"):
        mode = 0  # 0 means one process, one search after another
    if right.button(f"Run parallel ({workers} workers)", type="primary", key="parallel"):
        mode = workers

    if mode is not None:
        try:
            with st.spinner("Searching for the best timetable..."):
                best, seconds = run(problem, mode, tasks, steps)
            label = "Sequential" if mode == 0 else f"Parallel, {mode} workers"
            # session_state remembers the result when the page reruns
            st.session_state.best = best
            st.session_state.run_info = (label, seconds)
        except Exception as error:
            st.error(f"The run failed: {error}")

    if "best" in st.session_state:
        label, seconds = st.session_state.run_info
        first, second, third = st.columns(3)
        first.metric("Last run", label)
        second.metric("Time taken", f"{seconds:.2f} s")
        third.metric("Soft penalty (lower is better)", f"{st.session_state.best['penalty']:.1f}")
        st.success("Timetable ready. Open the Validation and Final results tabs.")


def validation_tab(report):
    if sum(report.values()) == 0:
        st.success("Valid timetable: all hard rules are satisfied.")
    else:
        st.error("Invalid timetable. Add time slots, rooms or instructors, or increase the search steps.")
    rows = [{"Check": check, "Violations": count, "Status": "Pass" if count == 0 else "Fail"}
            for check, count in report.items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True)


def performance_tab(problem, data, workers, tasks, steps):
    st.write("Runs the sequential version, then 1, 2, 4 and your chosen number of workers.")
    if st.button("Run benchmark", type="primary", key="benchmark"):
        try:
            with st.spinner("Benchmarking, please wait..."):
                counts = sorted({1, 2, 4, workers})
                st.session_state.bench = compare(problem, data, counts, tasks, steps)
        except Exception as error:
            st.error(f"The benchmark failed: {error}")

    bench = st.session_state.get("bench")
    if bench is None:
        st.info("No benchmark yet.")
        return
    st.dataframe(bench, hide_index=True)
    left, right = st.columns(2)
    left.subheader("Execution time (s)")
    left.bar_chart(bench, x="mode", y="seconds")
    right.subheader("Speedup")
    parallel = bench.iloc[1:].copy()  # skip the sequential row
    parallel["ideal"] = parallel["workers"]
    right.line_chart(parallel, x="workers", y=["speedup", "ideal"])
    st.caption("Speedup = sequential time / parallel time. Efficiency = speedup / workers × 100. "
               "Starting processes takes time, so small jobs can be slower in parallel.")


def results_tab(table, data):
    # Add readable names next to the ID codes
    course_names = dict(zip(data["courses"].course_id.astype(str), data["courses"].course_name))
    staff_names = dict(zip(data["instructors"].instructor_id.astype(str), data["instructors"].name))
    view = table.copy()
    view["course_name"] = view["course_id"].map(course_names)
    view["instructor"] = view["instructor_id"].map(staff_names)

    # Filters (if nothing is selected, everything is shown)
    col1, col2, col3 = st.columns(3)
    days = col1.multiselect("Day", sorted(view["day"].unique()), key="filter_day")
    courses = col2.multiselect("Course", sorted(view["course_id"].unique()), key="filter_course_id")
    rooms = col3.multiselect("Room", sorted(view["room_id"].unique()), key="filter_room_id")
    col4, col5, col6 = st.columns(3)
    teachers = col4.multiselect("Instructor", sorted(view["instructor"].unique()), key="filter_instructor")
    types = col5.multiselect("Type", ["Exam", "Lab"], key="filter_type")
    student = col6.text_input("Student ID", key="student").strip().lower()

    if days:
        view = view[view["day"].isin(days)]
    if courses:
        view = view[view["course_id"].isin(courses)]
    if rooms:
        view = view[view["room_id"].isin(rooms)]
    if teachers:
        view = view[view["instructor"].isin(teachers)]
    if types:
        view = view[view["type"].isin(types)]
    if student:
        view = view[view["student_ids"].apply(lambda ids: student in ids.lower().split(";"))]

    if view.empty:
        st.warning("No sessions match these filters.")
        return
    columns = ["day", "time", "course_id", "course_name", "type", "batch", "room_id", "instructor", "students"]
    shown = view[columns].rename(columns=lambda name: name.replace("_", " ").title())
    st.caption(f"{len(shown)} of {len(table)} sessions")
    st.dataframe(shown, hide_index=True)
    st.download_button("Download shown timetable (CSV)", shown.to_csv(index=False),
                       "timetable.csv", "text/csv", key="download_results")

    st.subheader("Weekly view")
    view = view.assign(entry=view.course_id + " " + view.type + " (" + view.room_id.astype(str) + ")")
    grid = view.pivot_table(index="time", columns="day", values="entry", aggfunc=", ".join, fill_value="-")
    grid.columns = [f"Day {day}" for day in grid.columns]
    st.dataframe(grid)


def main():
    st.set_page_config(page_title="Exam Timetable Optimizer", layout="wide")
    st.title("Parallel Exam Timetable and Lab Allocation Optimizer")
    st.caption("Parallel and Distributed Computing project")
    size, workers, tasks, steps = sidebar()

    tabs = st.tabs(["Overview", "Input data", "Generate", "Validation", "Performance", "Final results"])
    with tabs[1]:
        data = input_tab(size)

    # Turn the tables into a scheduling problem; stop here if the data is wrong
    try:
        problem = build_problem(data)
        if not problem["events"]:
            raise ValueError("No student is enrolled in any course")
    except Exception as error:
        for i in [0, 2, 3, 4, 5]:
            tabs[i].error(f"Please fix the input data: {error}")
        return

    # Old results are removed when the data or search settings change
    key = (tuple(df.to_csv(index=False) for df in data.values()), tasks, steps)
    if st.session_state.get("key") != key:
        for item in ["best", "run_info", "bench"]:
            st.session_state.pop(item, None)
        st.session_state.key = key

    with tabs[0]:
        overview_tab(data, problem)
    with tabs[2]:
        generate_tab(problem, workers, tasks, steps)
    with tabs[4]:
        performance_tab(problem, data, workers, tasks, steps)

    best = st.session_state.get("best")
    if best is None:
        for i in [3, 5]:
            tabs[i].info("Run a scheduler in the Generate tab first.")
        return
    table = to_table(problem, best["plan"])
    with tabs[3]:
        validation_tab(validate(table, problem, data))
    with tabs[5]:
        results_tab(table, data)


# Required: worker processes import this file and must not start the app again
if __name__ == "__main__":
    main()
