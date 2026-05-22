"""Command-line entrypoint for a quick Bloodhound run."""

from __future__ import annotations

from .pipeline import run_bloodhound_pipeline


def main() -> None:
    results = run_bloodhound_pipeline()
    print("Project Bloodhound")
    print(results["summary"].to_string(index=False))
    print()
    print("Top quarantine actions:")
    print(results["quarantine_plan"].head(8).to_string(index=False))


if __name__ == "__main__":
    main()
