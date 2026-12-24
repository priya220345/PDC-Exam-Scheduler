# Parallel Exam Timetable & Lab Allocation Optimizer

## Run locally (Python 3.10+)
    python -m venv venv
    venv\Scripts\activate          (macOS/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    streamlit run app.py
    python benchmark.py            (performance table)

## Files
- `app.py`: dashboard
- `scheduler.py`: events, greedy start, simulated annealing, validation
- `parallel_solver.py`: sequential and ProcessPoolExecutor execution
- `benchmark.py`: speedup = T_seq / T_par; efficiency = speedup / workers x 100
- `data_generator.py`: small, medium and large synthetic data
- `data/`: medium sample CSVs (usable as upload templates)

## Method
Each independent search has its own seed. Sequential and parallel runs do the same searches, so the comparison is fair.
Placements that break a hard rule are never chosen; a session that cannot be placed is reported and the timetable is marked invalid.

## Assumptions
One exam per course, held in one room. Labs are split into batches by lab capacity. Labs and exams share the time slots.

## Deploy on Streamlit Community Cloud
Push this folder to GitHub, open share.streamlit.io, choose the repository and set the main file to `app.py`.
