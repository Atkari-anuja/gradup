# GradUP: Student Performance Predictor

*Your Grades. Your Growth. Your Future.*

**Live demo:** https://gradup-performance-predictor.streamlit.app/

## Admin
Dashboard, Students, Analytics, Dataset & Model and Reports pages, all view and download only.
Admin records are read through a read-only SQLite connection.

Login is read from `.streamlit/secrets.toml` (ignored by Git), or the host's secrets settings:

```toml
ADMIN_USERNAME = "your-admin-name"
ADMIN_PASSWORD_HASH = "value from: python -c \"from src.auth import hash_password; print(hash_password('your password'))\""
```

Students can download a PDF of each prediction. Admins can download PDF reports.
`python -m src.reset_students` deletes all student data after confirmation and keeps a backup.

## Prediction (current version)
**Predict My Score** estimates each subject's mark out of 100.

- **Data:** UCI Student Performance, maths and Portuguese files (CC BY 4.0). Rows with G3 = 0 are excluded.
- **Features:** average of term grades G1 and G2, their change, and weekly study time. **Target:** G3.
- **Models:** Linear Regression, Random Forest and Gradient Boosting, chosen by grouped 5-fold CV.
  The same pupil never appears in two splits.
- **Ranges:** 80% conformalized quantile regression.
- **Metrics:** `python -m src.train_forecast` writes MAE, RMSE, R², coverage and width to
  `reports/subject_model_metrics.json` (also runs on the first prediction).
- **Not model inputs:** previous semester results, syllabus, attendance, revision and practice.
  The dataset does not support them; they drive targets and advice.
- **Limits:** school term grades stand in for your tests, so ranges may not hold for college subjects.
- **CGPA:** demo formula, percentage / 9.5, capped at 10.

The sections below describe earlier versions where they differ.

## Student side (earlier)
- Login and signup pages, splash screen, and one-time profile setup.
- Sidebar: Dashboard, Graph, Tasks, Profile. Pink, yellow and blue neo-brutalist style.
- Predict My Score with a fresh form, result, target comparison, suggestions and history.
- Database: new `tasks` and `avatars` tables; profile JSON gains the new fields.

### Student model
`python -m src.train_student` (also runs automatically on the first prediction) trains on four
inputs: previous marks (dataset **G1**, the first-period grade, used as a proxy), weekly study time,
internet access and parents' education (10th=2, 12th=3, Graduation/PhD=4). G2 is excluded.
Metrics are written to `reports/student_model_metrics.json`. Sleep, practice tests, revisions,
exercise and target only shape suggestions; free-text school and jobs are not model inputs.
The 30-feature model and its results below are unchanged and are shown on the admin side.
Because it uses G1, the student model's scores are not comparable with the original model's.

## GradUP features
- Splash screen and Student/Admin role selection.
- Student accounts (salted scrypt hashes, unique emails, temporary lockout) stored in SQLite.
- A one-time static profile, and a blank form for changing details at every prediction.
- Dashboard, predicted score out of 10 with letter grade, tailored study tips and history.
- Admin login, with dataset and model views.

**Scoring:** the model predicts G3 on 0–20; GradUP divides by 2.
A: 9–10, B: 8 to below 9, C: 7 to below 8, D: 5 to below 7, F: below 5.
It is a predicted maths score, not a CGPA.


## Admin setup
No credentials are stored in the code. Run `python -m src.setup_admin`, or set `ADMIN_USERNAME`
and `ADMIN_PASSWORD` before the first visit to the admin login.

## Accounts and deployment
- Data is stored in `data/gradup.db` (ignored by Git). Set `GRADUP_DB` to change the location.
- Refreshing the browser logs you out. Email ownership is not verified and there is no password reset.
- To deploy, the model file must be present (`git add -f models/best_model.joblib`) and the same
  scikit-learn version installed. Hosts with temporary disks, such as Streamlit Community Cloud,
  can lose the SQLite database; use persistent storage for real accounts.
- Use HTTPS, tell students what is stored, and get consent where minors are involved.

Predicts a secondary-school student's final maths grade (G3, 0–20) from demographic,
family, school and behavioural information, **without** the earlier grades G1 and G2.

## Objectives
- Compare regression models fairly and report honest results.
- Explain which inputs the chosen model relies on.
- Flag students who may benefit from extra support.

## Features and stack
Data cleaning, EDA, feature engineering, five-fold cross-validation, permutation
importance, a saved scikit-learn pipeline, risk categories, a Streamlit dashboard and tests.

Python, pandas, NumPy, Matplotlib, Seaborn, Plotly, scikit-learn, Streamlit, Joblib, pytest.

## Dataset
[UCI Student Performance](https://archive.ics.uci.edu/dataset/320/student+performance)
(P. Cortez, 2008, DOI 10.24432/C5TG7T, CC BY 4.0). `student-mat.csv` holds 395 students
from two Portuguese schools, with 30 input attributes plus G1, G2 and G3.
It is downloaded on first training and is not committed.

## Structure
```
app.py               GradUP entry point and routing
ui/                  Theme, login, student and admin pages
src/auth.py          Signup, login, admin
src/database.py      SQLite schema
src/student_service.py  Profiles, predictions, history
src/recommendations.py  Study advice
data/raw, processed  Input and cleaned data
notebooks/           EDA and experiments
src/data_loader.py   Download, load, clean
src/preprocessing.py Schema, feature engineering, transformer
src/train.py         Comparison, selection, artifacts
src/evaluate.py      Metrics and importance
src/predict.py       Validation, prediction, risk
src/visualization.py Figures
models/, reports/    Generated model, metrics, figures
tests/               Pytest suite
```

## ML workflow
1. Clean: check columns, trim text, drop duplicates and invalid targets. Zero grades are kept.
2. Engineer: `parent_edu`, `total_alcohol`, `support_count`.
3. Preprocess inside the pipeline (median/mode imputation, scaling, one-hot), so folds do not leak.
4. Split 80/20 with seed 42.
5. Compare Linear Regression, Decision Tree, Random Forest and Gradient Boosting, plus a
   mean baseline, using 5-fold CV on the training split.
6. Select the lowest CV RMSE (the test set plays no part in selection).
7. Evaluate with MAE, MSE, RMSE and R², then compute permutation importance.

## Results
Training replaces this block with your measured values.

<!-- RESULTS:START -->
_Not yet generated. Run `python -m src.train`._
<!-- RESULTS:END -->

## Setup and run
Requires Python 3.10 or newer. Run commands from the project root.
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.train                # downloads data, trains, writes reports
pytest
python -m src.train_student
python -m src.setup_admin
streamlit run app.py
python -m src.predict              # example prediction
jupyter notebook notebooks/
```
Offline: copy `student-mat.csv` to `data/raw/` before training.

## Example prediction
```python
from src.predict import default_student, predict_student

student = default_student() | {"studytime": 3, "failures": 1, "absences": 10}
print(predict_student(student))  # keys: grade, category, risk
```

## Risk categories
| Predicted G3 | Category | Risk |
|---|---|---|
| below 10 | Below pass mark | High |
| 10 to below 12 | Satisfactory | Medium |
| 12 to below 14 | Satisfactory | Low |
| 14 to below 16 | Good | Low |
| 16 to 20 | Excellent | Low |

These thresholds are project heuristics, not validated intervention criteria.

## Screenshots
None are included yet. After running the app, save captures in `reports/figures/` and link
them here.

## Limitations
- The data is small, old and from two schools, so it may not transfer elsewhere.
- Without G1 and G2, expect weak predictive power. Check the results against the baseline.
- Sensitive attributes such as sex, family status and alcohol use are inputs. Audit for
  bias before any real use, and do not make high-stakes decisions with this model.
- Absences must cover the school year, so this is not necessarily an early-warning model.
- Importance is not causation.

## Future improvements
Hyperparameter tuning with nested CV, prediction intervals, fairness audits, SHAP
explanations, a smaller input form and CI.

## License
Code: MIT. Dataset: CC BY 4.0.
