# Python ETE

Python end-term exam work, built around the Student Performance Factors dataset.

## What's in here

- `q1.py` loads the CSV, fills missing values, prints a few stats with NumPy, adds `Study_Efficiency` and `Performance_Category` columns and saves the result to `StudentPerformanceFactors_New.csv`.
- `q2.py` is a Streamlit dashboard with sidebar filters (gender, parental involvement, resources, motivation) and charts of exam scores.
- `q3.py` is a Streamlit app backed by SQLite (`student_performance.db`) where you can add, view, update, delete and search students, plus a dashboard.
- `ete.py` is empty for now.

## Running it

```bash
pip install pandas numpy matplotlib streamlit

python q1.py
streamlit run q2.py
streamlit run q3.py
```

Run everything from this folder so the CSV and database paths resolve.
