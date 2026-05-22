"""Containment and quarantine workflow simulation."""

from __future__ import annotations

import pandas as pd


def build_compromise_graph(
    commit_scores: pd.DataFrame, package_scores: pd.DataFrame, deployments: pd.DataFrame
) -> pd.DataFrame:
    hot_commits = commit_scores.loc[commit_scores["commit_risk"] >= 70].copy()
    hot_packages = package_scores[["package_id", "package_name", "package_risk", "criticality"]]

    package_edges = hot_commits.merge(hot_packages, on=["package_id", "package_name", "criticality"], how="left")
    package_edges["source_type"] = "maintainer"
    package_edges["target_type"] = "package"
    package_edges["source"] = package_edges["maintainer_id"]
    package_edges["target"] = package_edges["package_name"]
    package_edges["edge_reason"] = "suspicious commit path"
    package_edges["edge_risk"] = package_edges["commit_risk"]

    app_edges = hot_commits[["commit_id", "package_name", "commit_risk"]].merge(
        deployments[["application_name", "package_name", "business_tier"]],
        on="package_name",
        how="left",
    )
    app_edges["source_type"] = "package"
    app_edges["target_type"] = "application"
    app_edges["source"] = app_edges["package_name"]
    app_edges["target"] = app_edges["application_name"]
    app_edges["edge_reason"] = "deployment exposure"
    app_edges["edge_risk"] = app_edges["commit_risk"]

    edges = pd.concat(
        [
            package_edges[["source_type", "source", "target_type", "target", "edge_reason", "edge_risk", "commit_id"]],
            app_edges[["source_type", "source", "target_type", "target", "edge_reason", "edge_risk", "commit_id"]],
        ],
        ignore_index=True,
    ).sort_values("edge_risk", ascending=False)

    return edges


def create_quarantine_plan(
    commit_scores: pd.DataFrame, package_scores: pd.DataFrame, app_exposure: pd.DataFrame
) -> pd.DataFrame:
    top_commits = commit_scores.loc[commit_scores["commit_risk"] >= 70].copy()
    top_commit_ids = set(top_commits["commit_id"])
    package_set = set(top_commits["package_name"])

    actions = []
    for _, commit in top_commits.iterrows():
        actions.append(
            {
                "priority": "P0",
                "asset_type": "commit",
                "asset_name": commit["commit_id"],
                "recommended_action": "Freeze artifact promotion and revoke release token",
                "rationale": f"{commit['package_name']} commit shows obfuscation {commit['obfuscation_signal']:.2f} and privilege escalation {commit['privilege_escalation_signal']:.2f}",
                "risk": commit["commit_risk"],
            }
        )

    impacted_packages = package_scores.loc[package_scores["package_name"].isin(package_set)]
    for _, package in impacted_packages.iterrows():
        actions.append(
            {
                "priority": "P0" if package["criticality"] == "critical" else "P1",
                "asset_type": "package",
                "asset_name": package["package_name"],
                "recommended_action": "Pin last known-good version and fork into trusted registry namespace",
                "rationale": f"Package risk {package['package_risk']:.1f} with {package['criticality']} criticality",
                "risk": package["package_risk"],
            }
        )

    impacted_apps = app_exposure.loc[app_exposure["package_name"].isin(package_set)].drop_duplicates(
        subset=["application_name", "package_name"]
    )
    for _, app in impacted_apps.iterrows():
        actions.append(
            {
                "priority": "P0" if app["application_exposure_risk"] >= 80 else "P1",
                "asset_type": "application",
                "asset_name": app["application_name"],
                "recommended_action": "Quarantine deployment ring and route to known-safe fallback image",
                "rationale": f"Exposure through {app['package_name']} in {app['business_tier']} workload",
                "risk": app["application_exposure_risk"],
            }
        )

    plan = pd.DataFrame(actions).sort_values(["priority", "risk"], ascending=[True, False]).reset_index(drop=True)
    plan["workflow_state"] = plan["priority"].map({"P0": "auto-executed", "P1": "human-review"})
    plan["rewrite_patch_stub"] = plan["asset_type"].map(
        {
            "commit": "replace suspicious loader path with signed baseline",
            "package": "mirror dependency into trusted internal package feed",
            "application": "deploy safe image and regenerate SBOM attestation",
        }
    )
    plan["contains_commit"] = plan["asset_name"].isin(top_commit_ids)
    return plan


def create_cicd_timeline(quarantine_plan: pd.DataFrame) -> pd.DataFrame:
    events = [
        ("00.00s", "Detection", "Anomaly spike crosses autonomous containment threshold"),
        ("00.18s", "Scoring", "Commit, maintainer, and package risks recalculated"),
        ("00.42s", "Isolation", "Malicious package promotion disabled in CI/CD registry"),
        ("00.63s", "Rewrite", "Safe fallback dependency manifest generated"),
        ("00.88s", "Deployment", "Known-good image rollout started for affected applications"),
        ("01.10s", "Attestation", "SBOM and containment evidence emitted for audit trail"),
    ]
    timeline = pd.DataFrame(events, columns=["offset", "stage", "description"])
    timeline["high_priority_actions"] = int((quarantine_plan["priority"] == "P0").sum())
    return timeline
