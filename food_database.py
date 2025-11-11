import sqlite3
from pathlib import Path

import polars as pl
from rich.console import Console
from rich.progress import (
    Progress,
    SpinnerColumn,
    BarColumn,
    TextColumn,
    TimeElapsedColumn,
)


class FoodDatabase:
    def __init__(self, db_path: Path, conn: sqlite3.Connection):
        """Initialize FoodDatabase with SQLite connection."""
        self._db_path = db_path
        self._conn = conn

    @classmethod
    def from_csv(
        cls, path: Path, show_progress: bool = True, use_cache: bool = True
    ) -> "FoodDatabase":
        """Load food database from CSV using SQLite FTS5 for fast search."""
        console = Console()
        db_path = path.with_suffix(path.suffix + ".db")

        # Check if we need to rebuild
        needs_rebuild = True
        if use_cache:
            if not db_path.exists():
                needs_rebuild = True
            else:
                try:
                    csv_mtime = path.stat().st_mtime
                    db_mtime = db_path.stat().st_mtime
                    needs_rebuild = db_mtime < csv_mtime
                except OSError:
                    needs_rebuild = True

        conn = sqlite3.connect(str(db_path), check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")  # Better concurrency

        if needs_rebuild:
            if show_progress:
                console.print("[blue]Building SQLite FTS5 index...[/blue]")

            # Drop existing table if it exists
            conn.execute("DROP TABLE IF EXISTS foods")

            # Create FTS5 virtual table for full-text search
            # UNINDEXED columns are stored but not indexed (faster inserts)
            conn.execute("""
                CREATE VIRTUAL TABLE foods USING fts5(
                    name,
                    serving,
                    calories UNINDEXED,
                    protein UNINDEXED,
                    fat UNINDEXED,
                    carbs UNINDEXED,
                    tokenize = 'porter'
                )
            """)

            # Load CSV with Polars
            if show_progress:
                console.print("[blue]Loading food records with Polars...[/blue]")

            df = (
                pl.read_csv(str(path))
                .with_columns(
                    [
                        pl.col("item").fill_null(""),
                        pl.col("serving").fill_null(""),
                        pl.col("calories").fill_null(0.0),
                        pl.col("protein").fill_null(0.0),
                        pl.col("fat").fill_null(0.0),
                        pl.col("carbs").fill_null(0.0),
                    ]
                )
                .filter(pl.col("item").str.strip_chars() != "")
            )

            # Insert data in batches for better performance
            batch_size = 10000
            total_rows = len(df)

            if show_progress:
                progress = Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    BarColumn(),
                    TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                    TextColumn("({task.completed}/{task.total})"),
                    TimeElapsedColumn(),
                    console=console,
                )
                with progress:
                    task = progress.add_task("Inserting records...", total=total_rows)

                    rows = df.to_dicts()
                    for i in range(0, total_rows, batch_size):
                        batch = rows[i : i + batch_size]
                        conn.executemany(
                            """
                            INSERT INTO foods(name, serving, calories, protein, fat, carbs)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            [
                                (
                                    str(row["item"]).strip(),
                                    str(row["serving"]).strip(),
                                    float(row["calories"]),
                                    float(row["protein"]),
                                    float(row["fat"]),
                                    float(row["carbs"]),
                                )
                                for row in batch
                            ],
                        )
                        progress.update(task, advance=len(batch))

            else:
                # Fast path without progress bar
                rows = df.to_dicts()
                for i in range(0, total_rows, batch_size):
                    batch = rows[i : i + batch_size]
                    conn.executemany(
                        """
                        INSERT INTO foods(name, serving, calories, protein, fat, carbs)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        [
                            (
                                str(row["item"]).strip(),
                                str(row["serving"]).strip(),
                                float(row["calories"]),
                                float(row["protein"]),
                                float(row["fat"]),
                                float(row["carbs"]),
                            )
                            for row in batch
                        ],
                    )

            conn.commit()
            if show_progress:
                console.print("[green]SQLite FTS5 index built successfully[/green]")
        else:
            if show_progress:
                console.print("[green]Using existing SQLite FTS5 index[/green]")

        return cls(db_path, conn)

    def search_foods(self, keywords: str, max_results: int = 10) -> str:
        """Search for foods in the database by keywords using FTS5. Returns formatted nutrition info."""
        if not keywords.strip():
            return "No matching foods found in database."

        # Escape special FTS5 characters and build query
        # FTS5 uses double quotes for phrases, but we'll use simple term matching
        query_terms = keywords.strip().split()
        if not query_terms:
            return "No matching foods found in database."

        # Build FTS5 query: use AND by default (all terms must match)
        # Escape double quotes and wrap terms
        escaped_terms = [term.replace('"', '""') for term in query_terms]
        fts_query = " AND ".join(f'"{term}"' for term in escaped_terms)

        try:
            # Use FTS5's built-in ranking (bm25)
            # rank is a special column that provides relevance score
            cursor = self._conn.execute(
                """
                SELECT name, serving, calories, protein, fat, carbs
                FROM foods
                WHERE foods MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (fts_query, max_results),
            )
            results = cursor.fetchall()
        except sqlite3.OperationalError:
            # Fallback: try without phrase matching
            fts_query = " ".join(escaped_terms)
            try:
                cursor = self._conn.execute(
                    """
                    SELECT name, serving, calories, protein, fat, carbs
                    FROM foods
                    WHERE foods MATCH ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts_query, max_results),
                )
                results = cursor.fetchall()
            except sqlite3.OperationalError:
                return "No matching foods found in database."

        if not results:
            return "No matching foods found in database."

        result_lines = ["Found matching foods:"]
        for name, serving, calories, protein, fat, carbs in results:
            result_lines.append(
                f"- {name} ({serving}): "
                f"{calories} cal, {protein}g protein, "
                f"{fat}g fat, {carbs}g carbs"
            )

        return "\n".join(result_lines)

    def close(self):
        """Close database connection explicitly."""
        if hasattr(self, "_conn") and self._conn:
            self._conn.close()
            self._conn = None

    def __del__(self):
        """Close database connection on cleanup."""
        try:
            self.close()
        except Exception:
            pass  # Ignore errors during cleanup


# Singleton instance
_workspace_root = Path(__file__).resolve().parent
_food_data_path = _workspace_root / "data" / "fda_foods.csv"
_database: FoodDatabase | None = None


def _get_database() -> FoodDatabase:
    """Get or create the singleton database instance."""
    global _database
    if _database is None:
        _database = FoodDatabase.from_csv(_food_data_path)
    return _database


def search_foods(keywords: str, max_results: int = 10) -> str:
    """Search for foods in the database by keywords. Returns formatted nutrition info.

    This is a global function that uses the singleton FoodDatabase instance.

    Args:
        keywords: Search keywords to find matching foods
        max_results: Maximum number of results to return (default: 10)

    Returns:
        Formatted string with matching foods and their nutrition information
    """
    db = _get_database()
    return db.search_foods(keywords, max_results=max_results)
