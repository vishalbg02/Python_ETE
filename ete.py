import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DB_PATH = "student_performance.db"
CSV_PATH = "StudentPerformanceFactors.csv"
LEVELS = ["Low", "Medium", "High"]
CATEGORICAL = {
    "Gender": ["Male", "Female"],
    "Parental_Involvement": LEVELS,
    "Access_to_Resources": LEVELS,
    "Extracurricular_Activities": ["No", "Yes"],
    "Motivation_Level": LEVELS,
    "Internet_Access": ["Yes", "No"],
    "Family_Income": LEVELS,
    "Teacher_Quality": LEVELS,
    "School_Type": ["Public", "Private"],
    "Peer_Influence": ["Positive", "Neutral", "Negative"],
    "Learning_Disabilities": ["No", "Yes"],
    "Parental_Education_Level": ["High School", "College", "Postgraduate"],
    "Distance_from_Home": ["Near", "Moderate", "Far"],
}
NUMERIC = {
    "Hours_Studied": (0, 100),
    "Attendance": (0, 100),
    "Sleep_Hours": (0, 24),
    "Previous_Scores": (0, 100),
    "Tutoring_Sessions": (0, 30),
    "Physical_Activity": (0, 20),
    "Exam_Score": (0, 100),
}
COLUMNS = list(CATEGORICAL) + list(NUMERIC)
FIELDS = ", ".join(COLUMNS)

st.set_page_config(page_title="Student Performance", page_icon="🎓", layout="wide")
st.markdown(
    """
    <style>
    #MainMenu, footer {visibility: hidden;}
    .block-container {max-width: 1200px; padding-top: 2.5rem;}
    h1 {font-weight: 700; letter-spacing: -0.5px;}
    [data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.2);
        border-radius: 12px;
        padding: 14px 18px;
    }
    .stTabs [data-baseweb="tab-list"] {gap: 1.5rem;}
    .stTabs [data-baseweb="tab"] {font-weight: 600;}
    .stButton > button, .stFormSubmitButton > button {border-radius: 8px; font-weight: 600;}
    </style>
    """,
    unsafe_allow_html=True,
)


def clean(df):
    for column in df.columns[df.isna().any()]:
        fill = df[column].median() if column in NUMERIC else df[column].mode()[0]
        df[column] = df[column].fillna(fill)
    return df.astype({column: int for column in NUMERIC if column in df})


def run(sql, params=()):
    with closing(sqlite3.connect(DB_PATH)) as con:
        cursor = con.execute(sql, params)
        con.commit()
        return cursor.lastrowid


def setup():
    types = ", ".join(f"{c} {'TEXT' if c in CATEGORICAL else 'INTEGER'}" for c in COLUMNS)
    run(f"CREATE TABLE IF NOT EXISTS students (student_id INTEGER PRIMARY KEY AUTOINCREMENT, {types})")
    with closing(sqlite3.connect(DB_PATH)) as con:
        if con.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
            if not Path(CSV_PATH).exists():
                st.error(f"Add {CSV_PATH} next to this file so the database can be created.")
                st.stop()
            clean(pd.read_csv(CSV_PATH)[COLUMNS]).to_sql("students", con, if_exists="append", index=False)


@st.cache_data
def load():
    with closing(sqlite3.connect(DB_PATH)) as con:
        df = clean(pd.read_sql_query(f"SELECT student_id, {FIELDS} FROM students", con))
    df["Study_Efficiency"] = (df["Exam_Score"] / df["Hours_Studied"].replace(0, np.nan)).round(2)
    df["Category"] = np.select([df["Exam_Score"] >= 80, df["Exam_Score"] >= 60], ["Excellent", "Good"], "Needs Improvement")
    return df


def student_form(key, row=None):
    row, record = row or {}, {}
    grid = st.columns(4)
    for i, name in enumerate(COLUMNS):
        label = name.replace("_", " ")
        with grid[i % 4]:
            if name in CATEGORICAL:
                options = CATEGORICAL[name]
                record[name] = st.selectbox(label, options, options.index(row[name]) if name in row else 0, key=f"{key}_{name}")
            else:
                low, high = NUMERIC[name]
                record[name] = st.number_input(label, low, high, int(row.get(name, low)), key=f"{key}_{name}")
    return record


def dashboard(df):
    picks = st.columns(4)
    mask = pd.Series(True, index=df.index)
    for box, name in zip(picks, ["Gender", "Parental_Involvement", "Access_to_Resources", "Motivation_Level"]):
        mask &= df[name].isin(box.multiselect(name.replace("_", " "), CATEGORICAL[name], CATEGORICAL[name]))
    view = df[mask]
    if view.empty:
        st.warning("No students match these filters.")
        return

    metrics = st.columns(5)
    metrics[0].metric("Students", f"{len(view):,}")
    for box, (label, name, fmt) in zip(metrics[1:], [
        ("Average score", "Exam_Score", "{:.1f}"),
        ("Attendance", "Attendance", "{:.1f}%"),
        ("Study hours", "Hours_Studied", "{:.1f}"),
        ("Study efficiency", "Study_Efficiency", "{:.2f}"),
    ]):
        box.metric(label, fmt.format(view[name].mean()), f"{view[name].mean() - df[name].mean():+.2f} vs all")

    counts, edges = np.histogram(view["Exam_Score"], bins=15)
    left, right = st.columns(2)
    left.subheader("Score distribution")
    left.bar_chart(pd.Series(counts, edges[:-1].astype(int)), x_label="Exam score", y_label="Students", sort=False)
    right.subheader("Hours studied vs exam score")
    right.scatter_chart(view, x="Hours_Studied", y="Exam_Score", x_label="Hours studied", y_label="Exam score")

    left, right = st.columns(2)
    left.subheader("Performance categories")
    order = ["Needs Improvement", "Good", "Excellent"]
    left.bar_chart(view["Category"].value_counts().reindex(order, fill_value=0), y_label="Students", sort=False)
    right.subheader("What moves the score")
    right.bar_chart(view[list(NUMERIC)].corr()["Exam_Score"].drop("Exam_Score").dropna(), horizontal=True, y_label="Correlation")

    left, middle, right = st.columns(3)
    for box, name in zip([left, middle, right], ["Gender", "Parental_Involvement", "Teacher_Quality"]):
        box.subheader(f"Average score by {name.replace('_', ' ').lower()}")
        box.bar_chart(view.groupby(name)["Exam_Score"].mean().reindex(CATEGORICAL[name]).dropna().round(1), y_label="Average score", sort=False)

    st.subheader("Top 10 students")
    st.dataframe(view.nlargest(10, "Exam_Score")[["student_id", "Gender", "Hours_Studied", "Attendance", "Study_Efficiency", "Category", "Exam_Score"]], hide_index=True)
    st.download_button("Download filtered data", view.to_csv(index=False).encode(), "students.csv", "text/csv")


def records(df):
    student_id = st.number_input("Find a student by ID (0 shows everyone)", 0, int(df["student_id"].max()), 0)
    if not student_id:
        st.dataframe(df, hide_index=True, height=520)
        return
    match = df[df["student_id"] == student_id]
    if match.empty:
        st.warning(f"No student with ID {student_id}.")
        return
    student = match.iloc[0]
    st.dataframe(match, hide_index=True)
    compare = ["Hours_Studied", "Attendance", "Exam_Score"]
    st.table(pd.DataFrame({"Student": student[compare], "Average": df[compare].mean().round(1)}))
    st.caption(f"Scored higher than {(df['Exam_Score'] < student['Exam_Score']).mean():.0%} of all students.")


def add_student():
    with st.form("add", clear_on_submit=True):
        record = student_form("add")
        if st.form_submit_button("Add student", type="primary"):
            new_id = run(f"INSERT INTO students ({', '.join(record)}) VALUES ({', '.join('?' * len(record))})", tuple(record.values()))
            st.cache_data.clear()
            st.success(f"Student added with ID {new_id}.")


def manage_student(df):
    student_id = st.number_input("Student ID", 1, int(df["student_id"].max()), 1)
    match = df[df["student_id"] == student_id]
    if match.empty:
        st.warning(f"No student with ID {student_id}.")
        return
    with st.form(f"manage_{student_id}"):
        record = student_form(f"manage_{student_id}", match.iloc[0].to_dict())
        confirm = st.checkbox("Confirm before deleting this student")
        save, delete = st.columns([1, 6])
        saved = save.form_submit_button("Save", type="primary")
        deleted = delete.form_submit_button("Delete")
    if saved:
        run(f"UPDATE students SET {', '.join(f'{c} = ?' for c in record)} WHERE student_id = ?", (*record.values(), int(student_id)))
    elif deleted and not confirm:
        st.warning("Tick the confirmation box to delete.")
    elif deleted:
        run("DELETE FROM students WHERE student_id = ?", (int(student_id),))
    if saved or (deleted and confirm):
        st.cache_data.clear()
        st.toast(f"Student {student_id} {'saved' if saved else 'deleted'}")
        st.rerun()


setup()
data = load()
st.title("Student Performance")
st.caption(f"{len(data):,} students · exam scores and the factors behind them")
tabs = st.tabs(["Dashboard", "Records", "Add student", "Edit or delete"])
with tabs[0]:
    dashboard(data)
with tabs[1]:
    records(data)
with tabs[2]:
    add_student()
with tabs[3]:
    manage_student(data)
