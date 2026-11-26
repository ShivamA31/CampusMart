from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


DATA_FILE = Path(__file__).resolve().parent / "campusmart_listings.csv"
RUPEE = "₹"


@st.cache_data
def load_data():
    """Load the marketplace's listing records from the project CSV file."""
    data = pd.read_csv(DATA_FILE, parse_dates=["listed_date", "sale_date"])
    data["price"] = pd.to_numeric(data["price"], errors="coerce").fillna(0)
    data["sale_price"] = pd.to_numeric(data["sale_price"], errors="coerce").fillna(0)
    return data


def dashboard_page():
    st.set_page_config(page_title="CampusMart Dashboard", page_icon="🛍️", layout="wide")
    data = load_data()

    st.sidebar.title("🛍️ CampusMart")
    st.sidebar.caption("Second-hand marketplace · Analytics dashboard")
    categories = ["All categories"] + sorted(data["category"].dropna().unique().tolist())
    selected_category = st.sidebar.selectbox("Category", categories)
    conditions = ["All conditions"] + sorted(data["condition"].dropna().unique().tolist())
    selected_condition = st.sidebar.selectbox("Condition", conditions)

    filtered = data.copy()
    if selected_category != "All categories":
        filtered = filtered[filtered["category"] == selected_category]
    if selected_condition != "All conditions":
        filtered = filtered[filtered["condition"] == selected_condition]

    st.title("CampusMart Dashboard")
    st.caption("A snapshot of second-hand listings and sales across the campus marketplace.")

    if filtered.empty:
        st.info("No listings match these filters. Choose different filters in the sidebar.")
        return

    sold = filtered[filtered["status"].str.lower() == "sold"]
    available_count = int((filtered["status"].str.lower() == "available").sum())
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total listings", f"{len(filtered):,}")
    k2.metric("Available", f"{available_count:,}")
    k3.metric("Sold", f"{len(sold):,}")
    k4.metric("Sales value", f"{RUPEE}{sold['sale_price'].sum():,.0f}")

    left, right = st.columns(2)
    by_category = (
        filtered.groupby("category", as_index=False).size().rename(columns={"size": "Listings"})
    )
    left.plotly_chart(
        px.bar(
            by_category,
            x="category",
            y="Listings",
            color="category",
            title="Listings by category",
            labels={"category": "Category"},
        ),
        width="stretch",
    )

    by_condition = (
        filtered.groupby("condition", as_index=False).size().rename(columns={"size": "Items"})
    )
    right.plotly_chart(
        px.pie(by_condition, names="condition", values="Items", hole=0.48,
               title="Items by condition"),
        width="stretch",
    )

    left, right = st.columns(2)
    avg_price = filtered.groupby("category", as_index=False)["price"].mean()
    avg_price["price"] = avg_price["price"].round(0)
    left.plotly_chart(
        px.bar(
            avg_price,
            x="category",
            y="price",
            color="category",
            title="Average asking price by category",
            labels={"category": "Category", "price": f"Average price ({RUPEE})"},
        ),
        width="stretch",
    )

    listed_per_day = filtered.groupby("listed_date").size().rename("Listings")
    sold_per_day = sold.groupby("sale_date").size().rename("Sales")
    trend = pd.concat([listed_per_day, sold_per_day], axis=1).fillna(0).reset_index()
    trend = trend.rename(columns={"index": "date", "listed_date": "date", "sale_date": "date"})
    date_column = "date" if "date" in trend.columns else trend.columns[0]
    right.plotly_chart(
        px.line(
            trend.sort_values(date_column),
            x=date_column,
            y=[column for column in ("Listings", "Sales") if column in trend.columns],
            markers=True,
            title="Listings and sales over time",
            labels={date_column: "Date", "value": "Items", "variable": "Activity"},
        ),
        width="stretch",
    )

    st.subheader("Recent listings")
    recent = filtered.sort_values("listed_date", ascending=False).head(12)
    display = recent[["title", "category", "condition", "price", "status", "listed_date", "seller"]]
    display = display.rename(
        columns={
            "title": "Item",
            "category": "Category",
            "condition": "Condition",
            "price": "Price (₹)",
            "status": "Status",
            "listed_date": "Listed",
            "seller": "Seller",
        }
    )
    display["Listed"] = display["Listed"].dt.strftime("%d %b %Y")
    display["Price (₹)"] = display["Price (₹)"].map(lambda price: f"₹{price:,.0f}")
    st.dataframe(display, width="stretch", hide_index=True)
    st.caption(f"Showing {len(filtered):,} of {len(data):,} rows from campusmart_listings.csv")


if __name__ == "__main__":
    dashboard_page()
