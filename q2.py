import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
st.set_page_config(page_title="Student Performance Dashboard", layout="wide")
@st.cache_data
def load_data():
    df = pd.read_csv("StudentPerformanceFactors.csv")
    df["Performance"] = pd.cut(df["Exam_Score"], bins=[0, 64, 69, 74, 200], labels=["Low (below 65)", "Average (65-69)", "Good (70-74)", "Excellent (75+)"])
    return df
data = load_data()
st.title("Student Performance Dashboard")
st.sidebar.header("Filters")
gender = st.sidebar.multiselect("Gender", sorted(data["Gender"].unique()), default=sorted(data["Gender"].unique()))
involvement = st.sidebar.multiselect("Parental Involvement", ["Low", "Medium", "High"], default=["Low", "Medium", "High"])
resources = st.sidebar.multiselect("Access to Resources", ["Low", "Medium", "High"], default=["Low", "Medium", "High"])
motivation = st.sidebar.multiselect("Motivation Level", ["Low", "Medium", "High"], default=["Low", "Medium", "High"])
filtered = data[data["Gender"].isin(gender) & data["Parental_Involvement"].isin(involvement) & data["Access_to_Resources"].isin(resources) & data["Motivation_Level"].isin(motivation)]
if filtered.empty:
    st.warning("No students match the selected filters.")
    st.stop()
st.subheader("Overall Statistics")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Students", f"{len(filtered):,}")
col2.metric("Average Exam Score", f"{filtered['Exam_Score'].mean():.2f}")
col3.metric("Average Attendance", f"{filtered['Attendance'].mean():.2f}%")
col4.metric("Average Study Hours", f"{filtered['Hours_Studied'].mean():.2f}")
st.subheader("Visualizations")
left, right = st.columns(2)
with left:
    fig, ax = plt.subplots(figsize=(6, 4))
    gender_scores = filtered.groupby("Gender")["Exam_Score"].mean()
    ax.bar(gender_scores.index, gender_scores.values, color=["#4C78A8", "#F58518"][:len(gender_scores)])
    ax.set_title("Average Exam Score by Gender")
    ax.set_xlabel("Gender")
    ax.set_ylabel("Average Exam Score")
    st.pyplot(fig)
    plt.close(fig)
with right:
    fig, ax = plt.subplots(figsize=(6, 4))
    counts = filtered["Performance"].value_counts()
    counts = counts[counts > 0]
    ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90)
    ax.set_title("Students by Performance Category")
    st.pyplot(fig)
    plt.close(fig)
left, right = st.columns(2)
with left:
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(filtered["Exam_Score"], bins=20, color="#54A24B", edgecolor="white")
    ax.set_title("Distribution of Exam Scores")
    ax.set_xlabel("Exam Score")
    ax.set_ylabel("Number of Students")
    st.pyplot(fig)
    plt.close(fig)
with right:
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(filtered["Hours_Studied"], filtered["Exam_Score"], alpha=0.4, color="#E45756", s=12)
    ax.set_title("Hours Studied vs Exam Score")
    ax.set_xlabel("Hours Studied")
    ax.set_ylabel("Exam Score")
    st.pyplot(fig)
    plt.close(fig)
st.subheader("Average Exam Score by Parental Involvement")
summary = filtered.groupby("Parental_Involvement")["Exam_Score"].agg(["count", "mean"]).reindex(["Low", "Medium", "High"]).dropna()
summary.columns = ["Students", "Average Exam Score"]
summary["Average Exam Score"] = summary["Average Exam Score"].round(2)
st.table(summary)
st.subheader("Download Filtered Records")
st.download_button("Download CSV", filtered.drop(columns="Performance").to_csv(index=False).encode("utf-8"), "filtered_students.csv", "text/csv")