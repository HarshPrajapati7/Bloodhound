"""Risk scoring logic for suspicious maintainers, packages, and commits."""

from __future__ import annotations

import pandas as pd


CRITICALITY_WEIGHTS = {"low": 0.20, "medium": 0.45, "high": 0.72, "critical": 0.95}
BUSINESS_TIER_WEIGHTS = {"medium": 0.45, "high": 0.70, "critical": 0.92}


def score_maintainers(maintainers: pd.DataFrame) -> pd.DataFrame:
    scored = maintainers.copy()
    scored["maintainer_risk"] = (
        100
        * (
            0.35 * (1 - scored["signed_commit_ratio"])
            + 0.25 * scored["night_commit_ratio"]
            + 0.25 * scored["ownership_churn"]
            + 0.15 * scored["is_watchlisted"].astype(int)
        )
    ).round(1)
    scored["risk_band"] = pd.cut(
        scored["maintainer_risk"],
        bins=[-1, 25, 45, 65, 100],
        labels=["low", "guarded", "high", "critical"],
    )
    return scored.sort_values("maintainer_risk", ascending=False)


def score_packages(packages: pd.DataFrame, maintainer_scores: pd.DataFrame) -> pd.DataFrame:
    maintainers = maintainer_scores[["maintainer_id", "maintainer_risk"]]
    scored = packages.merge(
        maintainers.rename(
            columns={
                "maintainer_id": "lead_maintainer_id",
                "maintainer_risk": "lead_maintainer_risk",
            }
        ),
        on="lead_maintainer_id",
        how="left",
    )
    scored = scored.merge(
        maintainers.rename(
            columns={
                "maintainer_id": "backup_maintainer_id",
                "maintainer_risk": "backup_maintainer_risk",
            }
        ),
        on="backup_maintainer_id",
        how="left",
    )
    scored["criticality_weight"] = scored["criticality"].map(CRITICALITY_WEIGHTS)
    dependents_factor = (scored["downstream_dependents"] / scored["downstream_dependents"].max()).clip(0, 1)
    releases_factor = (scored["recent_release_count"] / scored["recent_release_count"].max()).clip(0, 1)
    scored["package_risk"] = (
        100
        * (
            0.45 * scored["criticality_weight"]
            + 0.30 * (scored["lead_maintainer_risk"] / 100)
            + 0.10 * (scored["backup_maintainer_risk"] / 100)
            + 0.10 * dependents_factor
            + 0.05 * releases_factor
        )
    ).round(1)
    return scored.sort_values("package_risk", ascending=False)


def score_commits(commits: pd.DataFrame, maintainer_scores: pd.DataFrame, package_scores: pd.DataFrame) -> pd.DataFrame:
    scored = commits.copy()
    scored = scored.merge(
        maintainer_scores[["maintainer_id", "maintainer_risk"]],
        on="maintainer_id",
        how="left",
    )
    scored = scored.merge(
        package_scores[["package_id", "package_risk", "criticality"]],
        on="package_id",
        how="left",
    )
    ci_penalty = scored["ci_status"].map({"passed": 0.15, "flaky": 0.45, "failed": 0.75})
    signed_penalty = (~scored["signed"]).astype(int)
    scored["commit_risk"] = (
        100
        * (
            0.22 * (scored["maintainer_risk"] / 100)
            + 0.23 * (scored["package_risk"] / 100)
            + 0.18 * scored["entropy_delta"]
            + 0.18 * scored["privilege_escalation_signal"]
            + 0.09 * scored["obfuscation_signal"]
            + 0.05 * ci_penalty
            + 0.05 * signed_penalty
        )
    ).round(1)
    scored["risk_band"] = pd.cut(
        scored["commit_risk"],
        bins=[-1, 35, 55, 75, 100],
        labels=["low", "guarded", "high", "critical"],
    )
    return scored.sort_values("commit_risk", ascending=False)


def score_application_exposure(
    deployments: pd.DataFrame, package_scores: pd.DataFrame, commit_scores: pd.DataFrame
) -> pd.DataFrame:
    latest_commit_risk = (
        commit_scores.sort_values(["package_name", "commit_risk"], ascending=[True, False])
        .groupby("package_name", as_index=False)
        .first()[["package_name", "commit_risk"]]
        .rename(columns={"commit_risk": "peak_commit_risk"})
    )
    scored = deployments.merge(
        package_scores[["package_name", "package_risk", "criticality"]],
        on="package_name",
        how="left",
    ).merge(latest_commit_risk, on="package_name", how="left")
    scored["business_weight"] = scored["business_tier"].map(BUSINESS_TIER_WEIGHTS)
    scored["application_exposure_risk"] = (
        100
        * (
            0.45 * scored["business_weight"]
            + 0.30 * (scored["package_risk"] / 100)
            + 0.25 * (scored["peak_commit_risk"] / 100)
        )
    ).round(1)
    return scored.sort_values("application_exposure_risk", ascending=False)
