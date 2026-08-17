# This file makes the 'tests' directory a Python package
# It can be empty, but we'll add some configuration

import os
import sys

# Add the parent directory to the path so we can import app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))