"""Execute every query in sql/02_analytics_queries.sql and export results to CSV.

Run:  python src/run_analytics.py
"""
import pandas as pd
from sqlalchemy import create_engine

from config import DATABASE_URL, REPORT_DIR, SQL_DIR

NAMES = ["q1_top3_products_per_category", "q2_top10_products", "q3_monthly_mom_growth",
         "q4_above_avg_customers", "q5_city_rank_in_region", "q6_quarter_payment_mode"]


def main():
    engine = create_engine(DATABASE_URL)
    out = REPORT_DIR / "query_results"
    out.mkdir(parents=True, exist_ok=True)
    raw = (SQL_DIR / "02_analytics_queries.sql").read_text()
    # drop "-- comment" lines (they may contain % which confuses the DB driver), then split on ;
    body = "\n".join(l for l in raw.splitlines() if not l.strip().startswith("--"))
    queries = [s.strip() for s in body.split(";") if "SELECT" in s.upper()]
    for name, sql in zip(NAMES, queries):
        df = pd.read_sql(sql, engine)
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"{name}: {len(df)} rows")
        print(df.head(5).to_string(index=False), "\n")


if __name__ == "__main__":
    main()
