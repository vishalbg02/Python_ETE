# Python ETE

Python ETE exam work. The Student Performance Factors dataset was provided for the exam.

- `q1.py` cleans the data and adds a couple of new columns
- `q2.py` dashboard with filters and charts (Streamlit)
- `q3.py` student records app on SQLite, with add / update / delete / search

You need `StudentPerformanceFactors.csv` in the same folder (it's not in the repo).

```
pip install pandas numpy matplotlib streamlit
python q1.py
streamlit run q2.py
streamlit run q3.py
```
