import numpy as np
import pandas as pd
def load_data(file_path):
    return pd.read_csv(file_path)
def fill_missing_values(df):
    for column in df.columns:
        if df[column].isnull().sum() == 0:
            continue
        if pd.api.types.is_numeric_dtype(df[column]):
            df[column] = df[column].fillna(df[column].median())
        else:
            df[column] = df[column].fillna(df[column].mode()[0])
    return df
def show_score_stats(df):
    scores = df["Exam_Score"].to_numpy()
    hours = df["Hours_Studied"].to_numpy()
    print("Mean exam score:", np.mean(scores))
    print("Median exam score:", np.median(scores))
    print("Standard deviation of exam score:", np.std(scores))
    print("Minimum hours studied:", np.min(hours))
    print("Maximum hours studied:", np.max(hours))
    print("Students scoring 80 or above:", np.sum(scores >= 80))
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
def save_data(df, file_path):
    df.to_csv(file_path, index=False)
def main():
    df = load_data("StudentPerformanceFactors.csv")
    print("First 10 student records")
    print(df.head(10))
    print("\nDataset info")
    df.info()
    print("\nMissing values before cleaning")
    print(df.isnull().sum())
    df = fill_missing_values(df)
    print("\nMissing values after cleaning")
    print(df.isnull().sum())
    print("\nExam score and study hours statistics")
    show_score_stats(df)
    df = add_new_columns(df)
    print("\nData with new columns")
    print(df[["Hours_Studied", "Exam_Score", "Study_Efficiency", "Performance_Category"]].head(10))
    print("\nPerformance category counts")
    print(df["Performance_Category"].value_counts())
    save_data(df, "StudentPerformanceFactors_New.csv")
    print("\nNew CSV file saved as StudentPerformanceFactors_New.csv")
main()