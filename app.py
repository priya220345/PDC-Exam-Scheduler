"""
Parallel Exam Timetable & Lab Allocation Optimizer
Run with: streamlit run app.py

This interface keeps the same project-module API as the app code supplied by the student:
benchmark.compare, data_generator.SIZES/generate,
parallel_solver.run, scheduler.COLUMNS/build_problem/to_table/validate.
"""
import os
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from benchmark import compare
from data_generator import SIZES, generate
from parallel_solver import run
from scheduler import COLUMNS, build_problem, to_table, validate


st.set_page_config(
    page_title="Academic Schedule Optimizer",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)


def add_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@600;700;800&display=swap');
        :root { --navy:#102b4e; --blue:#1764d8; --ink:#172b45; --muted:#718096; }
        .stApp { background:#f4f7fb; font-family:'DM Sans',sans-serif; color:var(--ink); }
        [data-testid="stSidebar"] {
            background:linear-gradient(180deg,#102b4e 0%,#173d68 100%);
            border-right:1px solid #23496f;
        }
        [data-testid="stSidebar"] * { color:#eef5ff !important; }
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {color:#c7d7ea !important;}
        [data-testid="stSidebar"] .stRadio label {padding:7px 10px;border-radius:8px;}
        [data-testid="stSidebar"] .stRadio label:hover {background:#ffffff18;}
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#c7d7ea;}
        .block-container {max-width:1600px;padding-top:1.5rem;padding-bottom:2.5rem;}
        h1,h2,h3,h4 {font-family:'Manrope',sans-serif !important;color:#173451;}
        h1 {font-size:1.75rem !important;letter-spacing:-.5px;}
        h2 {font-size:1.35rem !important;}
        h3 {font-size:1.05rem !important;}
        .topline {display:flex;justify-content:space-between;align-items:center;gap:12px;
            margin-bottom:16px;color:#75859a;font-size:.82rem;}
        .eyebrow {font-size:.68rem;letter-spacing:.13em;text-transform:uppercase;
            font-weight:800;color:#3974bf;margin-bottom:5px;}
        .welcome {background:linear-gradient(110deg,#ffffff,#f7faff);border:1px solid #e4ebf4;
            border-radius:15px;padding:18px 22px;margin-bottom:16px;}
        .welcome p {margin:3px 0 0;color:#718096;font-size:.88rem;}
        .kpi {background:#fff;border:1px solid #e5ebf3;border-radius:13px;padding:14px 15px;
            min-height:112px;box-shadow:0 3px 12px #16375b08;}
        .kpi-label {font-size:.75rem;color:#6e7f94;font-weight:600;}
        .kpi-value {font-family:'Manrope',sans-serif;font-size:1.65rem;font-weight:800;
            color:#183653;margin-top:8px;line-height:1.15;}
        .kpi-note {font-size:.68rem;color:#8a99aa;margin-top:5px;}
        .panel {background:#fff;border:1px solid #e4eaf2;border-radius:14px;padding:17px 18px;
            box-shadow:0 3px 14px #16375b08;margin-bottom:12px;}
        .panel-title {font-size:.98rem;font-weight:800;color:#183653;margin-bottom:3px;}
        .panel-sub {font-size:.74rem;color:#8a99aa;margin-bottom:12px;}
        .status-pill {display:inline-block;border-radius:20px;padding:4px 9px;
            background:#e8f7ef;color:#16834b;font-size:.7rem;font-weight:800;}
        .soft-pill {display:inline-block;border-radius:20px;padding:4px 9px;
            background:#fff3e6;color:#a85d13;font-size:.7rem;font-weight:800;}
        .side-brand {font-family:'Manrope',sans-serif;font-weight:800;font-size:1.08rem;
            color:#fff;margin:8px 0 2px;}
        .side-caption {font-size:.72rem;color:#b9cce0;margin-bottom:20px;}
        .side-section {font-size:.65rem;letter-spacing:.14em;text-transform:uppercase;
            color:#8faac7;margin:18px 0 8px;font-weight:800;}
        .stButton>button,.stDownloadButton>button {border:0;border-radius:9px;
            background:#155fc2;color:#fff;font-weight:700;padding:.55rem 1rem;}
        .stButton>button:hover,.stDownloadButton>button:hover {background:#0f4d9e;color:#fff;border:0;}
        div[data-testid="stMetric"] {background:#fff;border:1px solid #e5ebf3;
            border-radius:12px;padding:12px;}
        div[data-testid="stDataFrame"],div[data-testid="stTable"] {
            border:1px solid #e4eaf2;border-radius:10px;overflow:hidden;background:white;}
        .stTabs [data-baseweb="tab-list"] {gap:5px;}
        footer {visibility:hidden;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def panel_heading(title, subtitle=""):
    st.markdown(
        f'<div class="panel-title">{title}</div><div class="panel-sub">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def kpi(label, value, note, icon):
    st.markdown(
        f"""
        <div class="kpi">
          <div class="kpi-label">{icon}&nbsp;&nbsp;{label}</div>
          <div class="kpi-value">{value}</div>
          <div class="kpi-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def safe_len(data, key):
    try:
        return len(data[key])
    except Exception:
        return 0


def main():
    add_css()

    # Sidebar navigation and experiment controls
    with st.sidebar:
        st.markdown('<div class="side-brand">📘 Exam & Lab Scheduler</div>', unsafe_allow_html=True)
        st.markdown('<div class="side-caption">Parallel Academic Schedule Optimizer</div>', unsafe_allow_html=True)
        st.markdown('<div class="side-section">Workspace</div>', unsafe_allow_html=True)

        pages = [
            "Dashboard",
            "Exam Scheduling",
            "Lab Allocation",
            "Courses & Students",
            "Rooms Management",
            "Time Slots",
            "Instructors",
            "Constraints",
            "Parallel Optimization",
            "Performance Analysis",
            "Reports & Export",
            "Settings",
        ]
        page = st.radio("Navigation", pages, label_visibility="collapsed")

        st.markdown('<div class="side-section">Experiment settings</div>', unsafe_allow_html=True)
        size = st.selectbox("Dataset size", list(SIZES), index=min(1, len(SIZES)-1))
        workers = st.selectbox("Parallel workers", [1, 2, 4, 8], index=2)
        tasks = st.slider("Independent searches", 4, 32, 8)
        iterations = st.slider("Search iterations", 200, 5000, 1500, 100)
        if workers > (os.cpu_count() or 1):
            st.warning(f"Your computer reports {os.cpu_count()} CPU core(s).")
        st.markdown("---")
        st.caption("PDC Semester Project · 2026")

    data = generate(size)
    try:
        problem = build_problem(data)
    except Exception as error:
        st.error(f"Could not prepare the scheduling problem: {error}")
        st.stop()

    data_signature = str([int(pd.util.hash_pandas_object(df).sum()) for df in data.values()])
    settings_signature = f"{size}-{workers}-{tasks}-{iterations}"
    key = data_signature + settings_signature
    if st.session_state.get("input_key") != key:
        st.session_state.pop("best", None)
        st.session_state.pop("bench", None)
        st.session_state.input_key = key

    best = st.session_state.get("best")
    schedule = to_table(problem, best["plan"]) if best else None
    report = validate(schedule, problem, data) if best else None
    visible_schedule = schedule.drop(columns=["student_ids"], errors="ignore") if schedule is not None else None

    st.markdown(
        f'<div class="topline"><span>Academic Management&nbsp; / &nbsp;{page}</span>'
        f'<span>{datetime.now().strftime("%A, %d %B %Y")}</span></div>',
        unsafe_allow_html=True,
    )

    if page == "Dashboard":
        st.markdown(
            '<div class="welcome"><div class="eyebrow">Dashboard overview</div>'
            '<h1 style="margin:0">Welcome to Exam & Lab Scheduler</h1>'
            '<p>Monitor your academic data, generate conflict-aware timetables, and evaluate parallel performance.</p></div>',
            unsafe_allow_html=True,
        )

        counts = [
            ("Total Courses", safe_len(data, "courses"), "Course records in current dataset", "📚"),
            ("Total Students", safe_len(data, "students"), "Student records in current dataset", "👥"),
            ("Exam / Course Records", safe_len(data, "courses"), "Courses available for scheduling", "🗓️"),
            ("Lab / Room Records", safe_len(data, "rooms"), "Available rooms and labs", "🧪"),
            ("Available Time Slots", safe_len(data, "time_slots"), "Scheduling periods supplied", "🕒"),
            ("Scheduling Status", "Ready" if best is None else ("Valid" if sum(report.values()) == 0 else "Review"),
             "Generate a schedule to validate constraints", "🛡️"),
        ]
        cols = st.columns(6)
        for col, item in zip(cols, counts):
            with col:
                kpi(*item)

        st.write("")
        left, right = st.columns([1.65, 1])
        with left:
            st.markdown('<div class="panel">', unsafe_allow_html=True)
            panel_heading("Weekly Exam & Lab Schedule Overview", "Current dataset overview · generated schedule appears after optimization")
            chart_data = pd.DataFrame({
                "Dataset records": [
                    safe_len(data, "courses"),
                    safe_len(data, "rooms"),
                    safe_len(data, "time_slots"),
                ]
            }, index=["Courses", "Rooms & Labs", "Time Slots"])
            st.bar_chart(chart_data, height=230, color="#1764d8")
            if visible_schedule is not None:
                st.caption(f"Generated timetable contains {len(visible_schedule)} scheduled row(s).")
            else:
                st.caption("No timetable has been generated in this session yet.")
            st.markdown("</div>", unsafe_allow_html=True)

        with right:
            st.markdown('<div class="panel">', unsafe_allow_html=True)
            panel_heading("Optimization Status", "Parallel multi-worker scheduler")
            if best is None:
                st.markdown('<span class="soft-pill">Waiting for a run</span>', unsafe_allow_html=True)
                st.markdown("### Ready to optimize")
                st.caption("Open Parallel Optimization to run the sequential or parallel solver.")
            else:
                valid = sum(report.values()) == 0
                st.markdown(
                    '<span class="status-pill">Validated</span>' if valid
                    else '<span class="soft-pill">Needs review</span>',
                    unsafe_allow_html=True,
                )
                st.metric("Best soft penalty", round(best["penalty"], 2))
                st.metric("Hard constraint violations", sum(report.values()))
            st.markdown("---")
            st.caption(f"Configured workers: {workers} · Independent searches: {tasks}")
            st.markdown("</div>", unsafe_allow_html=True)

        lower_left, lower_right = st.columns([1.65, 1])
        with lower_left:
            st.markdown('<div class="panel">', unsafe_allow_html=True)
            panel_heading("Upcoming Exams & Lab Sessions", "Latest rows from the generated timetable")
            if visible_schedule is None:
                st.info("Generate a timetable to view scheduled exams and lab sessions here.")
            else:
                st.dataframe(visible_schedule.head(7), use_container_width=True, hide_index=True)
            st.markdown("</div>", unsafe_allow_html=True)
        with lower_right:
            st.markdown('<div class="panel">', unsafe_allow_html=True)
            panel_heading("Recent Scheduling Activity", "Activity in this session")
            if best is None:
                st.caption("No scheduling activity yet.")
                st.markdown("• Dataset loaded and ready")
                st.markdown("• Waiting for the first optimization run")
            else:
                st.markdown("🟢 **Schedule generated**")
                st.caption(f"Best penalty recorded: {best['penalty']:.2f}")
                st.markdown("🔵 **Validation completed**")
                st.caption(f"Hard constraint violations: {sum(report.values())}")
            st.markdown("</div>", unsafe_allow_html=True)

    elif page in ["Exam Scheduling", "Lab Allocation", "Parallel Optimization"]:
        st.markdown(f'<div class="eyebrow">Scheduling workspace</div><h1>{page}</h1>', unsafe_allow_html=True)
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_heading("Run the timetable optimizer", "Compare a single-process baseline with parallel independent searches.")
        a, b = st.columns(2)
        with a:
            st.markdown("**Sequential baseline**")
            st.caption("Runs the search in one process.")
            if st.button("▶ Run sequential optimizer", use_container_width=True):
                with st.spinner("Searching for a timetable..."):
                    result, elapsed = run(problem, 0, tasks, iterations)
                st.session_state.best = result
                st.session_state.last_seconds = elapsed
                st.session_state.last_mode = "Sequential"
                st.rerun()
        with b:
            st.markdown(f"**Parallel optimizer · {workers} workers**")
            st.caption("Distributes independent searches across processes.")
            if st.button("⚡ Run parallel optimizer", type="primary", use_container_width=True):
                with st.spinner("Running parallel searches..."):
                    result, elapsed = run(problem, workers, tasks, iterations)
                st.session_state.best = result
                st.session_state.last_seconds = elapsed
                st.session_state.last_mode = f"Parallel ({workers} workers)"
                st.rerun()
        if best is not None:
            st.success(f"{st.session_state.get('last_mode', 'Optimizer')} completed in {st.session_state.get('last_seconds', 0):.2f} seconds.")
            st.metric("Best soft penalty", round(best["penalty"], 2))
            st.markdown("#### Generated timetable")
            st.dataframe(visible_schedule, use_container_width=True, hide_index=True)
            st.download_button("⬇ Download timetable CSV", visible_schedule.to_csv(index=False),
                               "exam_lab_timetable.csv", "text/csv")
        st.markdown("</div>", unsafe_allow_html=True)

    elif page in ["Courses & Students", "Rooms Management", "Time Slots", "Instructors"]:
        st.markdown(f'<div class="eyebrow">Academic data</div><h1>{page}</h1>', unsafe_allow_html=True)
        candidate = {
            "Courses & Students": ["courses", "students"],
            "Rooms Management": ["rooms"],
            "Time Slots": ["time_slots"],
            "Instructors": ["instructors"],
        }[page]
        available = [name for name in candidate if name in data]
        if not available:
            st.info("This dataset does not contain a separate table for this section.")
        for name in available:
            st.markdown('<div class="panel">', unsafe_allow_html=True)
            panel_heading(name.replace("_", " ").title(), f"{len(data[name])} records")
            st.dataframe(data[name], use_container_width=True, hide_index=True)
            st.download_button(f"Download {name}.csv", data[name].to_csv(index=False),
                               f"{name}.csv", "text/csv", key=f"download_{name}")
            st.markdown("</div>", unsafe_allow_html=True)

    elif page == "Constraints":
        st.markdown('<div class="eyebrow">Scheduling rules</div><h1>Constraint Validation</h1>', unsafe_allow_html=True)
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_heading("Hard constraint checks", "Run the optimizer first to validate its generated timetable.")
        if best is None:
            st.info("No generated timetable is available yet.")
        else:
            total = sum(report.values())
            if total == 0:
                st.success("All hard-constraint checks passed.")
            else:
                st.warning("Some hard constraints have violations. Review the report below.")
            c1, c2 = st.columns(2)
            c1.metric("Total violations", total)
            c2.metric("Soft penalty", round(best["penalty"], 2))
            st.dataframe(pd.DataFrame(report.items(), columns=["Validation check", "Violations"]),
                         use_container_width=True, hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

    elif page == "Performance Analysis":
        st.markdown('<div class="eyebrow">Experimental evaluation</div><h1>Performance Analysis</h1>', unsafe_allow_html=True)
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_heading("Sequential vs Parallel Performance", "Benchmark both approaches using the same dataset and search budget.")
        if st.button("📊 Run performance benchmark", type="primary"):
            with st.spinner("Benchmarking selected worker counts..."):
                st.session_state.bench = compare(problem, data, sorted({1, 2, 4, workers}), tasks, iterations)
        bench = st.session_state.get("bench")
        if bench is None:
            st.info("Click the benchmark button to measure execution time and speedup.")
        else:
            st.dataframe(bench, use_container_width=True, hide_index=True)
            fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
            fig.patch.set_facecolor("white")
            for ax in axes:
                ax.set_facecolor("white")
                ax.spines["top"].set_visible(False)
                ax.spines["right"].set_visible(False)
                ax.grid(axis="y", alpha=.18)
            axes[0].bar(bench["mode"], bench["seconds"], color="#1764d8")
            axes[0].set_title("Execution time")
            axes[0].set_ylabel("Seconds")
            axes[1].plot(bench["workers"], bench["speedup"], marker="o", linewidth=2.5, color="#6941c6")
            axes[1].set_title("Measured speedup")
            axes[1].set_xlabel("Worker processes")
            axes[1].set_ylabel("Speedup")
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
            st.caption("Parallel execution may have overhead, especially for small datasets. Use measured results in your report.")
        st.markdown("</div>", unsafe_allow_html=True)

    elif page == "Reports & Export":
        st.markdown('<div class="eyebrow">Reports centre</div><h1>Reports & Export</h1>', unsafe_allow_html=True)
        if visible_schedule is None:
            st.info("Generate a timetable before exporting the final report.")
        else:
            st.markdown('<div class="panel">', unsafe_allow_html=True)
            panel_heading("Final timetable export", "Download the generated schedule for your project report and demonstration.")
            st.dataframe(visible_schedule, use_container_width=True, hide_index=True)
            st.download_button("⬇ Export final timetable", visible_schedule.to_csv(index=False),
                               "final_timetable.csv", "text/csv")
            if report is not None:
                validation_csv = pd.DataFrame(report.items(), columns=["Validation check", "Violations"])
                st.download_button("⬇ Export validation report", validation_csv.to_csv(index=False),
                                   "validation_report.csv", "text/csv")
            st.markdown("</div>", unsafe_allow_html=True)

    elif page == "Settings":
        st.markdown('<div class="eyebrow">Application settings</div><h1>Settings</h1>', unsafe_allow_html=True)
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        panel_heading("Current experiment configuration", "These settings are controlled from the sidebar.")
        st.write({
            "Dataset size": size,
            "Parallel workers": workers,
            "Independent searches": tasks,
            "Search iterations": iterations,
            "Available CPU cores": os.cpu_count() or "Not detected",
        })
        st.caption("For fair performance analysis, keep the dataset and search budget consistent between runs.")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(
        '<div style="text-align:center;color:#9aa8b8;font-size:.72rem;margin-top:28px">'
        'Parallel & Distributed Computing · Parallel Exam Timetable & Lab Allocation Constraint Optimizer</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
