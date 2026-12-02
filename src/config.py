"""Central configuration: paths and database connection."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

RAW_CSV = ROOT / "data" / "raw" / "retail_sales_raw.csv"
SQL_DIR = ROOT / "sql"
CHART_DIR = ROOT / "outputs" / "charts"
REPORT_DIR = ROOT / "outputs"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/retail_dw",
)
