import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

project_root = Path(__file__).resolve().parent
load_dotenv(project_root / ".env")

with (project_root / "data/demo/manifest.json").open(
    encoding="utf-8-sig"
) as file:
    documents = json.load(file)

if isinstance(documents, dict):
    documents = documents["value"]

with psycopg.connect(
    host=os.environ["DB_HOST"],
    port=os.environ["DB_PORT"],
    dbname=os.environ["DB_NAME"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
) as connection:
    with connection.cursor() as cursor:
        cursor.execute("SELECT document_id FROM documents;")
        existing_documents = {row[0] for row in cursor.fetchall()}

        links = []

        for document in documents:
            document_id = document["document_id"]

            if document_id not in existing_documents:
                if document_id == "D08":
                    print("Skipped D08 links: document excluded during validation.")
                    continue

                raise ValueError(
                    f"Import document {document_id} before creating its links."
                )

            for asset_id in document["asset_ids"]:
                links.append((asset_id, document_id))

        cursor.executemany(
            """
            INSERT INTO asset_documents (asset_id, document_id)
            VALUES (%s, %s)
            ON CONFLICT (asset_id, document_id) DO NOTHING;
            """,
            links,
        )

        inserted = cursor.rowcount

        cursor.execute("SELECT COUNT(*) FROM asset_documents;")
        total = cursor.fetchone()[0]

print(f"New links inserted: {inserted}")
print(f"Total links in database: {total}")