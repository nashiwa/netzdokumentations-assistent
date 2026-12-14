import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

project_root = Path(__file__).resolve().parent.parent
load_dotenv(project_root / ".env")


def load_current_chunks(selected_asset_id):
    """Load current document chunks for one asset from PostgreSQL."""
    with psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        row_factory=dict_row,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT asset_id FROM assets WHERE asset_id = %s;",
                (selected_asset_id,),
            )

            if cursor.fetchone() is None:
                raise ValueError(f"Unknown asset ID: {selected_asset_id}")

            cursor.execute(
                """
                SELECT
                    c.chunk_id,
                    c.document_id,
                    c.page_number,
                    c.chunk_index,
                    c.text,
                    d.title,
                    d.version
                FROM chunks AS c
                JOIN documents AS d
                    ON d.document_id = c.document_id
                JOIN asset_documents AS ad
                    ON ad.document_id = d.document_id
                WHERE ad.asset_id = %s
                  AND d.lifecycle_status = 'current'
                ORDER BY c.document_id, c.page_number, c.chunk_index;
                """,
                (selected_asset_id,),
            )

            return cursor.fetchall()

def load_assets():
    """Load all assets for the station dropdown and map."""
    with psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        row_factory=dict_row,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    asset_id,
                    name,
                    type,
                    latitude,
                    longitude,
                    status,
                    region
                FROM assets
                ORDER BY asset_id;
            """)

            return cursor.fetchall()