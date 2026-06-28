"""
config.py — Centralized project settings
All tuneable values live here; import from this module everywhere else.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file automatically
load_dotenv()

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
DATA_DIR    = BASE_DIR / "data"
OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)

# ── Gemini ────────────────────────────────────────────────────────────────────
GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL    = "gemini-2.5-flash"
TEMPERATURE     = 0.3
MAX_RETRIES     = 3

# ── Plot defaults ─────────────────────────────────────────────────────────────
DEFAULT_PLOT_WIDTH  = 40   # feet
DEFAULT_PLOT_HEIGHT = 60   # feet

# ── Vastu data file ───────────────────────────────────────────────────────────
VASTU_RULES_FILE   = DATA_DIR / "vastu_rules.json"
SAMPLE_INPUTS_FILE = DATA_DIR / "sample_inputs.json"