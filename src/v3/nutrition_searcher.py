from pydantic import BaseModel, Field
from pydantic_ai import Agent
from rich.console import Console
from dotenv import load_dotenv

load_dotenv()


class FoodRequest(BaseModel):
    """A request for a food item."""

    name: str = Field(description="The name of the food item.")
    details: str = Field(description="Additional details about the item by the user.")


class NutritionInfo(BaseModel):
    name: str = Field(description="The name of the food item")
    quantity: float = Field(description="The quantity of the food item", gt=0)
    unit: str = Field(description="The unit of the quantity")
    calories: float = Field(description="The number of calories in the food item", ge=0)
    protein: float = Field(description="The amount of protein in the food item", ge=0)
    fat: float = Field(description="The amount of fat in the food item", ge=0)
    carbs: float = Field(description="The amount of carbs in the food item", ge=0)


nutrition_agent_system_prompt = (
    "You are a nutrition lookup assistant. Given a food name and quantity, your job "
    "is to estimate the nutritional information for the item based on your knowledge. "
    "Aim to be as accurate as possible. Make sure all values are non-negative and quantity is positive."
)

nutrition_agent = Agent(
    "anthropic:claude-haiku-4-5",
    output_type=NutritionInfo,
    system_prompt=nutrition_agent_system_prompt,
)


def search_nutrition(food_request: FoodRequest) -> NutritionInfo:
    """Search for nutrition information for a single food request."""
    Console().print(f"[green][Searcher Agent][/green] food_request: {food_request}")
    prompt = f"Find nutrition info for:\nName: {food_request.name}\nDetails: {food_request.details}"
    result = nutrition_agent.run_sync(prompt)
    return result.output
