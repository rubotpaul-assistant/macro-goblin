# Macro Goblin

Read the label once. Macro Goblin saves a food's per-serving numbers and uses
them to log what you ate, whether that was half a serving or seconds. Each
entry keeps its own snapshot, so fixing tomorrow's recipe won't rewrite
yesterday's lunch.

## Log half a serving

From the repository root with uv installed, try this example with a dedicated
local database. The numbers are illustrative, entered by hand.

```sh
uv sync --locked --all-extras --dev
export MACRO_DATABASE_PATH=./data/macro-example.sqlite3
uv run macro item add "Example yogurt" --serving "1 cup" \
  --calories 160 --protein-g 12 --carbs-g 19 --fat-g 4 --source manual
uv run macro log item --item "Example yogurt" --servings 0.5
uv run macro history recent --limit 1
```

The entry records 80 calories and 6 grams of protein. Each user has their own
food catalog and history. Use `uv run macro --help` to explore users, food
search, summaries, and sync.

## Where the numbers come from

An OpenClaw agent can transcribe a label or estimate a meal from a description.
The source travels with the data so you can tell a label, an estimate, and a
manual entry apart. The CLI validates the values and scales them using decimal
arithmetic. See the [label acceptance guide](docs/label-acceptance.md) for how
to handle incomplete label information.

SQLite holds the records. Optional Google Sheets sync publishes a Macro Log
view of them. The [runtime configuration](macro_tracker/config.py) defines
database, user, and spreadsheet settings.
