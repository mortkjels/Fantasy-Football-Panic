import os 
from pathlib import Path
from dotenv import load_dotenv
import requests
import json

BASE_DIR = Path(__file__).parent.parent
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


def get_team_stats_by_name(filename, team_name):
    """Return all stats for a specific team by name (case-insensitive)."""
    data = load_json_safe(DATA_DIR / filename)
    for team in data.get("data", []):
        if team["name"].lower() == team_name.lower():
            return team
    return None

def get_stat_value(team_data, stat_code):
    """Extract a specific stat value by its code (e.g. 'goals', 'corners')."""
    if not team_data or "statistics" not in team_data:
        return None
    details = team_data["statistics"][0].get("details", [])
    for detail in details:
        if detail.get("type", {}).get("code") == stat_code:
            return detail.get("value")
    return None


def format_team_stats(filename, team_name):
    """Return a readable summary of a team's stats."""
    team = get_team_stats_by_name(filename, team_name)
    if not team:
        return f"Fant ikke laget: {team_name}"

    lines = [f"📊 {team['name']} ({team.get('short_code', 'N/A')})"]
    lines.append(f"   Forventet: {team.get('founded', 'N/A')} | Sist kamp: {team.get('last_played_at', 'N/A')}")
    lines.append("")

    interesting_stats = [
        "goals", "goals-conceded", "ball-possession", "corners",
        "yellowcards", "cleansheets", "btts", "team-wins", "team-lost", "team-draws",
        "failed-toscore", "games-played"
    ]

    details = team["statistics"][0].get("details", [])
    for detail in details:
        code = detail.get("type", {}).get("code")
        name = detail.get("type", {}).get("name")
        value = detail.get("value")

        if code not in interesting_stats:
            continue

        if isinstance(value, dict) and "all" in value:
            count = value["all"].get("count", "N/A")
            avg = value["all"].get("average", "N/A")
            pct = value["all"].get("percentage", "")
            pct_str = f" ({pct}%)" if pct else ""
            lines.append(f"   {name}: {count}{pct_str} (avg: {avg})")
        elif isinstance(value, dict) and "count" in value:
            count = value.get("count", "N/A")
            avg = value.get("average", "N/A")
            lines.append(f"   {name}: {count} (avg: {avg})")
        else:
            lines.append(f"   {name}: {value}")

    return "\n".join(lines)


def compare_teams_stats(filename, team1_name, team2_name):
    """Compare two teams and return a readable side-by-side summary."""
    t1 = get_team_stats_by_name(filename, team1_name)
    t2 = get_team_stats_by_name(filename, team2_name)

    if not t1 or not t2:
        missing = []
        if not t1:
            missing.append(team1_name)
        if not t2:
            missing.append(team2_name)
        return f"Fant ikke lag: {', '.join(missing)}"

    def _get_stats_dict(team_data):
        out = {}
        for detail in team_data["statistics"][0].get("details", []):
            code = detail.get("type", {}).get("code")
            out[code] = detail.get("value")
        return out

    s1 = _get_stats_dict(t1)
    s2 = _get_stats_dict(t2)

    lines = [f"⚔️  {t1['name']} vs {t2['name']}", ""]

    comparisons = [
        ("goals", "Mål scoret"),
        ("goals-conceded", "Mål sluppet inn"),
        ("ball-possession", "Ballbesittelse"),
        ("corners", "Corners"),
        ("yellowcards", "Gule kort"),
        ("cleansheets", "Clean sheets"),
        ("team-wins", "Seiere"),
        ("team-draws", "Uavgjorte"),
        ("team-lost", "Tap"),
        ("games-played", "Kamper spilt"),
    ]

    for code, label in comparisons:
        v1 = s1.get(code)
        v2 = s2.get(code)

        def fmt(v):
            if isinstance(v, dict) and "all" in v:
                return str(v["all"].get("count", "N/A"))
            if isinstance(v, dict) and "total" in v:
                return str(v.get("total", "N/A"))
            if isinstance(v, dict) and "count" in v:
                return str(v.get("count", "N/A"))
            return str(v) if v is not None else "N/A"

        lines.append(f"   {label:20} {t1['name'][:10]:>10}: {fmt(v1):>6}   |   {t2['name'][:10]:>10}: {fmt(v2):>6}")

    return "\n".join(lines)


if __name__ == "__main__":

    pass