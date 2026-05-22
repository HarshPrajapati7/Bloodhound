# Project Bloodhound

## Abstract

Project Bloodhound presents a notebook-centered simulation of an autonomous supply chain defense system for software delivery environments. The project studies how suspicious maintainer activity, anomalous commit behavior, and risky dependency propagation can be fused into a single analytical workflow for early compromise detection. The implementation is designed as a research-oriented prototype that demonstrates dependency risk scoring, compromise path reconstruction, and automated containment planning over synthetic development telemetry.

## Problem Statement

Modern software supply chains rely on large dependency graphs, distributed maintainer trust, and high-frequency delivery pipelines. These conditions create opportunities for subtle, long-horizon compromise strategies in which malicious changes can be introduced through maintainers, transitive packages, or pipeline artifacts. The objective of Project Bloodhound is to model a defensive agent that identifies such patterns before compromised components are promoted into production.

## System Design

The prototype is organized around four stages:

1. Synthetic telemetry generation for maintainers, commits, packages, and deployment events.
2. Multi-factor risk scoring across maintainers, repositories, and dependencies.
3. Construction of a compromise graph to identify probable paths of propagation.
4. Generation of quarantine and containment recommendations suitable for CI/CD review.

The implementation emphasizes transparent analysis over opaque automation. Each stage produces intermediate artifacts that can be inspected directly in Python or through the accompanying notebook.

## Repository Structure

- `src/project_bloodhound/` contains data generation, scoring logic, workflow orchestration, and visualization helpers.
- `notebooks/bloodhound_demo.ipynb` provides the primary end-to-end demonstration environment.
- `data/` is available for exported artifacts produced during experiments.

## Execution

From the project root:

```powershell
$env:PYTHONPATH="src"
python -m project_bloodhound
```

For the full analytical walkthrough, open `notebooks/bloodhound_demo.ipynb` in Jupyter and execute all cells.

## Outputs

The prototype produces structured tables and plots covering suspicious maintainer profiles, commit-level anomaly scores, dependency-level exposure, compromise path relationships, and recommended quarantine actions. These outputs are intended to support portfolio review, technical interviews, and design discussion.

## Scope and Safety

This repository is a defensive simulation built entirely on synthetic data. It does not contain exploit code, persistence logic, or deployment tooling for offensive activity. Its purpose is to illustrate security reasoning, orchestration, and containment design in a controlled and reviewable setting.
