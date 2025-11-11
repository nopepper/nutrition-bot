import csv
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext
from rich.console import Console

# Load environment variables from .env file
load_dotenv()

WORKSPACE_ROOT = Path(__file__).resolve().parent
FOOD_DATA_PATH = WORKSPACE_ROOT / "data" / "foods.csv"

# Load API key from environment
ANTHROPIC_API_KEY = os.getenv("CLAUDE_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
if ANTHROPIC_API_KEY:
    os.environ["ANTHROPIC_API_KEY"] = ANTHROPIC_API_KEY


class FoodRequest(BaseModel):
    """A request for a food item."""

    name: str = Field(description="The name of the food item.")
    details: str = Field(description="Additional details about the item by the user.")


class NutritionInfo(BaseModel):
    name: str = Field(description="The name of the food item")
    quantity: float = Field(description="The quantity of the food item")
    unit: str = Field(description="The unit of the quantity")
    calories: float = Field(description="The number of calories in the food item")
    protein: float = Field(description="The amount of protein in the food item")
    fat: float = Field(description="The amount of fat in the food item")
    carbs: float = Field(description="The amount of carbs in the food item")


@dataclass(frozen=True)
class FoodRecord:
    name: str
    serving: str
    calories: float
    protein: float
    fat: float
    carbs: float


class FoodDatabase:
    def __init__(self, records: list[FoodRecord]):
        self._records = records

    @classmethod
    def from_csv(cls, path: Path) -> "FoodDatabase":
        with path.open(newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            records: list[FoodRecord] = []
            for row in reader:
                records.append(
                    FoodRecord(
                        name=row["item"].strip(),
                        serving=row["serving"].strip(),
                        calories=float(row["calories"]),
                        protein=float(row["protein"]),
                        fat=float(row["fat"]),
                        carbs=float(row["carbs"]),
                    )
                )
        return cls(records)

    def search_foods(self, keywords: str) -> str:
        """Search for foods in the database by keywords. Returns formatted nutrition info."""
        search_terms = keywords.lower().split()
        matches: list[FoodRecord] = []

        for record in self._records:
            name_lower = record.name.lower()
            if any(term in name_lower for term in search_terms):
                matches.append(record)

        if not matches:
            return "No matching foods found in database."

        result_lines = ["Found matching foods:"]
        for record in matches:
            result_lines.append(
                f"- {record.name} ({record.serving}): "
                f"{record.calories} cal, {record.protein}g protein, "
                f"{record.fat}g fat, {record.carbs}g carbs"
            )

        return "\n".join(result_lines)


nutrition_agent_system_prompt = (
    "You are a nutrition lookup assistant. Given a food name and quantity, your job "
    "is to estimate the nutritional information for the item. You should use the search_foods tool "
    "to try to look for the item in the food database first. If you can't find the right item, "
    "you may use your best internal estimate. You can also use the multiply tool to assist you in scaling the nutrition info of the genetric database "
    "entry to the correct quantity specified by the user. Very important: "
    "Aim to be as accurate as possible, and feel free to use the ask_clarification tool to ask the user for clarification if needed, eg. "
    "if the quantity or unit is not clear, the food item is not in the database, or there are multiple matching records with different nutritional information, etc. "
    "Also ask for clarification for home-made items and meals where it is highly unlikely that the database entry would be prepared exactly as the user's dish. "
    "Avoid bothering the user with questions otherwise."
)

database = FoodDatabase.from_csv(FOOD_DATA_PATH)

nutrition_agent = Agent(
    "anthropic:claude-haiku-4-5",
    output_type=NutritionInfo,
    system_prompt=nutrition_agent_system_prompt,
    deps_type=FoodDatabase,
)


@nutrition_agent.tool
def search_foods(ctx: RunContext[FoodDatabase], keywords: str) -> str:
    """Search for foods in the database by keywords."""
    Console().print(f"[blue][Search Foods Tool][/blue] keywords: {keywords}")
    result = ctx.deps.search_foods(keywords)
    return result


@nutrition_agent.tool_plain
def ask_clarification(question: str) -> str:
    """If the food nutrition estimation cannot be accurately determined, ask the user for clarification on specifics or missing information.

    Arguments:
        question: The question to ask the user for clarification. Restrict yourself to only one question at a time. Keep it short and concise.

    Returns:
        The user's answer to the question.

    Example Questions:
        - How much milk did you have? Does 250ml sound about right?
        - I found 13 kinds of apples here, but they're similar in nutritional content, so I'll assume you had a regular golden delicious. Is that OK?
        - Brand XYZ has three kinds of bread, do you know which one it was?
        - Homemade lasagna can vary widely, do you have a specific recipe in mind? Was it rather decadent or light?
    """
    Console().print(f"[blue][Ask Clarification Tool][/blue] question: {question}")
    if "(" in question and ")" in question:
        Console().print(
            "[red][Ask Clarification Tool][/red] rejected question due to ellipsis."
        )
        raise ModelRetry("No ellipsis allowed in question. Keep it stupid simple.")
    result = input(question + "\n> ")
    if not result:
        raise ModelRetry(question)
    return result


@nutrition_agent.tool
def multiply(
    ctx: RunContext[FoodDatabase],
    calories: float,
    protein: float,
    fat: float,
    carbs: float,
    multiplier: float,
) -> NutritionInfo:
    """Convenience tool to multiply nutrition values by a multiplier. Pass in the base nutrition values and the multiplier."""
    Console().print(
        f"[purple][Multiply Tool][/purple] calories: {calories}, protein: {protein}, fat: {fat}, carbs: {carbs}, multiplier: {multiplier}"
    )
    return NutritionInfo(
        calories=calories * multiplier,
        protein=protein * multiplier,
        fat=fat * multiplier,
        carbs=carbs * multiplier,
    )


def search_nutrition(food_request: FoodRequest) -> NutritionInfo:
    """Search for nutrition information for a single food request."""
    Console().print(f"[green][Searcher Agent][/green] food_request: {food_request}")
    prompt = f"Find nutrition info for:\nName: {food_request.name}\nDetails: {food_request.details}"
    result = nutrition_agent.run_sync(prompt, deps=database)
    return result.output
