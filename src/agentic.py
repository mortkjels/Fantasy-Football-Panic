import os
from google import genai
from pathlib import Path
from dotenv import load_dotenv
import fixtures
import stats
import json

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data" 
load_dotenv(BASE_DIR / ".env")
API_AGENT = os.getenv("API_KEY_AGENT")
DEFAULT_MODEL = "gemini-helium" 


class FDPLAgent:
    """Agent for parsing Fantasy Danish Super League questions and analyzing data."""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or API_AGENT
        self.model = model or DEFAULT_MODEL
        self.client = genai.Client(api_key=self.api_key)

    def parse_question(self, question: str = None) -> dict:
        """Parse a user question into structured JSON.

        Args:
            question: Optional question string. If None, prompts via input().

        Returns:
            dict with keys that depend on the question type:
            - For gameweek questions: {"season", "gameweek", "request"}
            - For stats questions: {"request", "teams"} or {"request", "team"}
        """
        if question is None:
            question = input("Hva vil du vite? ")

        query = self.client.models.generate_content(
            model=self.model,
            contents=[
                f"{question}",
                "Uavhengig av hvordan spørsmålet er formulert, "
                "så skal du hente ut riktig info som JSON. "
                "Hvis spørsmålet handler om skader, overganger, fixtures eller standings for en bestemt runde, "
                "returner dette formatet: {\"season\": x, \"gameweek\": y, \"request\": z}. "
                "Hvis spørsmålet handler om statistikk for et lag eller en sammenligning mellom lag, "
                "returner dette formatet: {\"request\": \"stats\", \"teams\": [\"Lag A\", \"Lag B\"]}. "
                "Bruk lag-navnene akkurat som de finnes i dansk Superliga. "
                "For spørsmål om ett lag: {\"request\": \"stats\", \"teams\": [\"Lag A\"]}. "
                "Request skal returneres på engelsk (injuries, transfers, fixtures, standings, stats)."
                "For spørsmål om en bestemt runde: {\"request\": \"fixtures\", \"season\": x, \"gameweek\": y}. "
                "Request skal returneres på engelsk med (fixtures) den runden.",                
            ],
        )
        output = query.text.strip()
        # Prøv å finne JSON-blokken
        if output.startswith("```"):
            output = output.split("```")[1]
            if output.startswith("json"):
                output = output[4:]
        plain_text = output.strip().split("\n")
        plain_text_to_json = json.loads(plain_text[0])
        return plain_text_to_json

    def get_matches(self, parsed_question: dict) -> tuple:
        """Resolve filename and matches for a parsed question.

        Args:
            parsed_question: dict with "season", "gameweek", and "request".

        Returns:
            Tuple of (matches, filename, gameweek).
        """
        round_number = parsed_question.get("gameweek")
        if round_number is None:
            return []
        return fixtures.get_fixtures_for_gameweek("fixturesDenmark.json", round_number)


    def analyze(self, parsed_question: dict) -> str:
        """Analyze matches or stats for the given parsed question.

        Args:
            parsed_question: dict with parsed question data.

        Returns:
            Analysis text from the LLM.
        """
        request_type = parsed_question.get("request", "").lower()

        if request_type == "stats":
            teams = parsed_question.get("teams", [])
            if len(teams) == 1:
                summary = stats.format_team_stats("statsDenmark.json", teams[0])
                return self._analyze_stats(summary)
            elif len(teams) >= 2:
                summary = stats.compare_teams_stats("statsDenmark.json", teams[0], teams[1])
                return self._analyze_stats(summary)
            else:
                return "Ingen lag spesifisert for statistikk."

        # Fallback til gameweek/fixtures-logikk
        matches = self.get_matches(parsed_question)
        return self._analyze_matches(matches)

    def get_all_team_stats(self, team_name):
        """Return stats for a specific team for the current season"""""
        return stats.get_team_stats_by_name("statsDenmark.json", team_name)

    def _analyze_stats(self, stats_text: str) -> str:
        """Send stats summary to the LLM for nice formatting."""
        response = self.client.models.generate_content(
            model=self.model,
            contents=[
                f"{stats_text}",
                "Oppsummer dette til et leselig og pent format. Gjerne med hovedtrekk, styrker og svakheter."
            ],
        )
        return response.text

    def _analyze_matches(self, matches: list) -> str:
        """Internal helper to send match data to the LLM.

        Args:
            matches: List of match tuples, e.g. [["Team A", "vs", "Team B"], ...].

        Returns:
            Generated analysis text.
        """
        response = self.client.models.generate_content(
            model=self.model,
            contents=[
                f"{matches}",
                "Oppsummer dette til et leselig og pent format slik at jeg kan ha kontroll over byttene mine for neste runde i FPL. Jeg ønsker at du tar for deg alle lag og gir meg hvem som er skadet for hvert lag.",
            ],
        )
        return response.text


def main():
    agent = FDPLAgent()
    parsed = agent.parse_question()
    result = agent.analyze(parsed)
    print(result)
    return result


if __name__ == "__main__":
    main()


