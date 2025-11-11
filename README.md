# Nutrition Bot

Minimal command-line assistant that estimates meal nutrition using two Claude AI agents via PydanticAI. Enter one meal description, receive a formatted table with per-item macros and totals, then the program exits.

## Setup

1. Install dependencies with `uv sync`.
2. Create a `.env` file with your API key: `CLAUDE_API_KEY=your_key_here`
3. Run the CLI with `uv run python main.py`.

## Architecture

The bot uses two specialized agents working together:

```
User Input: "2 eggs, 1 slice of bread"
           ↓
    ┌──────────────────────────────────┐
    │  Agent 1: Meal Parser (main.py)  │
    │  - Parses meal description       │
    │  - Outputs: list[FoodRequest]    │
    └──────────────────────────────────┘
           ↓
    [FoodRequest(name="eggs", quantity="2"),
     FoodRequest(name="bread", quantity="1 slice")]
           ↓
    ┌────────────────────────────────────────────┐
    │  Agent 2: Nutrition Searcher (per item)    │
    │  - Uses search_foods tool → CSV database   │
    │  - Falls back to Claude's knowledge        │
    │  - Outputs: FoodEntry (with macros)        │
    └────────────────────────────────────────────┘
           ↓
    [FoodEntry(item="Eggs", quantity="2 large", ...),
     FoodEntry(item="Bread", quantity="1 slice", ...)]
           ↓
    Aggregate & Display Table
```

### Agent 1: Meal Parser (`main.py`)

- Takes the user's meal description
- Parses it into a list of `FoodRequest` objects (name + quantity)
- Example: "2 eggs, 1 slice of bread" → `[FoodRequest(name="eggs", quantity="2"), FoodRequest(name="bread", quantity="1 slice")]`

### Agent 2: Nutrition Searcher (`nutrition_searcher.py`)

- Takes a single `FoodRequest`
- Uses a `search_foods` tool to query the local CSV database
- Returns a `FoodEntry` with nutrition info
- If not in database, uses Claude's knowledge to estimate
- Called once per food item by Agent 1

## Food Database

Nutrition data comes from `data/foods.csv` (~25 common items). The search tool does simple keyword matching by looping through each item.

## Example

```
$ uv run python main.py
What did you eat?
2 eggs, 1 slice of bread, 1 tbsp olive oil
┏━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━┳━━━━━━┳━━━━━━━┓
┃ Item      ┃ Quantity ┃ Calories ┃ Protein ┃  Fat ┃ Carbs ┃
┡━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━╇━━━━━━╇━━━━━━━┩
│ Eggs      │ 2 large  │    144.0 │    12.6 │  9.6 │   0.8 │
│ Bread     │ 1 slice  │     80.0 │     3.0 │  1.0 │  15.0 │
│ Olive Oil │ 1 tbsp   │    119.0 │     0.0 │ 13.5 │   0.0 │
│ Total     │          │    343.0 │    15.6 │ 24.1 │  15.8 │
└───────────┴──────────┴──────────┴─────────┴──────┴───────┘
```

Foods not in the database are estimated using Claude's built-in knowledge.
