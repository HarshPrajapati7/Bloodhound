"""End-to-end Bloodhound orchestration."""

from __future__ import annotations

from typing import Dict

import pandas as pd

from .data import BloodhoundDataset, generate_synthetic_telemetry
from .scoring import score_application_exposure, score_commits, score_maintainers, score_packages
from .workflow import build_compromise_graph, create_cicd_timeline, create_quarantine_plan


def run_bloodhound_pipeline(seed: int = 7) -> Dict[str, pd.DataFrame | BloodhoundDataset]:
    dataset = generate_synthetic_telemetry(seed=seed)
    maintainer_scores = score_maintainers(dataset.maintainers)
    package_scores = score_packages(dataset.packages, maintainer_scores)
    commit_scores = score_commits(dataset.commits, maintainer_scores, package_scores)
    app_exposure = score_application_exposure(dataset.deployments, package_scores, commit_scores)
    compromise_graph = build_compromise_graph(commit_scores, package_scores, dataset.deployments)
    quarantine_plan = create_quarantine_plan(commit_scores, package_scores, app_exposure)
    cicd_timeline = create_cicd_timeline(quarantine_plan)

    summary = pd.DataFrame(
        [
            ("maintainers_scored", len(maintainer_scores)),
            ("packages_scored", len(package_scores)),
            ("commits_analyzed", len(commit_scores)),
            ("critical_commits", int((commit_scores["commit_risk"] >= 75).sum())),
            ("packages_flagged", int((package_scores["package_risk"] >= 70).sum())),
            ("applications_impacted", int(app_exposure.loc[app_exposure["application_exposure_risk"] >= 75, "application_name"].nunique())),
        ],
        columns=["metric", "value"],
    )

    return {
        "dataset": dataset,
        "maintainer_scores": maintainer_scores,
        "package_scores": package_scores,
        "commit_scores": commit_scores,
        "application_exposure": app_exposure,
        "compromise_graph": compromise_graph,
        "quarantine_plan": quarantine_plan,
        "cicd_timeline": cicd_timeline,
        "summary": summary,
    }
