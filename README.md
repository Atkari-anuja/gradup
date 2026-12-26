# GradUP: Student Performance Predictor

*Your Grades. Your Growth. Your Future.*

**Live demo:** https://gradup-performance-predictor.streamlit.app/
(demo data only; accounts may reset when the app restarts)

GradUP is a web app that helps students estimate their exam performance and see where to improve. Students enter subject-wise test marks and study habits, and receive a predicted mark range for each subject, an expected semester percentage, a demo CGPA and study suggestions.

## Features

**Students**
- Signup, login and one-time profile setup
- Subjects with any number of test marks, and score trends
- Predicted mark ranges, target comparison and recommendations
- Prediction history, charts and task list
- Downloadable PDF result reports

**Admin (view only)**
- Student statistics and individual records
- Prediction analytics, dataset and model details
- Individual and overall PDF reports

## Machine learning

| Item | Detail |
|---|---|
| Data | [UCI Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance), maths and Portuguese files (P. Cortez, CC BY 4.0) |
| Inputs | Average of term grades G1 and G2, their change, weekly study time |
| Target | Final grade G3 (rows with G3 = 0 excluded) |
| Models compared | Linear Regression, Random Forest, Gradient Boosting |
| Selection | Grouped 5-fold cross-validation, so a student never appears in two splits |
| Ranges | 80% conformalized quantile regression |

### Results
Linear Regression was selected. On students held out from training:

| MAE | RMSE | R² |
|---|---|---|
| 0.711 | 0.945 | 0.891 |

MAE and RMSE are on the dataset's 0–20 scale (about 3.6 and 4.7 marks out of 100).

### Limitations
- The data comes from two Portuguese secondary schools, so results may not apply to college students.
- School term grades stand in for the test marks entered in the app.
- Previous semester results, attendance, syllabus progress, revision and practice questions do **not** change the predicted marks. They are used for targets and advice.
- The CGPA is a demo formula (percentage ÷ 9.5, capped at 10).
- Predictions are estimates, not guarantees.

## Built with
Python, Streamlit, scikit-learn, pandas, Plotly, SQLite, ReportLab and pytest.

## Run locally
Requires Python 3.10 or newer.

```bash
git clone https://github.com/Atkari-anuja/gradup.git
cd gradup
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.train_forecast       # downloads the data and trains the model
streamlit run app.py
```

Run the tests with `pytest`. They use synthetic data only.

### Admin login
Create `.streamlit/secrets.toml` (ignored by Git):

```toml
ADMIN_USERNAME = "your-admin-name"
ADMIN_PASSWORD_HASH = "your-password-hash"
```

Generate the hash with:

```bash
python -c "from src.auth import hash_password; print(hash_password('your-password'))"
```

## Project structure
```
app.py       Entry point and routing
ui/          Student and admin pages, theme
src/         Authentication, database, models, reports
tests/       Automated tests
notebooks/   Exploration of the maths dataset
```

The repository also contains an earlier 30-feature maths model (`python -m src.train`), which admins can view under Dataset & Model.

## Data and privacy
Accounts and records are stored in a local SQLite database. There is no email verification or password reset. On hosts with temporary storage, such as Streamlit Community Cloud, data can be lost on restart.

## License
Code: MIT. Dataset: CC BY 4.0.
