#!/usr/bin/env python3
"""
run_all.py — run the analysis stages in order.

    python scripts/run_all.py                 # all stages
    python scripts/run_all.py --stages 3,7    # selected stages
    python scripts/run_all.py --skip 7

For each stage it
  * deletes that stage's previous outputs first, so a failed stage can never
    leave stale results behind that stage 09 would then report;
  * shows the output live and saves it to results/logs/NN_<name>.log;
  * on failure, prints the end of the error at the end of the run.
Stage 09 (reports) only runs if every earlier stage requested in this run succeeded.
"""
import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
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
DEPENDENCIES = ["rdflib", "networkx", "numpy", "scipy", "pandas", "matplotlib.pyplot"]
SKIP_MARKER = "[figures skipped]"
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")


def check_environment():
    """Import each dependency in a fresh interpreter and report version or error."""
    print("=" * 60)
    print(f"Environment: Python {sys.version.split()[0]}  ({sys.executable})")
    print("=" * 60)
    broken = {}
    for mod in DEPENDENCIES:
        top = mod.split(".")[0]
        code = (f"import {mod}, {top}; print(getattr({top}, '__version__', '?'))")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True,
                           text=True, env=ENV, cwd=ROOT)
        if r.returncode == 0:
            print(f"  {top:12s} {r.stdout.strip()}")
        else:
            err = (r.stderr.strip().splitlines() or ["unknown error"])[-1]
            broken[top] = err
            print(f"  {top:12s} FAILED -> {err}")
    if broken:
        print()
        if set(broken) == {"matplotlib"}:
            print("  matplotlib cannot be imported: every table will still be computed,")
            print("  but no figures will be drawn. See README, section 'Troubleshooting'.")
        else:
            print("  Required packages are missing or broken; stages that need them will fail.")
            print("  See README, section 'Troubleshooting'.")
    return broken


def clear_outputs(n):
    """Delete outputs written by stage n in a previous run."""
    res = ROOT / "results"
    if n == 9:
        targets = list((res / "reports").glob("*"))
    else:
        targets = [p for d in ("tables", "figures") for p in (res / d).glob(f"{n:02d}_*")]
    for p in targets:
        if p.is_file():
            p.unlink()


def run_stage(n):
    script = ROOT / "scripts" / SCRIPTS[n]
    log = ROOT / "results" / "logs" / f"{script.stem}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    for d in ("tables", "figures", "reports"):
        (ROOT / "results" / d).mkdir(parents=True, exist_ok=True)
    clear_outputs(n)

    print(f"\n{'=' * 60}\nRunning stage {n:02d}: {SCRIPTS[n]}\n{'=' * 60}")
    t0 = datetime.now()
    skipped_figs = False
    with open(log, "w", encoding="utf-8") as fh:
        proc = subprocess.Popen([sys.executable, str(script)], cwd=ROOT, env=ENV,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        for line in proc.stdout:
            print(line, end="")
            fh.write(line)
            skipped_figs |= SKIP_MARKER in line
        proc.wait()
    secs = (datetime.now() - t0).total_seconds()
    ok = proc.returncode == 0
    status = ("OK" + (" (figures skipped)" if skipped_figs else "")) if ok else "FAILED"
    print(f"\n  Stage {n:02d}: {status} ({secs:.1f}s) — log: {log.relative_to(ROOT)}")
    return ok, skipped_figs, log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stages", default="1,2,3,4,5,6,7,8,9")
    ap.add_argument("--skip", default="")
    args = ap.parse_args()
    stages = [int(x) for x in args.stages.split(",") if x.strip()]
    skip = {int(x) for x in args.skip.split(",") if x.strip()}
    to_run = [s for s in stages if s not in skip and s in SCRIPTS]

    t_start = datetime.now()
    check_environment()

    results = {}
    for n in to_run:
        if n == 9:
            failed_before = [k for k, v in results.items() if not v[0]]
            if failed_before:
                print(f"\n  Stage 09 not run: stage(s) "
                      f"{', '.join(f'{k:02d}' for k in failed_before)} failed in this run, "
                      "so the reports would mix new and missing results.")
                clear_outputs(9)  # never leave reports from an earlier run behind
                results[9] = (False, False, None)
                continue
        results[n] = run_stage(n)

    print(f"\n{'=' * 60}\nPipeline complete: {(datetime.now() - t_start).total_seconds():.1f}s")
    for n, (ok, figs, _) in results.items():
        not_run = (not ok) and results[n][2] is None
        mark = "OK " if ok else ("-- " if not_run else "XX ")
        note = (" (figures skipped)" if figs else "") if ok else \
               (" NOT RUN (earlier stage failed)" if not_run else " FAILED")
        print(f"  [{mark}] Stage {n:02d}: {SCRIPTS[n]}{note}")
    n_ok = sum(v[0] for v in results.values())
    print(f"\n  {n_ok}/{len(results)} stages successful.")

    failed = [(n, log) for n, (ok, _, log) in results.items() if not ok and log]
    for n, log in failed:
        tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        print(f"\n--- Stage {n:02d} error (last lines of {log.relative_to(ROOT)}) ---")
        print("\n".join(tail))
    sys.exit(0 if n_ok == len(results) else 1)


if __name__ == "__main__":
    main()
