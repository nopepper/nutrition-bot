# Nutrition Bot

A progressive educational project demonstrating PydanticAI concepts through 5 increasingly sophisticated nutrition tracking systems.

## Educational Versions

This project contains 5 versions showing the evolution from simple LLM conversations to production-ready multi-agent systems:

- **v1**: Basic agent with string output ("just talk to me")
- **v2**: Single agent with typed output and validation
- **v3**: Multi-agent orchestration without tools
- **v4**: Multi-agent with database search tool
- **v5**: Full system with tools, database, and clarification

## Quick Start

1. Install dependencies:

   ```bash
   uv sync
   ```

2. Create a `.env` file with your API key:

   ```bash
   echo "ANTHROPIC_API_KEY=your_key_here" > .env
   ```

3. Run any version:

   ```bash
   uv run -m src.v1.main  # Basic conversation
   uv run -m src.v2.main  # Typed output
   uv run -m src.v3.main  # Multi-agent
   uv run -m src.v4.main  # Database search
   uv run -m src.v5.main  # Full system
   ```

## Architecture Evolution

### v1: The Intern

```text
User → Agent → String response
```

Simple conversational agent that estimates nutrition conversationally.

### v2: The Bureaucrat

```text
User → Agent → list[NutritionInfo] → Table
```

Single agent with structured output and validation constraints.

### v3: The Team

```text
User → Parser Agent → list[FoodRequest] → Nutrition Agent → list[NutritionInfo] → Table
```

Multi-agent orchestration with typed handoffs.

### v4: The Researcher

```text
User → Parser Agent → list[FoodRequest] → Nutrition Agent (+ search tool) → list[NutritionInfo] → Table
```

Adds database search tool for accurate nutrition data.

### v5: The Expert

```text
User → Parser Agent → list[FoodRequest] → Nutrition Agent (+ tools + clarification) → list[NutritionInfo] → Table
```

Full system with database, calculation tools, and user clarification.

## Food Database

Nutrition data comes from `data/fda_foods.csv` (FDA food database). The search tool uses SQLite FTS5 for fast, accurate lookups.

## Example Usage

### v1: Simple conversation

```bash
$ uv run -m src.v1.main
What did you eat?
2 eggs and toast
You had approximately 2 eggs and toast. That's about 250-300 calories with good protein and carbs. The eggs provide about 12g protein and the toast adds around 15g carbs.
```

### v5: Full system

```bash
$ uv run -m src.v5.main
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

## Learning Path

Start with v1 and progress through each version to see:

1. **Basic agent usage** (v1)
2. **Structured output and validation** (v2)
3. **Multi-agent orchestration** (v3)
4. **Tool integration** (v4)
5. **Production patterns** (v5)

## Development

Each version is self-contained in `src/v{1-5}/` and can be run independently. The helper modules in `src/helper/` provide shared functionality like the food database.

## Further Ideas

- Make the main agent also ask for clarification when needed
- Confidence estimation and grounding in nutrition database
- Multiple attempts
