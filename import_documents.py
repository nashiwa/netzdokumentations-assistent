import json
import os
from graphlib import TopologicalSorter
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

required_fields = (
    "document_id",
    "filename",
    "title",
    "version",
    "valid_from",
    "lifecycle_status",
    "language",
)

valid_documents = {}

for document in documents:
    missing = [
        field
        for field in required_fields
        if document.get(field) is None or document.get(field) == ""
    ]

    if missing:
        print(
            f"Skipped {document.get('document_id', 'unknown')}: "
            f"missing {', '.join(missing)}"
        )
        continue

    document_id = document["document_id"]

    if document_id in valid_documents:
        raise ValueError(f"Duplicate document ID: {document_id}")

    valid_documents[document_id] = document

# Insert older documents before documents that replace them.
dependencies = {}

for document_id, document in valid_documents.items():
    previous_id = document.get("supersedes_document_id")

    if previous_id and previous_id not in valid_documents:
        raise ValueError(f"Missing predecessor: {previous_id}")

    dependencies[document_id] = [previous_id] if previous_id else []

inserted = 0

with psycopg.connect(
    host=os.environ["DB_HOST"],
    port=os.environ["DB_PORT"],
    dbname=os.environ["DB_NAME"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
) as connection:
    with connection.cursor() as cursor:
        for document_id in TopologicalSorter(dependencies).static_order():
            document = valid_documents[document_id]

            cursor.execute(
                """
                INSERT INTO documents (
                    document_id, filename, title, version,
                    valid_from, lifecycle_status,
                    supersedes_document_id, language
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (document_id) DO NOTHING;
                """,
                (
                    document_id,
                    document["filename"],
                    document["title"],
                    document["version"],
                    document["valid_from"],
                    document["lifecycle_status"],
                    document.get("supersedes_document_id"),
                    document["language"],
                ),
            )

            inserted += cursor.rowcount

        cursor.execute("SELECT COUNT(*) FROM documents;")
        total = cursor.fetchone()[0]

print(f"New documents inserted: {inserted}")
print(f"Total documents in database: {total}")