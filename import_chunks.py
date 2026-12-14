import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

project_root = Path(__file__).resolve().parent
load_dotenv(project_root / ".env")

chunks_path = project_root / "data/processed/chunks.jsonl"
rows = []

with chunks_path.open(encoding="utf-8") as file:
    for line in file:
        if not line.strip():
            continue

        chunk = json.loads(line)

        # The current ingestion code creates one chunk per page.
        chunk_index = 1

        rows.append(
            (
                chunk["chunk_id"],
                chunk["document_id"],
                chunk["page_number"],
                chunk_index,
                chunk["text"],
            )
        )

with psycopg.connect(
    host=os.environ["DB_HOST"],
    port=os.environ["DB_PORT"],
    dbname=os.environ["DB_NAME"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
) as connection:
    with connection.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO chunks (
                chunk_id, document_id, page_number,
                chunk_index, text
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (chunk_id) DO NOTHING;
            """,
            rows,
        )

        inserted = cursor.rowcount

        cursor.execute("SELECT COUNT(*) FROM chunks;")
        total = cursor.fetchone()[0]

print(f"New chunks inserted: {inserted}")
print(f"Total chunks in database: {total}")