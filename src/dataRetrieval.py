import os 
from pathlib import Path
from dotenv import load_dotenv
import requests
import json

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
load_dotenv(BASE_DIR / ".env")
API_SPORTS = os.getenv("API_KEY_SPORTMONKS")

# --------------------------------------------------------------------------------------------------------
# FIXING ISSUES WITH THE API CALLS AND DATA CORRELATION
# --------------------------------------------------------------------------------------------------------

def get_stats(filename):
    url = "https://api.sportmonks.com/v3/football/teams/seasons/27897"

    params = {
        "api_token": API_SPORTS,
        "include": "statistics.details.type",
        "filters": "teamStatisticSeasons:27897",
    }

    response = requests.get(url, params=params, timeout=30)
    print("Status:", response.status_code)
    response.raise_for_status()

    formatted_data = json.dumps(response.json(), indent=4, ensure_ascii=False)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_DIR / filename, "w", encoding="utf-8") as file:
        file.write(formatted_data)

    return formatted_data


def get_fixtures(filename):
    url = "https://api.sportmonks.com/v3/football/seasons/27897"

    params = {
        "api_token": API_SPORTS,
        "include": "fixtures",
        "order": "asc",
    }

    response = requests.get(url, params=params, timeout=30)
    print("Status:", response.status_code)
    response.raise_for_status()

    formatted_data = json.dumps(response.json(), indent=4, ensure_ascii=False)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_DIR / filename, "w", encoding="utf-8") as file:
        file.write(formatted_data)

    return formatted_data


if __name__ == "__main__":

    pass