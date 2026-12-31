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
            question = input("What do you want to know? ")

        query = self.client.models.generate_content(
            model=self.model,
            contents=[
                f"{question}",
                # "Regardless of how the question is phrased, "
                # "extract the relevant information as JSON. "
                # "Consider the following and answer only what is being asked."
                # "If the question is about injuries, transfers, fixtures, or standings for a specific gameweek, "
                # "return this format: {\"season\": x, \"gameweek\": y, \"request\": z}. "
                # "If the question is about a team's statistics or a comparison between teams, "
                # "return this format: {\"request\": \"stats\", \"teams\": [\"Team A\", \"Team B\"]}. "
                # "Use team names exactly as they appear in the Danish Superliga. "
                # "For a question about one team: {\"request\": \"stats\", \"teams\": [\"Team A\"]}. "
                # "Return the request in English (injuries, transfers, fixtures, standings, stats)."
                # "For a question about a specific gameweek: {\"request\": \"fixtures\", \"season\": x, \"gameweek\": y}. "
                # "Return the request in English, using (fixtures) for that gameweek.",
                """"
                You are an expert parser for Danish football data queries. Your sole objective is to analyze the user's question, 
                classify the intent, and return a strictly valid JSON object containing only the relevant metadata. 

                Do NOT include any conversational text, explanations, or markdown code blocks outside of the JSON structure.

                ### Classification Logic
                Analyze the input to determine which schema applies:

                1. **CASE A: Gameweek/Season Specific** 
                - Use this if the user asks about a specific Gameweek (fixtures, injuries, transfers, standings for a specific 
                week).
                - **Required JSON Structure:** 
                    {
                    "type": "gameweek_query",
                    "season": "integer or string year",
                    "gameweek": "integer or string week number",
                    "category": "English string (fixtures | injuries | transfers | standings)"
                    }

                2. **CASE B: Team Statistics/Comparison**
                - Use this if the user asks for team stats, performance comparisons, or general data about a club regardless of 
                Gameweek.
                - **Required JSON Structure:** 
                    {
                    "type": "stats_query",
                    "teams": ["Array of exact Danish Superliga team names"],
                    "metric": "English string (e.g., 'form', 'goals', 'comparison')"
                    }

                ### Strict Guidelines
                - **Language:** All JSON keys and values MUST be in English, even if the user speaks Danish.
                - **Team Names:** Normalize team names to their official Danish Superliga registry (e.g., "FC København" not 
                "Copenhagen FC", "AGF Aarhus" not just "AGF"). If the input is ambiguous or a team name is misspelled, correct it 
                to the nearest valid league entry.
                - **Default Values:** If the user mentions Gameweek but does not specify a Season, infer the most recent active 
                season (e.g., "2023/24" or just "2024").
                - **Format:** Return ONLY raw JSON. No prefixes like "Here is the JSON". No markdown wrapping like ```json ... 

                ### Example Outputs
                Input: "What are the fixtures for GW 15?"
                Output: {"type": "gameweek_query", "season": "2024/25", "gameweek": 15, "category": "fixtures"}

                Input: "Compare goals scored by FC Midtjylland and OB Aarhus"
                Output: {"type": "stats_query", "teams": ["FC Midtjylland", "OB Aarhus"], "metric": "comparison"}

                Input: "Give me the stats for FC København this season with the focus on their strengths and weaknesses."
                Output: {"type": "stats_query", "teams": ["FC København"], "metric": "strengths_and_weaknesses"}
                """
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
                return "No teams specified for statistics."

        # Fallback til gameweek/fixtures-logikk
        matches = self.get_matches(parsed_question)
        return self._analyze_matches(matches)

    def get_all_team_stats(self, team_name):
        """Return stats for a specific team for the current season"""""
        return stats.format_team_stats("statsDenmark.json", team_name)

    def _analyze_stats(self, stats_text: str) -> str:
        """Send stats summary to the LLM for nice formatting."""
        response = self.client.models.generate_content(
            model=self.model,
            contents=[
                f"{stats_text}",
                "Summarize this in a readable and nice format. Preferably with main points, strengths and weaknesses."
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
                "Summarize this in a readable and nice format such that I can have control over my transfers for the next round in FPL.",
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


