#!/usr/bin/env python3
"""Script to run Polymarket live dashboard.

This is a thin wrapper around the polymarket.dashboard module.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from polymarket.dashboard import main

if __name__ == "__main__":
    main()
