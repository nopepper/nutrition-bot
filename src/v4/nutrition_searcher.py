from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from rich.console import Console

from ..helper.food_database import FoodDatabase
from dotenv import load_dotenv

load_dotenv()

# Global database instance
_data_path = Path(__file__).parent.parent.parent / "data" / "fda_foods.csv"
_db = FoodDatabase.from_csv(_data_path)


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


nutrition_agent_system_prompt = (
    "You are a nutrition lookup assistant. Given a food name and quantity, your job "
    "is to estimate the nutritional information for the item. You should use the search_foods tool "
    "to try to look for the item in the food database first. If you can't find the right item, "
    "you may use your best internal estimate. "
    "Aim to be as accurate as possible. Scale the nutrition info from the database entry "
    "to match the quantity specified by the user."
)

nutrition_agent = Agent(
    "anthropic:claude-haiku-4-5",
    output_type=NutritionInfo,
    system_prompt=nutrition_agent_system_prompt,
)


@nutrition_agent.tool_plain
def search_foods(keywords: str) -> str:
    """Search for foods in the database by keywords."""
    Console().print(f"[blue][Search Foods Tool][/blue] keywords: {keywords}")
    result = _db.search_foods(keywords)
    return result


def search_nutrition(food_request: FoodRequest) -> NutritionInfo:
    """Search for nutrition information for a single food request."""
    Console().print(f"[green][Searcher Agent][/green] food_request: {food_request}")
    prompt = f"Find nutrition info for:\nName: {food_request.name}\nDetails: {food_request.details}"
    result = nutrition_agent.run_sync(prompt)
    return result.output
