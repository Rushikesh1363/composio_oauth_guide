import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, List, Optional

from schemas import OAuthGuide

DB_PATH = Path(
    os.getenv(
        "DATABASE_PATH",
        str(Path(__file__).resolve().parent / "oauth_guides.db"),
    )
)


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(seed_guides: Optional[List[OAuthGuide]] = None) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS guides (
                slug TEXT PRIMARY KEY,
                app_name TEXT NOT NULL,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                is_seeded INTEGER NOT NULL DEFAULT 0,
                data_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_guides_difficulty ON guides(difficulty)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_guides_seeded ON guides(is_seeded)"
        )

    if seed_guides:
        for guide in seed_guides:
            existing = get_guide(guide.slug)
            if existing is None or existing.is_seeded:
                upsert_guide(guide)


def upsert_guide(guide: OAuthGuide) -> OAuthGuide:
    now = datetime.now(timezone.utc).isoformat()
    payload = guide.model_dump_json()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO guides (slug, app_name, category, difficulty, is_seeded, data_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                app_name = excluded.app_name,
                category = excluded.category,
                difficulty = excluded.difficulty,
                is_seeded = excluded.is_seeded,
                data_json = excluded.data_json,
                updated_at = excluded.updated_at
            """,
            (
                guide.slug,
                guide.app_name,
                guide.category,
                guide.difficulty,
                1 if guide.is_seeded else 0,
                payload,
                now,
                now,
            ),
        )
    return guide


def get_guide(slug: str) -> Optional[OAuthGuide]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT data_json FROM guides WHERE slug = ?", (slug.lower().strip(),)
        ).fetchone()
    if row is None:
        return None
    return OAuthGuide.model_validate_json(row["data_json"])


def find_guide_by_query(query: str) -> Optional[OAuthGuide]:
    normalized = query.strip().lower()
    with get_connection() as conn:
        rows = conn.execute("SELECT slug, app_name, data_json FROM guides").fetchall()
    for row in rows:
        if row["slug"] == normalized or row["app_name"].lower() == normalized:
            return OAuthGuide.model_validate_json(row["data_json"])
    return None


def list_guides(
    difficulty: Optional[str] = None, search: Optional[str] = None
) -> List[OAuthGuide]:
    query = "SELECT data_json FROM guides WHERE 1=1"
    params: List[str] = []

    if difficulty and difficulty.lower() != "all":
        query += " AND LOWER(difficulty) = ?"
        params.append(difficulty.lower().strip())

    if search and search.strip():
        like = f"%{search.strip().lower()}%"
        query += " AND (LOWER(app_name) LIKE ? OR LOWER(category) LIKE ? OR LOWER(slug) LIKE ? OR LOWER(data_json) LIKE ?)"
        params.extend([like, like, like, like])

    query += """
        ORDER BY
            is_seeded DESC,
            CASE slug
                WHEN 'github' THEN 1
                WHEN 'slack' THEN 2
                WHEN 'google-gmail' THEN 3
                WHEN 'notion' THEN 4
                WHEN 'hubspot' THEN 5
                ELSE 99
            END ASC,
            updated_at DESC
    """

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [OAuthGuide.model_validate_json(row["data_json"]) for row in rows]
