"""Notebook-friendly visual helpers."""

from __future__ import annotations

from typing import Iterable

import matplotlib.pyplot as plt
import pandas as pd


def plot_top_commit_risks(commit_scores: pd.DataFrame, limit: int = 8):
    top = commit_scores.nlargest(limit, "commit_risk").sort_values("commit_risk")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(top["commit_id"], top["commit_risk"], color="#b91c1c")
    ax.set_title("Top Suspicious Commits")
    ax.set_xlabel("Risk Score")
    ax.set_ylabel("Commit")
    ax.set_xlim(0, 100)
    ax.grid(axis="x", alpha=0.25)
    return fig, ax


def plot_package_heatmap(package_scores: pd.DataFrame):
    plot_df = package_scores[["package_name", "package_risk"]].sort_values("package_risk", ascending=False)
    fig, ax = plt.subplots(figsize=(10, 1.8))
    ax.imshow([plot_df["package_risk"].to_numpy()], aspect="auto", cmap="OrRd", vmin=0, vmax=100)
    ax.set_xticks(range(len(plot_df)))
    ax.set_xticklabels(plot_df["package_name"], rotation=45, ha="right")
    ax.set_yticks([0])
    ax.set_yticklabels(["risk"])
    ax.set_title("Package Exposure Heatmap")
    return fig, ax


def styled_risk_table(frame: pd.DataFrame, columns: Iterable[str], risk_column: str = "risk"):
    display_frame = frame.loc[:, list(columns)].copy()
    if risk_column in display_frame.columns:
        return display_frame.style.background_gradient(subset=[risk_column], cmap="OrRd").format({risk_column: "{:.1f}"})
    return display_frame.style
