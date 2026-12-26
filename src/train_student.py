"""Train the student-side model. Run with: python -m src.train_student"""
from src import data_loader
from src.student_model import train_student_model


def main() -> None:
    try:
        if not data_loader.RAW_PATH.exists():
            data_loader.download_dataset()
        report = train_student_model(data_loader.load_data())
    except (RuntimeError, FileNotFoundError, ValueError) as error:
        raise SystemExit(f"Error: {error}")
    print(f"Selected: {report['best_model']}")
    for name, m in report["models"].items():
        test = m["test"]
        print(f"{name:20} CV RMSE {m['cv_RMSE']:.3f}  test MAE {test['MAE']:.3f} "
              f"RMSE {test['RMSE']:.3f}  R2 {test['R2']:.3f}")


if __name__ == "__main__":
    main()
