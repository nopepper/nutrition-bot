from pydantic_ai import Agent
from rich.console import Console

from dotenv import load_dotenv

load_dotenv()


system_prompt = (
    "You are a helpful nutrition assistant. The user will describe what they ate. "
    "Respond conversationally with estimated nutritional information for their meal. "
    "Be friendly and informative."
)

agent = Agent(
    "anthropic:claude-haiku-4-5",
    system_prompt=system_prompt,
)


def main() -> None:
    console = Console()
    console.print("What did you eat?", style="bold")
    meal_description = input().strip()
    if not meal_description:
        console.print("[italic red]No meal description provided. Exiting.[/]")
        return

    response = agent.run_sync(meal_description).output

    console.print(response)


if __name__ == "__main__":
    main()
