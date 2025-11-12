"""Run all versions of the nutrition bot and display results."""

from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .helper.food_database import FoodDatabase
from .v1.main import process_meal as process_meal_v1
from .v2.main import process_meal as process_meal_v2
from .v3.main import process_meal as process_meal_v3
from .v4.main import process_meal as process_meal_v4
from .v5.main import process_meal as process_meal_v5
from .v2.main import NutritionInfo

load_dotenv()


def create_nutrition_table(entries: list[NutritionInfo], title: str) -> Table:
    """Create a nutrition table for display."""
    table = Table(title=title, show_header=True, header_style="bold")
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
        "[bold]Total[/bold]",
        "",
        f"[bold]{round(total_calories, 1):.1f}[/bold]",
        f"[bold]{round(total_protein, 1):.1f}[/bold]",
        f"[bold]{round(total_fat, 1):.1f}[/bold]",
        f"[bold]{round(total_carbs, 1):.1f}[/bold]",
    )

    return table


def main() -> None:
    console = Console()
    console.print("\n[bold cyan]Nutrition Bot - All Versions Comparison[/bold cyan]\n")
    console.print("What did you eat?", style="bold")
    meal_description = input().strip()
    if not meal_description:
        console.print("[italic red]No meal description provided. Exiting.[/]")
        return

    console.print("\n[dim]Processing with all versions...[/dim]\n")

    # Run all versions
    results = {}
    errors = {}

    # v1: String output
    try:
        results["v1"] = process_meal_v1(meal_description)
    except Exception as e:
        errors["v1"] = str(e)

    # v2: Single agent with structured output
    try:
        results["v2"] = process_meal_v2(meal_description)
    except Exception as e:
        errors["v2"] = str(e)

    # v3: Multi-agent without tools
    try:
        results["v3"] = process_meal_v3(meal_description)
    except Exception as e:
        errors["v3"] = str(e)

    # v4: Multi-agent with database (global)
    try:
        results["v4"] = process_meal_v4(meal_description)
    except Exception as e:
        errors["v4"] = str(e)

    # v5: Full system with dependencies
    try:
        data_path = Path(__file__).parent.parent / "data" / "fda_foods.csv"
        db = FoodDatabase.from_csv(data_path)
        try:
            results["v5"] = process_meal_v5(meal_description, db)
        finally:
            db.close()
    except Exception as e:
        errors["v5"] = str(e)

    # Display results
    console.print("\n" + "=" * 100 + "\n")

    # v1: Text output in a panel
    if "v1" in results:
        v1_panel = Panel(
            results["v1"],
            title="[bold]v1: Basic Conversation[/bold]",
            border_style="blue",
        )
        console.print(v1_panel)
    elif "v1" in errors:
        console.print(f"[red]v1 Error:[/red] {errors['v1']}")

    console.print("\n")

    # v2-v5: Tables displayed individually
    version_info = {
        "v2": "[bold]v2: Typed Output[/bold]",
        "v3": "[bold]v3: Multi-Agent[/bold]",
        "v4": "[bold]v4: + Database[/bold]",
        "v5": "[bold]v5: Full System[/bold]",
    }

    for version in ["v2", "v3", "v4", "v5"]:
        if version in results:
            table = create_nutrition_table(results[version], version_info[version])
            console.print(table)
        elif version in errors:
            error_table = Table(title=f"{version_info[version]} - Error")
            error_table.add_column("Error", style="red")
            error_table.add_row(errors[version])
            console.print(error_table)
        console.print()

    console.print()


if __name__ == "__main__":
    main()
