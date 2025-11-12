from dataclasses import dataclass

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext
from rich.console import Console

from ..helper.food_database import FoodDatabase
from dotenv import load_dotenv

load_dotenv()


@dataclass
class NutritionAgentState:
    """State container for the nutrition agent dependencies."""

    db: FoodDatabase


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
    "you may use your best internal estimate. You can also use the multiply tool to assist you in scaling the nutrition info of the genetric database "
    "entry to the correct quantity specified by the user. Very important: "
    "Aim to be as accurate as possible, and feel free to use the ask_clarification tool to ask the user for clarification if needed, eg. "
    "if the quantity or unit is not clear, the food item is not in the database, or there are multiple matching records with different nutritional information, etc. "
    "Also ask for clarification for home-made items and meals where it is highly unlikely that the database entry would be prepared exactly as the user's dish. "
    "Avoid bothering the user with questions otherwise."
    "\nExample Questions:\n"
    "    - How much milk did you have? Does 250ml sound about right?\n"
    "    - I found 13 kinds of apples here, but they're similar in nutritional content, so I'll assume you had a regular golden delicious. Is that OK?\n"
    "    - Brand XYZ has three kinds of bread, do you know which one it was?\n"
    "    - Homemade lasagna can vary widely, do you have a specific recipe in mind? Was it rather decadent or light?"
)

nutrition_agent = Agent(
    "anthropic:claude-haiku-4-5",
    output_type=NutritionInfo,
    system_prompt=nutrition_agent_system_prompt,
    deps_type=NutritionAgentState,
)


@nutrition_agent.tool
def search_foods(keywords: str, ctx: RunContext[NutritionAgentState]) -> str:
    """Search for foods in the database by keywords."""
    Console().print(f"[blue][Search Foods Tool][/blue] keywords: {keywords}")
    result = ctx.deps.db.search_foods(keywords)
    return result


@nutrition_agent.tool_plain
def ask_clarification(question: str) -> str:
    """If the food nutrition estimation cannot be accurately determined, ask the user for clarification on specifics or missing information.

    Arguments:
        question: The question to ask the user for clarification. Restrict yourself to only one question at a time. Keep it short and concise.

    Returns:
        The user's answer to the question.
    """
    Console().print(f"[blue][Ask Clarification Tool][/blue] question: {question}")
    result = input(question + "\n> ")
    if not result:
        raise ModelRetry(question)
    return result


@nutrition_agent.tool_plain
def multiply(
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


def search_nutrition(food_request: FoodRequest, db: FoodDatabase) -> NutritionInfo:
    """Search for nutrition information for a single food request."""
    Console().print(f"[green][Searcher Agent][/green] food_request: {food_request}")
    state = NutritionAgentState(db=db)
    prompt = f"Find nutrition info for:\nName: {food_request.name}\nDetails: {food_request.details}"
    result = nutrition_agent.run_sync(prompt, deps=state)
    return result.output
