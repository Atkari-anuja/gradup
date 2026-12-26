"""Train the subject mark model: python -m src.train_forecast"""
import json

from src.forecast_model import load_records, train


def main() -> None:
    try:
        report = train(load_records())
    except (RuntimeError, ValueError, KeyError) as error:
        raise SystemExit(f"Error: {error}")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
