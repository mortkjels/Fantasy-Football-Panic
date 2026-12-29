import os 
from pathlib import Path
from dotenv import load_dotenv
import requests
import json

BASE_DIR = Path(__file__).parent.parent
print(BASE_DIR)
DATA_DIR = BASE_DIR / "data"
load_dotenv(BASE_DIR / ".env")
API_SPORTS = os.getenv("API_KEY_SPORTMONKS")

def load_json_safe(filepath):
    """Load a JSON file safely with clear error messages."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Filen finnes ikke: {path}")
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        raise ValueError(f"Filen er tom: {path}")
    return json.loads(raw)


def get_team_names(filename):
    """Return a list of all team names from a stats file."""
    data = load_json_safe(DATA_DIR / filename)
    return [team["name"] for team in data.get("data", [])]

def get_fixtures_for_gameweek(filename, round_number):
    """Return the fixtures for that specific gameweek, specified by the round number)"""
    data = load_json_safe(DATA_DIR / filename)
    all_fixtures = data.get("data", {}).get("fixtures", [])
    matches = []
    for f in all_fixtures:
        if f.get("round_number") == round_number:
            matches.append(f["name"])
    return matches

if __name__ == "__main__":

    pass