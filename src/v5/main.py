from pathlib import Path

from pydantic_ai import Agent
from rich.console import Console
from rich.table import Table

from dotenv import load_dotenv
from .nutrition_searcher import FoodRequest, NutritionInfo, search_nutrition
from ..helper.food_database import FoodDatabase

load_dotenv()


def build_meal_parser_agent() -> Agent[None, list[FoodRequest]]:
    """Agent that parses a meal description into a list of FoodRequest objects."""
    system_prompt = (
        "You are a meal parsing assistant. The user will describe what they ate. "
        "Parse the description and return a list of FoodRequest objects containing the name of the food item and description field where you should "
        "note down any additional details about the item by the user. "
        "Do not include any other text in the output. Do not hallucinate, only include information that is explicitly provided by the user."
    )

    agent = Agent(
        "anthropic:claude-haiku-4-5",
        output_type=list[FoodRequest],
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
    db: FoodDatabase,
) -> list[NutritionInfo]:
    """Process a meal description and return food requests and nutrition info."""
    # Agent 1: Parse meal description into food requests
    parser_agent = build_meal_parser_agent()
    parse_result = parser_agent.run_sync(meal_description)
    food_requests = parse_result.output

    # Agent 2: Look up nutrition for each food request
    nutrition_info = []
    for request in food_requests:
        info = search_nutrition(request, db)
        nutrition_info.append(info)

    return nutrition_info


def main() -> None:
    console = Console()
    console.print("What did you eat?", style="bold")
    meal_description = input().strip()
    if not meal_description:
        console.print("[italic red]No meal description provided. Exiting.[/]")
        return

    # Initialize database
    data_path = Path(__file__).parent.parent.parent / "data" / "fda_foods.csv"
    db = FoodDatabase.from_csv(data_path)

    try:
        # Process meal
        nutrition_info = process_meal(meal_description, db)

        # Display results
        render_table(console, nutrition_info)
    finally:
        db.close()


if __name__ == "__main__":
    main()
