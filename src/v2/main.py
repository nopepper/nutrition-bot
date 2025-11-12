from pydantic import BaseModel, Field
from pydantic_ai import Agent
from rich.console import Console
from rich.table import Table

from dotenv import load_dotenv

load_dotenv()


class NutritionInfo(BaseModel):
    name: str = Field(description="The name of the food item")
    quantity: float = Field(description="The quantity of the food item", gt=0)
    unit: str = Field(description="The unit of the quantity")
    calories: float = Field(description="The number of calories in the food item", ge=0)
    protein: float = Field(description="The amount of protein in the food item", ge=0)
    fat: float = Field(description="The amount of fat in the food item", ge=0)
    carbs: float = Field(description="The amount of carbs in the food item", ge=0)


def build_nutrition_agent() -> Agent[None, list[NutritionInfo]]:
    """Agent that parses a meal description and returns nutrition information."""
    system_prompt = (
        "You are a nutrition assistant. The user will describe what they ate. "
        "Parse the meal description and return a list of NutritionInfo objects with estimated "
        "nutritional information for each food item. "
        "Aim to be as accurate as possible based on your knowledge. "
        "Make sure all values are non-negative and quantity is positive."
    )

    agent = Agent(
        "anthropic:claude-haiku-4-5",
        output_type=list[NutritionInfo],
        system_prompt=system_prompt,
    )

    return agent


def render_table(console: Console, entries: list[NutritionInfo]) -> None:
    """Render a formatted table with nutrition information."""
    table = Table(show_header=True, header_style="bold")
    table.add_column("Item", style="cyan", overflow="fold")
    table.add_column("Quantity", style="magenta", overflow="fold")
    table.add_column("Calories", justify="right")
    table.add_column("Protein", justify="right")
    table.add_column("Fat", justify="right")
    table.add_column("Carbs", justify="right")

    total_calories = sum(entry.calories for entry in entries)
    total_protein = sum(entry.protein for entry in entries)
    total_fat = sum(entry.fat for entry in entries)
    total_carbs = sum(entry.carbs for entry in entries)

    for entry in entries:
        table.add_row(
            entry.name,
            f"{entry.quantity} {entry.unit}",
            f"{round(entry.calories, 1):.1f}",
            f"{round(entry.protein, 1):.1f}",
            f"{round(entry.fat, 1):.1f}",
            f"{round(entry.carbs, 1):.1f}",
        )

    table.add_row(
        "Total",
        "",
        f"{round(total_calories, 1):.1f}",
        f"{round(total_protein, 1):.1f}",
        f"{round(total_fat, 1):.1f}",
        f"{round(total_carbs, 1):.1f}",
        style="bold",
    )
    console.print(table)


def process_meal(
    meal_description: str,
) -> list[NutritionInfo]:
    """Process a meal description and return nutrition info."""
    agent = build_nutrition_agent()
    result = agent.run_sync(meal_description)
    return result.output


def main() -> None:
    console = Console()
    console.print("What did you eat?", style="bold")
    meal_description = input().strip()
    if not meal_description:
        console.print("[italic red]No meal description provided. Exiting.[/]")
        return

    # Process meal
    nutrition_info = process_meal(meal_description)

    # Display results
    render_table(console, nutrition_info)


if __name__ == "__main__":
    main()
