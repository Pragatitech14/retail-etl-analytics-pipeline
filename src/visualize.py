"""Run analytical SQL against PostgreSQL and save Matplotlib charts to outputs/charts/.

Run:  python src/visualize.py
"""
import matplotlib

matplotlib.use("Agg")  # no GUI needed
import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import create_engine

from config import CHART_DIR, DATABASE_URL

plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 10})
CHART_DIR.mkdir(parents=True, exist_ok=True)
engine = create_engine(DATABASE_URL)


def q(sql):
    return pd.read_sql(sql, engine)


def top_products():
    df = q("""SELECT p.product_name, SUM(f.net_amount) AS revenue
              FROM fact_sales f JOIN dim_product p USING (product_key)
              GROUP BY p.product_name ORDER BY revenue DESC LIMIT 10""").iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(df["product_name"], df["revenue"] / 1e5, color="#2563eb")
    ax.set(title="Top 10 Products by Revenue", xlabel="Revenue (Rs. lakh)")
    fig.tight_layout(); fig.savefig(CHART_DIR / "01_top_products.png"); plt.close(fig)


def monthly_trend():
    df = q("""SELECT d.year, d.month, SUM(f.net_amount) AS revenue
              FROM fact_sales f JOIN dim_date d USING (date_key)
              GROUP BY d.year, d.month ORDER BY d.year, d.month""")
    df["label"] = df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(df["label"], df["revenue"] / 1e5, marker="o", color="#059669")
    ax.set(title="Monthly Revenue Trend", ylabel="Revenue (Rs. lakh)")
    ax.tick_params(axis="x", rotation=60)
    fig.tight_layout(); fig.savefig(CHART_DIR / "02_monthly_trend.png"); plt.close(fig)


def mom_growth():
    df = q("""WITH m AS (SELECT d.year, d.month, SUM(f.net_amount) AS revenue
                         FROM fact_sales f JOIN dim_date d USING (date_key) GROUP BY d.year, d.month)
              SELECT year, month,
                     100.0*(revenue - LAG(revenue) OVER (ORDER BY year, month))
                     / NULLIF(LAG(revenue) OVER (ORDER BY year, month),0) AS growth
              FROM m ORDER BY year, month""").dropna()
    df["label"] = df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2)
    colors = ["#16a34a" if g >= 0 else "#dc2626" for g in df["growth"]]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(df["label"], df["growth"], color=colors)
    ax.axhline(0, color="black", lw=0.8)
    ax.set(title="Month-over-Month Revenue Growth (LAG)", ylabel="Growth %")
    ax.tick_params(axis="x", rotation=60)
    fig.tight_layout(); fig.savefig(CHART_DIR / "03_mom_growth.png"); plt.close(fig)


def category_share():
    df = q("""SELECT p.category, SUM(f.net_amount) AS revenue
              FROM fact_sales f JOIN dim_product p USING (product_key)
              GROUP BY p.category ORDER BY revenue DESC""")
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(df["revenue"], labels=df["category"], autopct="%1.1f%%", startangle=90,
           wedgeprops={"width": 0.45})
    ax.set_title("Revenue Share by Category")
    fig.tight_layout(); fig.savefig(CHART_DIR / "04_category_share.png"); plt.close(fig)


def top_customers():
    df = q("""SELECT c.customer_name || ' (' || c.customer_id || ')' AS customer, SUM(f.net_amount) AS spent
              FROM fact_sales f JOIN dim_customer c USING (customer_key)
              GROUP BY c.customer_id, c.customer_name
              HAVING SUM(f.net_amount) > (SELECT AVG(t) FROM (SELECT SUM(net_amount) t FROM fact_sales GROUP BY customer_key) x)
              ORDER BY spent DESC LIMIT 10""").iloc[::-1]
    avg = q("SELECT AVG(t) a FROM (SELECT SUM(net_amount) t FROM fact_sales GROUP BY customer_key) x")["a"][0]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(df["customer"], df["spent"] / 1e5, color="#7c3aed")
    ax.axvline(avg / 1e5, color="red", ls="--", label=f"Average customer = Rs. {avg/1e5:.2f} lakh")
    ax.set(title="Top 10 Above-Average Customers", xlabel="Total spend (Rs. lakh)")
    ax.legend(); fig.tight_layout(); fig.savefig(CHART_DIR / "05_top_customers.png"); plt.close(fig)


def region_revenue():
    df = q("""SELECT l.region, d.year, SUM(f.net_amount) AS revenue
              FROM fact_sales f JOIN dim_location l USING (location_key) JOIN dim_date d USING (date_key)
              GROUP BY l.region, d.year ORDER BY l.region, d.year""")
    pv = df.pivot(index="region", columns="year", values="revenue") / 1e5
    ax = pv.plot(kind="bar", figsize=(7, 4.5), color=["#f59e0b", "#0ea5e9"])
    ax.set(title="Revenue by Region and Year", ylabel="Revenue (Rs. lakh)", xlabel="")
    ax.tick_params(axis="x", rotation=0)
    plt.tight_layout(); plt.savefig(CHART_DIR / "06_region_revenue.png"); plt.close()


if __name__ == "__main__":
    for fn in (top_products, monthly_trend, mom_growth, category_share, top_customers, region_revenue):
        fn()
        print("saved", fn.__name__)
