import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

project_root = Path(__file__).resolve().parent
load_dotenv(project_root / ".env")

with (project_root / "data/demo/assets.json").open(
    encoding="utf-8-sig"
) as file:
    assets = json.load(file)

# Support a plain array or an object containing a "value" array.
if isinstance(assets, dict):
    assets = assets["value"]

if not isinstance(assets, list):
    raise ValueError("Expected a list of asset records.")

rows = [
    (
        asset["asset_id"],
        asset["name"],
        asset["type"],
        asset["latitude"],
        asset["longitude"],
        asset["status"],
        asset["region"],
    )
    for asset in assets
]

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
            INSERT INTO assets (
                asset_id, name, type, latitude,
                longitude, status, region
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (asset_id) DO NOTHING;
            """,
            rows,
        )

        print(f"New assets inserted: {cursor.rowcount}")

        cursor.execute("SELECT COUNT(*) FROM assets;")
        print(f"Total assets in database: {cursor.fetchone()[0]}")