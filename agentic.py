import os
from google import genai
from pathlib import Path
from dotenv import load_dotenv
import fantasy
import json

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
load_dotenv(BASE_DIR / ".env")
API_AGENT = os.getenv("API_KEY_AGENT")
DEFAULT_MODEL = "gemini-3.1-flash-lite"


class FPLAgent:
    """Agent for parsing Fantasy Premier League questions and analyzing data."""

    def __init__(self, api_key: str = None, model: str = None):
        self.api_key = api_key or API_AGENT
        self.model = model or DEFAULT_MODEL
        self.client = genai.Client(api_key=self.api_key)

    def parse_question(self, question: str = None) -> dict:
        """Parse a user question into structured JSON.

        Args:
            question: Optional question string. If None, prompts via input().

        Returns:
            dict with keys "season", "gameweek", and "request".
        """
        if question is None:
            question = input("Hva vil du vite? ")

        query = self.client.models.generate_content(
            model=self.model,
            contents=[
                f"{question}",
                "Uavhengig av hvordan spørsmålet er formulert, "
                "så skal du hente ut infoen som sesong, runde og request (skader (ute, utilgjengelig, injuries, skadet), overganger (kjøpt, salg, transfers, signeringer) etc), som et "
                "json-format. Jeg skal kun ha output fra deg som dette"
                '{"season": x, "gameweek": y, "request": z.}. '
                "Request kan komme på norsk, men returner i formatet på engelsk. Så injuries, transfers, fixtures, standings etc."
                "Det er ekstremt viktig at du tar hensyn til request. Det viktigste er det jeg ønsker fra den visse sesongen og runden, typisk skader, overganger, fixtures osv",
            ],
        )
        output = query.text
        plain_text = output.split("\n")
        plain_text_to_json = json.loads(plain_text[0])
        return plain_text_to_json

    def get_matches(self, parsed_question: dict) -> tuple:
        """Resolve filename and matches for a parsed question.

        Args:
            parsed_question: dict with "season", "gameweek", and "request".

        Returns:
            Tuple of (matches, filename, gameweek).
        """
        filename, gameweek = fantasy.find_correct_file(parsed_question)
        matches = fantasy.matches_that_gameweek(filename, gameweek)
        return matches, filename, gameweek

    def analyze(self, parsed_question: dict) -> str:
        """Analyze matches for the given parsed question.

        Args:
            parsed_question: dict with "season", "gameweek", and "request".

        Returns:
            Analysis text from the LLM.
        """
        matches, _filename, _gameweek = self.get_matches(parsed_question)
        return self._analyze_matches(matches)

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
    agent = FPLAgent()
    parsed = agent.parse_question()
    result = agent.analyze(parsed)
    print(result)
    return result


if __name__ == "__main__":
    main()


