#!/usr/bin/env python3
"""Script to run all live collectors.

This script runs Polymarket, Kalshi, and Betfair collectors in sequence.
For now, only Polymarket is fully implemented.
"""

import subprocess
import sys
from pathlib import Path

def run_collector(name: str, script_path: Path) -> bool:
    """Run a collector script and return success status."""
    print(f"\n{'='*60}")
    print(f"Running {name} collector...")
    print(f"{'='*60}\n")
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=script_path.parent.parent,
            check=False
        )
        return result.returncode == 0
    except Exception as e:
        print(f"Error running {name}: {e}")
        return False

def main():
    """Run all collectors."""
    scripts_dir = Path(__file__).resolve().parent
    
    collectors = [
        ("Polymarket", scripts_dir / "run_polymarket_live.py"),
        ("Kalshi", scripts_dir / "run_kalshi_live.py"),
        ("Betfair", scripts_dir / "run_betfair_live.py"),
    ]
    
    results = {}
    
    for name, script_path in collectors:
        if script_path.exists():
            results[name] = run_collector(name, script_path)
        else:
            print(f"Script not found: {script_path}")
            results[name] = False
    
    # Summary
    print(f"\n{'='*60}")
    print("Summary")
    print(f"{'='*60}")
    
    for name, success in results.items():
        status = "✓ OK" if success else "✗ Failed"
        print(f"  {name}: {status}")
    
    # Return exit code
    return 0 if all(results.values()) else 1

if __name__ == "__main__":
    sys.exit(main())
