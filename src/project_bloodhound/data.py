"""Synthetic telemetry generation for the Bloodhound demo."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class BloodhoundDataset:
    """Container for demo telemetry tables."""

    maintainers: pd.DataFrame
    packages: pd.DataFrame
    commits: pd.DataFrame
    applications: pd.DataFrame
    deployments: pd.DataFrame


def _weighted_choice(rng: np.random.Generator, values: list[str], weights: list[float]) -> str:
    normalized = np.array(weights, dtype=float)
    normalized /= normalized.sum()
    return str(rng.choice(values, p=normalized))


def generate_synthetic_telemetry(seed: int = 7) -> BloodhoundDataset:
    """Build a realistic but safe supply-chain telemetry snapshot."""

    rng = np.random.default_rng(seed)

    maintainer_ids = [f"M{i:02d}" for i in range(1, 13)]
    maintainer_names = [
        "alice-k",
        "bruno-sec",
        "carla-dev",
        "deep-ops",
        "ember-labs",
        "farah-ai",
        "gavin-core",
        "hana-edge",
        "ivan-build",
        "jules-sre",
        "kora-net",
        "lina-ui",
    ]
    regions = ["US", "DE", "IN", "NL", "SG", "BR"]

    maintainers = pd.DataFrame(
        {
            "maintainer_id": maintainer_ids,
            "name": maintainer_names,
            "tenure_days": rng.integers(90, 2600, size=12),
            "signed_commit_ratio": np.round(rng.uniform(0.55, 1.0, size=12), 2),
            "night_commit_ratio": np.round(rng.uniform(0.05, 0.45, size=12), 2),
            "ownership_churn": np.round(rng.uniform(0.02, 0.60, size=12), 2),
            "region": rng.choice(regions, size=12),
        }
    )

    suspicious_maintainers = {"M03", "M08", "M11"}
    maintainers["is_watchlisted"] = maintainers["maintainer_id"].isin(suspicious_maintainers)
    maintainers.loc[maintainers["maintainer_id"].isin(suspicious_maintainers), "signed_commit_ratio"] = [0.58, 0.62, 0.55]
    maintainers.loc[maintainers["maintainer_id"].isin(suspicious_maintainers), "night_commit_ratio"] = [0.39, 0.44, 0.41]
    maintainers.loc[maintainers["maintainer_id"].isin(suspicious_maintainers), "ownership_churn"] = [0.46, 0.57, 0.52]

    package_names = [
        "authlib-core",
        "delta-parser",
        "orbit-cache",
        "stream-ops",
        "vector-sync",
        "build-helpers",
        "yaml-fast",
        "cloud-hooks",
        "telemetry-kit",
        "xeno-compress",
    ]
    package_ids = [f"P{i:02d}" for i in range(1, len(package_names) + 1)]

    package_maintainers = []
    for package_id in package_ids:
        lead = _weighted_choice(rng, maintainer_ids, [3 if mid not in suspicious_maintainers else 2 for mid in maintainer_ids])
        backup = _weighted_choice(rng, [mid for mid in maintainer_ids if mid != lead], [1] * 11)
        package_maintainers.append((package_id, lead, backup))

    packages = pd.DataFrame(
        {
            "package_id": package_ids,
            "package_name": package_names,
            "language": rng.choice(["Python", "Rust", "Go"], size=len(package_ids), p=[0.6, 0.25, 0.15]),
            "criticality": rng.choice(["low", "medium", "high", "critical"], size=len(package_ids), p=[0.1, 0.35, 0.35, 0.2]),
            "lead_maintainer_id": [row[1] for row in package_maintainers],
            "backup_maintainer_id": [row[2] for row in package_maintainers],
            "downstream_dependents": rng.integers(8, 300, size=len(package_ids)),
            "recent_release_count": rng.integers(1, 9, size=len(package_ids)),
        }
    )

    packages.loc[packages["package_name"].eq("xeno-compress"), ["lead_maintainer_id", "backup_maintainer_id", "criticality", "downstream_dependents"]] = [
        "M08",
        "M11",
        "critical",
        284,
    ]
    packages.loc[packages["package_name"].eq("build-helpers"), ["lead_maintainer_id", "backup_maintainer_id"]] = ["M03", "M09"]

    commit_rows = []
    anomaly_by_package: Dict[str, float] = {
        "authlib-core": 0.12,
        "delta-parser": 0.21,
        "orbit-cache": 0.16,
        "stream-ops": 0.18,
        "vector-sync": 0.20,
        "build-helpers": 0.63,
        "yaml-fast": 0.27,
        "cloud-hooks": 0.22,
        "telemetry-kit": 0.25,
        "xeno-compress": 0.91,
    }
    files_touched = {
        "authlib-core": ["auth.py", "tokens.py", "policy.py"],
        "delta-parser": ["parse.py", "schema.py", "lexer.py"],
        "orbit-cache": ["cache.py", "persist.py", "metrics.py"],
        "stream-ops": ["stream.py", "consumer.py", "queues.py"],
        "vector-sync": ["vector.py", "merge.py", "cli.py"],
        "build-helpers": ["build.py", "scripts.sh", "release.py"],
        "yaml-fast": ["yaml.py", "scanner.py", "validator.py"],
        "cloud-hooks": ["hooks.py", "worker.py", "authz.py"],
        "telemetry-kit": ["agent.py", "collector.py", "exporter.py"],
        "xeno-compress": ["lzma_wrap.c", "postinstall.py", "ci.sh"],
    }

    for package_name in package_names:
        package_id = packages.loc[packages["package_name"].eq(package_name), "package_id"].iloc[0]
        lead = packages.loc[packages["package_name"].eq(package_name), "lead_maintainer_id"].iloc[0]
        backup = packages.loc[packages["package_name"].eq(package_name), "backup_maintainer_id"].iloc[0]
        for index in range(10):
            maintainer = lead if index < 7 else backup
            anomaly = max(0.01, anomaly_by_package[package_name] + rng.normal(0, 0.07))
            privilege_escalation = float(np.clip(anomaly + rng.uniform(-0.05, 0.2), 0.0, 1.0))
            obfuscation = float(np.clip(anomaly + rng.uniform(-0.08, 0.25), 0.0, 1.0))
            blast_radius = int(rng.integers(1, 24) * (3 if package_name in {"build-helpers", "xeno-compress"} else 1))
            commit_rows.append(
                {
                    "commit_id": f"{package_id}-C{index + 1:02d}",
                    "package_id": package_id,
                    "package_name": package_name,
                    "maintainer_id": maintainer,
                    "commit_hour_utc": int(rng.integers(0, 24)),
                    "files_changed": ",".join(rng.choice(files_touched[package_name], size=2, replace=False)),
                    "lines_added": int(rng.integers(4, 420)),
                    "lines_deleted": int(rng.integers(0, 260)),
                    "signed": bool(rng.random() > 0.18 if maintainer in suspicious_maintainers else rng.random() > 0.04),
                    "ci_status": _weighted_choice(rng, ["passed", "flaky", "failed"], [0.74, 0.17, 0.09]),
                    "entropy_delta": round(float(np.clip(obfuscation + rng.uniform(-0.12, 0.18), 0.0, 1.0)), 2),
                    "privilege_escalation_signal": round(privilege_escalation, 2),
                    "obfuscation_signal": round(obfuscation, 2),
                    "blast_radius": blast_radius,
                    "anomaly_seed": round(float(anomaly), 2),
                }
            )

    commits = pd.DataFrame(commit_rows)
    commits.loc[commits["package_name"].eq("xeno-compress") & commits["commit_id"].str.endswith("10"), ["signed", "ci_status", "entropy_delta", "privilege_escalation_signal", "obfuscation_signal", "blast_radius", "files_changed"]] = [
        False,
        "passed",
        0.97,
        0.93,
        0.98,
        72,
        "lzma_wrap.c,postinstall.py",
    ]
    commits.loc[commits["package_name"].eq("build-helpers") & commits["commit_id"].str.endswith("08"), ["signed", "ci_status", "entropy_delta", "privilege_escalation_signal", "obfuscation_signal", "blast_radius", "files_changed"]] = [
        False,
        "flaky",
        0.84,
        0.76,
        0.82,
        51,
        "build.py,release.py",
    ]

    applications = pd.DataFrame(
        {
            "application_id": [f"A{i:02d}" for i in range(1, 7)],
            "application_name": [
                "payments-api",
                "identity-gateway",
                "grid-analytics",
                "partner-ingress",
                "fraud-batch",
                "fleet-console",
            ],
            "business_tier": ["critical", "critical", "high", "high", "medium", "medium"],
            "owner_team": ["finops", "platform", "energy-ai", "integrations", "risk", "ops"],
        }
    )

    deployments = pd.DataFrame(
        [
            ("A01", "authlib-core", "2.1.4"),
            ("A01", "xeno-compress", "4.0.2"),
            ("A02", "authlib-core", "2.1.4"),
            ("A02", "build-helpers", "1.6.0"),
            ("A03", "telemetry-kit", "3.5.1"),
            ("A03", "xeno-compress", "4.0.2"),
            ("A04", "delta-parser", "1.0.3"),
            ("A04", "cloud-hooks", "5.4.0"),
            ("A05", "build-helpers", "1.6.0"),
            ("A05", "yaml-fast", "0.8.1"),
            ("A06", "vector-sync", "7.2.3"),
            ("A06", "stream-ops", "2.9.0"),
        ],
        columns=["application_id", "package_name", "deployed_version"],
    ).merge(applications, on="application_id", how="left")

    return BloodhoundDataset(
        maintainers=maintainers,
        packages=packages,
        commits=commits,
        applications=applications,
        deployments=deployments,
    )
