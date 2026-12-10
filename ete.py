import sqlite3
from contextlib import closing
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
st.set_page_config(page_title="Student Insights", page_icon="🎓", layout="wide")
st.markdown(
    """
    <style>
    #MainMenu, footer {visibility: hidden;}
    .block-container {max-width: 1200px; padding-top: 2.5rem; animation: fade-in 0.5s ease both;}
    @keyframes fade-in {from {opacity: 0; transform: translateY(8px);} to {opacity: 1; transform: none;}}
    h1 {font-weight: 650; letter-spacing: -0.4px;}
    [data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.06);
        border: 1px solid rgba(128, 128, 128, 0.18);
        border-radius: 10px;
        padding: 14px 18px;
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    [data-testid="stMetric"]:hover {border-color: rgba(37, 99, 235, 0.55); box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);}
    .stTabs [data-baseweb="tab-list"] {gap: 0.25rem;}
    .stTabs [data-baseweb="tab"] {border-radius: 8px; padding: 0.45rem 1rem; font-weight: 500; transition: background 0.2s ease;}
    .stTabs [data-baseweb="tab"]:hover {background: rgba(128, 128, 128, 0.12);}
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {border-radius: 8px; font-weight: 500; transition: box-shadow 0.2s ease;}
    .stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {box-shadow: 0 3px 10px rgba(0, 0, 0, 0.12);}
    [data-testid="stImage"] img, [data-testid="stDataFrame"] {border-radius: 10px;}
    </style>
    """,
    unsafe_allow_html=True,
)
DATABASE_PATH = "student_performance.db"
CSV_PATH = "StudentPerformanceFactors.csv"
NEW_CSV_PATH = "StudentPerformanceFactors_New.csv"
LEVELS = ["Low", "Medium", "High"]
CATEGORY_OPTIONS = {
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
NUMERIC_OPTIONAL_FIELDS = {
    "Sleep_Hours": (0, 24),
    "Previous_Scores": (0, 100),
    "Tutoring_Sessions": (0, 30),
    "Physical_Activity": (0, 20),
}
CSV_COLUMNS = ["Hours_Studied", "Attendance", "Parental_Involvement", "Access_to_Resources", "Extracurricular_Activities", "Sleep_Hours", "Previous_Scores", "Motivation_Level", "Internet_Access", "Tutoring_Sessions", "Family_Income", "Teacher_Quality", "School_Type", "Peer_Influence", "Physical_Activity", "Learning_Disabilities", "Parental_Education_Level", "Distance_from_Home", "Gender", "Exam_Score"]
FACTOR_COLUMNS = ["Hours_Studied", "Attendance", "Sleep_Hours", "Previous_Scores", "Tutoring_Sessions", "Physical_Activity"]
COMPARISON_COLUMNS = ["Hours_Studied", "Attendance", "Exam_Score"]
NOT_SPECIFIED = "Not specified"
EXCELLENT_SCORE = 75
def open_connection():
    return sqlite3.connect(DATABASE_PATH)
def execute_statement(statement, parameters=()):
    with closing(open_connection()) as connection:
        cursor = connection.execute(statement, parameters)
        connection.commit()
        return cursor.rowcount, cursor.lastrowid
def fetch_dataframe(query, parameters=()):
    with closing(open_connection()) as connection:
        return pd.read_sql_query(query, connection, params=parameters)
def create_students_table():
    execute_statement(
        """CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        Gender TEXT NOT NULL,
        Age INTEGER,
        Hours_Studied INTEGER NOT NULL,
        Attendance INTEGER NOT NULL,
        Parental_Involvement TEXT,
        Access_to_Resources TEXT,
        Extracurricular_Activities TEXT,
        Sleep_Hours INTEGER,
        Previous_Scores INTEGER,
        Motivation_Level TEXT,
        Internet_Access TEXT,
        Tutoring_Sessions INTEGER,
        Family_Income TEXT,
        Teacher_Quality TEXT,
        School_Type TEXT,
        Peer_Influence TEXT,
        Physical_Activity INTEGER,
        Learning_Disabilities TEXT,
        Parental_Education_Level TEXT,
        Distance_from_Home TEXT,
        Exam_Score INTEGER NOT NULL)"""
    )
def import_csv_records():
    with closing(open_connection()) as connection:
        existing_rows = connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if existing_rows > 0:
            return
        csv_data = pd.read_csv(CSV_PATH)[CSV_COLUMNS].astype(object)
        csv_data = csv_data.where(csv_data.notna(), None)
        placeholders = ", ".join("?" for _ in CSV_COLUMNS)
        statement = f"INSERT INTO students ({', '.join(CSV_COLUMNS)}) VALUES ({placeholders})"
        connection.executemany(statement, csv_data.values.tolist())
        connection.commit()
def initialize_database():
    create_students_table()
    import_csv_records()
def insert_student(record):
    columns = list(record.keys())
    placeholders = ", ".join("?" for _ in columns)
    statement = f"INSERT INTO students ({', '.join(columns)}) VALUES ({placeholders})"
    _, new_student_id = execute_statement(statement, tuple(record.values()))
    return new_student_id
def read_student(student_id):
    return fetch_dataframe("SELECT * FROM students WHERE student_id = ?", (int(student_id),))
def read_students_page(page_size, offset):
    return fetch_dataframe("SELECT * FROM students ORDER BY student_id LIMIT ? OFFSET ?", (int(page_size), int(offset)))
def count_students():
    return int(fetch_dataframe("SELECT COUNT(*) AS total FROM students")["total"].iloc[0])
def update_student(student_id, record):
    assignments = ", ".join(f"{column} = ?" for column in record)
    statement = f"UPDATE students SET {assignments} WHERE student_id = ?"
    affected_rows, _ = execute_statement(statement, tuple(record.values()) + (int(student_id),))
    return affected_rows
def delete_student(student_id):
    affected_rows, _ = execute_statement("DELETE FROM students WHERE student_id = ?", (int(student_id),))
    return affected_rows
@st.cache_data
def load_dashboard_data():
    students = fetch_dataframe("SELECT * FROM students")
    students["Performance"] = pd.cut(students["Exam_Score"], bins=[-1, 64, 69, 74, 1000], labels=["Low (below 65)", "Average (65-69)", "Good (70-74)", "Excellent (75+)"])
    return students
def clean_value(value):
    if value is None or pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value
def to_int(value, default):
    cleaned = clean_value(value)
    return int(cleaned) if cleaned is not None else default
def tidy_axes(ax, axis="y"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=axis, alpha=0.25)
    ax.set_axisbelow(True)
def pick_category(label, options, current_value, key):
    choices = [NOT_SPECIFIED] + options
    index = choices.index(current_value) if current_value in choices else 0
    selected = st.selectbox(label, choices, index=index, key=key)
    return None if selected == NOT_SPECIFIED else selected
def render_student_form(key_prefix, defaults=None):
    defaults = defaults or {}
    first, second, third, fourth, fifth = st.columns(5)
    gender_options = ["Male", "Female"]
    default_gender = defaults.get("Gender")
    gender = first.selectbox("Gender", gender_options, index=gender_options.index(default_gender) if default_gender in gender_options else 0, key=f"{key_prefix}_gender")
    age = second.number_input("Age", min_value=5, max_value=100, value=to_int(defaults.get("Age"), 18), key=f"{key_prefix}_age")
    hours_studied = third.number_input("Hours Studied", min_value=0, max_value=100, value=to_int(defaults.get("Hours_Studied"), 0), key=f"{key_prefix}_hours")
    attendance = fourth.number_input("Attendance (%)", min_value=0, max_value=100, value=to_int(defaults.get("Attendance"), 0), key=f"{key_prefix}_attendance")
    exam_score = fifth.number_input("Exam Score", min_value=0, max_value=100, value=to_int(defaults.get("Exam_Score"), 0), key=f"{key_prefix}_score")
    record = {"Gender": gender, "Age": int(age), "Hours_Studied": int(hours_studied), "Attendance": int(attendance), "Exam_Score": int(exam_score)}
    with st.expander("More student details (optional)"):
        columns = st.columns(3)
        for position, (field, options) in enumerate(CATEGORY_OPTIONS.items()):
            with columns[position % 3]:
                record[field] = pick_category(field.replace("_", " "), options, clean_value(defaults.get(field)), f"{key_prefix}_{field}")
        numeric_columns = st.columns(4)
        for position, (field, (low, high)) in enumerate(NUMERIC_OPTIONAL_FIELDS.items()):
            with numeric_columns[position]:
                record[field] = int(st.number_input(field.replace("_", " "), min_value=low, max_value=high, value=min(max(to_int(defaults.get(field), low), low), high), key=f"{key_prefix}_{field}"))
    return record
def render_dashboard():
    data = load_dashboard_data()
    st.sidebar.header("Filters")
    gender = st.sidebar.multiselect("Gender", sorted(data["Gender"].unique()), default=sorted(data["Gender"].unique()))
    involvement = st.sidebar.multiselect("Parental Involvement", LEVELS, default=LEVELS)
    resources = st.sidebar.multiselect("Access to Resources", LEVELS, default=LEVELS)
    motivation = st.sidebar.multiselect("Motivation Level", LEVELS, default=LEVELS)
    filtered = data[data["Gender"].isin(gender) & data["Parental_Involvement"].isin(involvement) & data["Access_to_Resources"].isin(resources) & data["Motivation_Level"].isin(motivation)]
    if filtered.empty:
        st.warning("No students match the selected filters.")
        return
    st.subheader("Overall Statistics")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Students", f"{len(filtered):,}")
    col2.metric("Average Exam Score", f"{filtered['Exam_Score'].mean():.2f}", f"{filtered['Exam_Score'].mean() - data['Exam_Score'].mean():+.2f} vs all")
    col3.metric("Average Attendance", f"{filtered['Attendance'].mean():.2f}%", f"{filtered['Attendance'].mean() - data['Attendance'].mean():+.2f} vs all")
    col4.metric("Average Study Hours", f"{filtered['Hours_Studied'].mean():.2f}", f"{filtered['Hours_Studied'].mean() - data['Hours_Studied'].mean():+.2f} vs all")
    st.subheader("Visualizations")
    left, right = st.columns(2)
    with left:
        fig, ax = plt.subplots(figsize=(6, 4))
        gender_scores = filtered.groupby("Gender")["Exam_Score"].mean()
        bars = ax.bar(gender_scores.index, gender_scores.values, color=["#4C78A8", "#F58518"][:len(gender_scores)], width=0.55)
        ax.bar_label(bars, fmt="%.1f", padding=3)
        ax.set_ylim(0, gender_scores.max() * 1.15)
        ax.set_title("Average Exam Score by Gender")
        ax.set_xlabel("Gender")
        ax.set_ylabel("Average Exam Score")
        tidy_axes(ax)
        st.pyplot(fig)
        plt.close(fig)
    with right:
        fig, ax = plt.subplots(figsize=(6, 4))
        category_counts = filtered["Performance"].value_counts()
        category_counts = category_counts[category_counts > 0]
        ax.pie(category_counts.values, labels=category_counts.index, autopct="%1.1f%%", startangle=90, wedgeprops={"width": 0.45, "edgecolor": "white"}, pctdistance=0.78)
        ax.set_title("Students by Performance Category")
        st.pyplot(fig)
        plt.close(fig)
    left, right = st.columns(2)
    with left:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.hist(filtered["Exam_Score"], bins=20, color="#54A24B", edgecolor="white")
        ax.axvline(filtered["Exam_Score"].mean(), color="#333333", linestyle="--", linewidth=1)
        ax.set_title("Distribution of Exam Scores")
        ax.set_xlabel("Exam Score")
        ax.set_ylabel("Number of Students")
        tidy_axes(ax)
        st.pyplot(fig)
        plt.close(fig)
    with right:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.scatter(filtered["Hours_Studied"], filtered["Exam_Score"], alpha=0.4, color="#E45756", s=12)
        ax.set_title("Hours Studied vs Exam Score")
        ax.set_xlabel("Hours Studied")
        ax.set_ylabel("Exam Score")
        tidy_axes(ax)
        st.pyplot(fig)
        plt.close(fig)
    st.subheader("Key Factors")
    left, right = st.columns(2)
    with left:
        factor_strength = filtered[FACTOR_COLUMNS + ["Exam_Score"]].corr()["Exam_Score"].drop("Exam_Score").dropna().sort_values()
        if factor_strength.empty:
            st.info("Not enough variation in the selected students to measure factors.")
        else:
            fig, ax = plt.subplots(figsize=(6, 4))
            bars = ax.barh([name.replace("_", " ") for name in factor_strength.index], factor_strength.values, color="#4C78A8")
            ax.bar_label(bars, fmt="%.2f", padding=3)
            ax.set_title("Correlation with Exam Score")
            ax.set_xlabel("Correlation")
            tidy_axes(ax, "x")
            st.pyplot(fig)
            plt.close(fig)
    with right:
        teacher_scores = filtered.groupby("Teacher_Quality")["Exam_Score"].mean().reindex(LEVELS).dropna()
        fig, ax = plt.subplots(figsize=(6, 4))
        bars = ax.bar(teacher_scores.index, teacher_scores.values, color="#72B7B2", width=0.55)
        ax.bar_label(bars, fmt="%.1f", padding=3)
        ax.set_ylim(0, teacher_scores.max() * 1.15)
        ax.set_title("Average Exam Score by Teacher Quality")
        ax.set_xlabel("Teacher Quality")
        ax.set_ylabel("Average Exam Score")
        tidy_axes(ax)
        st.pyplot(fig)
        plt.close(fig)
    st.subheader("Average Exam Score by Parental Involvement")
    involvement_summary = filtered.groupby("Parental_Involvement", observed=True)["Exam_Score"].agg(["count", "mean"]).reindex(LEVELS).dropna()
    involvement_summary.columns = ["Students", "Average Exam Score"]
    involvement_summary["Average Exam Score"] = involvement_summary["Average Exam Score"].round(2)
    st.table(involvement_summary)
    st.subheader("Top 10 Students")
    top_students = filtered.nlargest(10, "Exam_Score")[["student_id", "Gender", "Hours_Studied", "Attendance", "Motivation_Level", "Exam_Score"]]
    st.dataframe(top_students, width="stretch", hide_index=True)
    st.subheader("Download Filtered Records")
    st.download_button("Download CSV", filtered.drop(columns="Performance").to_csv(index=False).encode("utf-8"), "filtered_students.csv", "text/csv")
def render_add_student():
    st.subheader("Add a New Student")
    with st.form("add_student_form"):
        new_record = render_student_form("add")
        submitted = st.form_submit_button("Add Student")
    if submitted:
        new_student_id = insert_student(new_record)
        st.cache_data.clear()
        st.success(f"Student added successfully with Student ID {new_student_id}.")
        st.balloons()
def render_view_students():
    st.subheader("Student Records")
    total_students = count_students()
    left, right = st.columns(2)
    page_size = left.selectbox("Rows per page", [10, 25, 50, 100], index=1)
    total_pages = max(1, -(-total_students // page_size))
    page_number = right.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)
    records = read_students_page(page_size, (int(page_number) - 1) * page_size)
    st.caption(f"Showing page {int(page_number)} of {total_pages} ({total_students:,} students in total)")
    st.dataframe(records, width="stretch", hide_index=True)
def render_update_student():
    st.subheader("Update a Student Record")
    student_id = st.number_input("Student ID to update", min_value=1, value=1, step=1, key="update_student_id")
    record = read_student(student_id)
    if record.empty:
        st.warning(f"No student found with Student ID {int(student_id)}.")
        return
    current_values = record.iloc[0].to_dict()
    with st.form(f"update_student_form_{int(student_id)}"):
        updated_record = render_student_form(f"update_{int(student_id)}", current_values)
        submitted = st.form_submit_button("Save Changes")
    if submitted:
        update_student(student_id, updated_record)
        st.cache_data.clear()
        st.success(f"Student ID {int(student_id)} updated successfully.")
        st.toast(f"Student {int(student_id)} updated")
        st.dataframe(read_student(student_id), width="stretch", hide_index=True)
def render_delete_student():
    st.subheader("Delete a Student Record")
    student_id = st.number_input("Student ID to delete", min_value=1, value=1, step=1, key="delete_student_id")
    record = read_student(student_id)
    if record.empty:
        st.warning(f"No student found with Student ID {int(student_id)}.")
        return
    st.dataframe(record, width="stretch", hide_index=True)
    confirmed = st.checkbox("I confirm that I want to permanently delete this student record", key=f"confirm_delete_{int(student_id)}")
    if st.button("Delete Student", type="primary", disabled=not confirmed):
        delete_student(student_id)
        st.cache_data.clear()
        st.success(f"Student ID {int(student_id)} deleted successfully.")
        st.toast(f"Student {int(student_id)} deleted")
def render_search_student():
    st.subheader("Search Student by ID")
    student_id = st.number_input("Student ID", min_value=1, value=1, step=1, key="search_student_id")
    if st.button("Search"):
        record = read_student(student_id)
        if record.empty:
            st.warning(f"No student found with Student ID {int(student_id)}.")
        else:
            st.success("Student record found.")
            data = load_dashboard_data()
            student = record.iloc[0]
            score = int(student["Exam_Score"])
            comparison = pd.DataFrame({"Student": [student[column] for column in COMPARISON_COLUMNS], "Average": [round(data[column].mean(), 2) for column in COMPARISON_COLUMNS]}, index=[column.replace("_", " ") for column in COMPARISON_COLUMNS])
            st.dataframe(record, width="stretch", hide_index=True)
            st.subheader("Compared with All Students")
            st.table(comparison)
            st.caption(f"This student scored higher than {(data['Exam_Score'] < score).mean() * 100:.0f}% of all students.")
            if score >= EXCELLENT_SCORE:
                st.balloons()
@st.cache_data
def load_raw_csv():
    return pd.read_csv(CSV_PATH)
def fill_missing_values(df):
    for column in df.columns:
        if df[column].isnull().sum() == 0:
            continue
        if pd.api.types.is_numeric_dtype(df[column]):
            df[column] = df[column].fillna(df[column].median())
        else:
            df[column] = df[column].fillna(df[column].mode()[0])
    return df
def add_new_columns(df):
    hours = df["Hours_Studied"].replace(0, np.nan)
    df["Study_Efficiency"] = (df["Exam_Score"] / hours).round(2)
    conditions = [
        df["Exam_Score"] >= 80,
        df["Exam_Score"] >= 60,
    ]
    labels = ["Excellent", "Good"]
    df["Performance_Category"] = np.select(conditions, labels, default="Needs Improvement")
    return df
def render_data_cleaning():
    st.subheader("Data Cleaning and New Columns")
    raw = load_raw_csv()
    st.markdown("**First 10 student records**")
    st.dataframe(raw.head(10), width="stretch", hide_index=True)
    st.markdown("**Dataset info**")
    st.dataframe(pd.DataFrame({"Data type": raw.dtypes.astype(str), "Non-null values": raw.notnull().sum()}), width="stretch")
    cleaned = fill_missing_values(raw.copy())
    st.markdown("**Missing values before and after cleaning**")
    missing = pd.DataFrame({"Before": raw.isnull().sum(), "After": cleaned.isnull().sum()})
    if missing["Before"].sum() == 0:
        st.success("The dataset has no missing values.")
    else:
        st.table(missing[missing["Before"] > 0])
    st.markdown("**Exam score and study hours statistics**")
    scores = cleaned["Exam_Score"].to_numpy()
    hours = cleaned["Hours_Studied"].to_numpy()
    first, second, third = st.columns(3)
    first.metric("Mean exam score", f"{np.mean(scores):.2f}")
    second.metric("Median exam score", f"{np.median(scores):.2f}")
    third.metric("Standard deviation", f"{np.std(scores):.2f}")
    first, second, third = st.columns(3)
    first.metric("Minimum hours studied", int(np.min(hours)))
    second.metric("Maximum hours studied", int(np.max(hours)))
    third.metric("Students scoring 80 or above", int(np.sum(scores >= 80)))
    final = add_new_columns(cleaned)
    st.markdown("**Data with new columns**")
    st.dataframe(final[["Hours_Studied", "Exam_Score", "Study_Efficiency", "Performance_Category"]].head(10), width="stretch", hide_index=True)
    st.markdown("**Performance category counts**")
    st.table(final["Performance_Category"].value_counts().rename("Students"))
    left, right = st.columns(2)
    if left.button(f"Save as {NEW_CSV_PATH}"):
        final.to_csv(NEW_CSV_PATH, index=False)
        st.success(f"New CSV file saved as {NEW_CSV_PATH}")
    right.download_button("Download CSV", final.to_csv(index=False).encode("utf-8"), NEW_CSV_PATH, "text/csv")
initialize_database()
st.title("Student Insights")
st.caption("Student performance dashboard, record management and data cleaning in one place.")
dashboard_tab, add_tab, view_tab, update_tab, delete_tab, search_tab, cleaning_tab = st.tabs(["Dashboard", "Add Student", "View Students", "Update Student", "Delete Student", "Search Student", "Data Cleaning"])
with dashboard_tab:
    render_dashboard()
with add_tab:
    render_add_student()
with view_tab:
    render_view_students()
with update_tab:
    render_update_student()
with delete_tab:
    render_delete_student()
with search_tab:
    render_search_student()
with cleaning_tab:
    render_data_cleaning()
