# Semester forecast

## Dataset
Public sources searched (December 2026) lacked subject-wise test marks alongside attendance,
revision, syllabus progress, practice and exam outcomes. For example, Mendeley
`dc3797vf3t` and `5b82ytz489` have CGPA and attendance fields but no subject tests.
No external dataset is used and no records are fabricated.

## Ranges
- **Now:** 80% Student-t prediction interval per subject: mean ± t × s × √(1+1/n), 3+ tests,
  clipped to 0-100. It assumes comparable, independent tests. Its coverage has **not** been
  validated. Habits and previous results do not move it.
- **Semester:** average of subject lower and upper ends, equal weights.
- **CGPA:** that percentage range times the student's previous CGPA / percentage. A conversion.

## ML model
`python -m src.train_forecast` uses consented real results (100+ rows, 30+ students).
Students are split into train, calibration and test groups. Linear Regression, Random Forest and
Gradient Boosting are tuned with grouped 5-fold CV. Intervals are split conformal (80%).
It reports MAE, MSE, RMSE, R², coverage and width, and saves only if it beats both a mean
baseline and the student's test average. Targets are never features.
Coverage can differ for new colleges or courses. Exploratory analysis and feature selection
should be done once real records exist.

Get informed consent before collecting results, including guardian consent for minors.
