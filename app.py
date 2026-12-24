"""
Parallel Exam Timetable & Lab Allocation Optimizer

Run the application with:
streamlit run app.py
"""

import os
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from benchmark import compare
from data_generator import SIZES, generate
from parallel_solver import run
from scheduler import build_problem, to_table, validate


# ---------------------------------------------------------
# 1. PAGE SETTINGS
# ---------------------------------------------------------

st.set_page_config(
    page_title="Academic Schedule Optimizer",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------------------------------------------------
# 2. DESIGN / CSS
# ---------------------------------------------------------

def add_css():
    """Add the colors, fonts, and styling of the application."""

    st.markdown("""
    <style>

        /* Your complete CSS code goes here */

    </style>
    """, unsafe_allow_html=True)
