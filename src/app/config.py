import os


APP_NAME = "Lingua Bridge: Español"

# UI language for menus/prompts: 'en' or 'ru'
UI_LANG = os.getenv("LB_UI_LANG", "en").lower()

# CSV path (defaults to repo root CSV if present)
DEFAULT_CSV = "spanish_top_500_rufix_v3.csv"
CSV_PATH = os.getenv("LB_DATA_CSV", DEFAULT_CSV)

# Ollama model (optional)
OLLAMA_MODEL = os.getenv("LB_MODEL_NAME", "gpt-oss:120b")

# Paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Storage paths
STORAGE_DIR = os.path.join(os.path.dirname(__file__), "..", "storage")
PROGRESS_FILE = os.path.abspath(os.path.join(STORAGE_DIR, "progress.json"))

# Assets
ASSETS_AUDIO_DIR = os.path.abspath(os.path.join(PROJECT_ROOT, "assets", "audio"))

# Gameplay config
NUM_STAGES = 12
REVIEW_MIX_RATIO = 0.25  # 25% review items mixed in
