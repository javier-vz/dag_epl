#!/usr/bin/env python3
"""
run_all.py — Execute all analysis stages in order.
Usage: python scripts/run_all.py [--stages 1,2,3] [--skip 7]
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime

SCRIPTS = {
    1: "01_reproduce_original.py",
    2: "02_audit_backbone.py",
    3: "03_compare_constraints.py",
    4: "04_path_robustness.py",
    5: "05_energy_audit.py",
    6: "06_thermodynamics.py",
    7: "07_null_models.py",
    8: "08_dual_nodes.py",
    9: "09_reports.py",
}

def run_stage(n, script_dir):
    script = script_dir / SCRIPTS[n]
    print(f"\n{'='*60}")
    print(f"Running stage {n:02d}: {SCRIPTS[n]}")
    print(f"{'='*60}")
    t0 = datetime.now()
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=script_dir.parent,
        env=env,
    )
    elapsed = (datetime.now() - t0).total_seconds()
    status = "OK" if result.returncode == 0 else "FAILED"
    print(f"\n  Stage {n:02d}: {status} ({elapsed:.1f}s)")
    return result.returncode == 0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stages", default="1,2,3,4,5,6,7,8,9",
                        help="Comma-separated stage numbers to run")
    parser.add_argument("--skip", default="",
                        help="Comma-separated stage numbers to skip")
    args = parser.parse_args()

    stages = [int(x) for x in args.stages.split(",") if x.strip()]
    skip   = [int(x) for x in args.skip.split(",")   if x.strip()]
    to_run = [s for s in stages if s not in skip]

    script_dir = Path(__file__).parent
    t_start = datetime.now()
    results = {}

    for n in to_run:
        if n not in SCRIPTS:
            print(f"  Unknown stage {n}, skipping.")
            continue
        ok = run_stage(n, script_dir)
        results[n] = ok
        if not ok:
            print(f"\n  Stage {n} failed. Continuing with remaining stages.")

    elapsed = (datetime.now() - t_start).total_seconds()
    print(f"\n{'='*60}")
    print(f"Pipeline complete: {elapsed:.1f}s")
    for n, ok in results.items():
        status = "✓" if ok else "✗"
        print(f"  Stage {n:02d}: {status} {SCRIPTS[n]}")
    n_ok = sum(results.values())
    print(f"\n  {n_ok}/{len(results)} stages successful.")

if __name__ == "__main__":
    main()
