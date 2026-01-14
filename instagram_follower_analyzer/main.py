"""Main entry point for Instagram Follower Analyzer."""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from instagram_follower_analyzer.cli import main


if __name__ == "__main__":
    sys.exit(main())