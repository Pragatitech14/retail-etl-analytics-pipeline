"""Data-quality checks after load: row-count reconciliation + referential integrity.

Run:  python src/data_quality.py     (exit code 1 if any check fails)
"""
import json
import sys

from sqlalchemy import create_engine, text

from config import DATABASE_URL, REPORT_DIR


def scalar(conn, sql):
    return conn.execute(text(sql)).scalar()


def main() -> int:
    engine = create_engine(DATABASE_URL)
    summary = json.loads((REPORT_DIR / "etl_run_summary.json").read_text())
    results = []

    def check(name, passed, detail=""):
        results.append((name, passed, detail))
        print(f"[{'PASS' if passed else 'FAIL'}] {name} {detail}")

    with engine.connect() as c:
        # ---- 1. Row-count reconciliation: raw -> clean -> loaded -------------------
        expected = summary["raw_rows"] - summary["duplicates_removed"] - summary["invalid_rows_rejected"]
        fact_rows = scalar(c, "SELECT COUNT(*) FROM fact_sales")
        check("Raw - duplicates - rejected == clean rows",
              expected == summary["clean_rows"],
              f"({summary['raw_rows']} - {summary['duplicates_removed']} - {summary['invalid_rows_rejected']} = {expected})")
        check("Clean rows == rows in fact_sales", summary["clean_rows"] == fact_rows,
              f"(clean={summary['clean_rows']}, fact={fact_rows})")

        # ---- 2. Referential integrity: no orphan foreign keys ---------------------
        for dim, key in [("dim_customer", "customer_key"), ("dim_product", "product_key"),
                         ("dim_location", "location_key"), ("dim_date", "date_key")]:
            orphans = scalar(c, f"""SELECT COUNT(*) FROM fact_sales f
                                    LEFT JOIN {dim} d ON d.{key} = f.{key}
                                    WHERE d.{key} IS NULL""")
            check(f"No orphan {key} in fact_sales", orphans == 0, f"(orphans={orphans})")

        # ---- 3. Uniqueness + measure sanity ---------------------------------------
        dupes = scalar(c, "SELECT COUNT(*) FROM (SELECT order_id FROM fact_sales GROUP BY order_id HAVING COUNT(*)>1) t")
        check("order_id is unique", dupes == 0, f"(duplicates={dupes})")
        bad = scalar(c, "SELECT COUNT(*) FROM fact_sales WHERE ABS(gross_amount - discount_amount - net_amount) > 0.01")
        check("net = gross - discount for all rows", bad == 0, f"(violations={bad})")
        nulls = scalar(c, """SELECT COUNT(*) FROM fact_sales WHERE date_key IS NULL OR customer_key IS NULL
                             OR product_key IS NULL OR location_key IS NULL""")
        check("No NULL foreign keys", nulls == 0, f"(nulls={nulls})")

        # ---- 4. Revenue reconciliation (Pandas-side total vs database total) -------
        db_total = float(scalar(c, "SELECT COALESCE(SUM(net_amount),0) FROM fact_sales"))
        check("Net revenue in DB == net revenue computed in Pandas",
              abs(db_total - summary["clean_net_revenue"]) < 1.0,
              f"(db={db_total:,.2f}, pandas={summary['clean_net_revenue']:,.2f})")

    failed = [r for r in results if not r[1]]
    (REPORT_DIR / "data_quality_report.json").write_text(
        json.dumps([{"check": n, "passed": p, "detail": d} for n, p, d in results], indent=2))
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
