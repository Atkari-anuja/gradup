"""EDA and evaluation figures."""
from pathlib import Path

import matplotlib.pyplot as plt
import seaborn as sns

from src.preprocessing import TARGET


def grade_distribution(data):
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.histplot(data[TARGET], discrete=True, ax=ax)
    ax.set(title="Final grade distribution", xlabel="G3")
    return fig


def correlation_heatmap(data):
    fig, ax = plt.subplots(figsize=(11, 9))
    numeric = data.drop(columns=["G1", "G2"], errors="ignore").select_dtypes("number")
    sns.heatmap(numeric.corr(), cmap="vlag", center=0, ax=ax)
    ax.set_title("Correlation of numeric variables")
    return fig


def grade_by_group(data):
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    for ax, column in zip(axes.flat, ["studytime", "failures", "higher", "goout"]):
        sns.boxplot(data=data, x=column, y=TARGET, ax=ax)
        ax.set_title(f"G3 by {column}")
    return fig


def predicted_vs_actual(actual, predicted):
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.scatter(actual, predicted, alpha=0.6)
    ax.plot([0, 20], [0, 20], "k--")
    ax.set(title="Predicted vs actual (test set)", xlabel="Actual G3", ylabel="Predicted G3")
    return fig


def importance_chart(table, top: int = 12):
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(data=table.head(top), x="importance", y="feature", ax=ax)
    ax.set(title="Permutation importance", xlabel="Increase in RMSE when shuffled")
    return fig


def save_figure(fig, path: Path) -> None:
    """Write a figure to disk and release its memory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
