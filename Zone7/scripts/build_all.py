"""Regenerate every file in outputs/ from data/. Usage: python3 -I scripts/build_all.py"""
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
for s in ("build_master_log.py", "build_dashboard.py", "build_trip_plan.py"):
    print(">>", s)
    subprocess.run([sys.executable, "-I", str(here / s)], check=True)
