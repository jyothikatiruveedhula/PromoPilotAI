
import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="PromoPilot AI",
    page_icon="🛍️",
    layout="wide"
)

# ==================================================
# DATABASE CONFIGURATION
# ==================================================

DB_NAME = "promopilot.db"

SAMPLE_PRODUCTS = [
    # Hyderabad
    ("Hyderabad", "Face Wash", "Beauty", 200, 300, 180, "High"),
    ("Hyderabad", "Shampoo", "Beauty", 8, 250, 170, "High"),
    ("Hyderabad", "Sunscreen", "Beauty", 120, 500, 300, "Low"),

    # Vijayawada
    ("Vijayawada", "Rice", "Grocery", 300, 800, 650, "High"),
    ("Vijayawada", "Cooking Oil", "Grocery", 40, 180, 145, "Medium"),
    ("Vijayawada", "Biscuits", "Food", 500, 30, 18, "High"),

    # Guntur
    ("Guntur", "Soap", "Personal Care", 250, 50, 30, "Medium"),
    ("Guntur", "Body Lotion", "Beauty", 150, 400, 240, "Low"),
    ("Guntur", "Rice", "Grocery", 100, 800, 650, "High"),

    # Chennai
    ("Chennai", "Shampoo", "Beauty", 180, 250, 170, "High"),
    ("Chennai", "Face Wash", "Beauty", 90, 300, 180, "Medium"),
    ("Chennai", "Cooking Oil", "Grocery", 15, 180, 145, "High")
]


def get_connection():
    return sqlite3.connect(DB_NAME)


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS regional_products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                region TEXT NOT NULL,
                product TEXT NOT NULL,
                category TEXT NOT NULL,
                stock INTEGER NOT NULL,
                price REAL NOT NULL,
                cost REAL NOT NULL,
                demand TEXT NOT NULL,
                UNIQUE(region, product)
            )
        """)

        count = connection.execute(
            "SELECT COUNT(*) FROM regional_products"
        ).fetchone()[0]

        if count == 0:
            connection.executemany("""
                INSERT INTO regional_products
                (region, product, category, stock, price, cost, demand)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, SAMPLE_PRODUCTS)


def load_products(region):

    with get_connection() as connection:

        products = pd.read_sql_query("""
            SELECT
                product AS Product,
                category AS Category,
                stock AS Stock,
                price AS Price,
                cost AS Cost,
                demand AS Demand
            FROM regional_products
            WHERE region = ?
            ORDER BY product
        """, connection, params=(region,))

    return products


# ==================================================
# CUSTOM DESIGN
# ==================================================

st.markdown("""
<style>
.stApp {
    background-color: #f5f7fb;
}

h1 {
    color: #172554;
    font-weight: 800;
}

h2, h3 {
    color: #1e3a8a;
}

[data-testid="stMetric"] {
    background-color: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
}

.stButton button {
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# HEADER
# ==================================================

st.title("🛍️ PromoPilot AI")

st.subheader(
    "AI-Driven Personalized Promotion & Inventory Alignment Planner"
)

st.write(
    "An intelligent retail decision-support platform that helps "
    "businesses optimize promotions, manage inventory and protect profits."
)

st.divider()


# ==================================================
# DATABASE INITIALIZATION
# ==================================================

initialize_database()


# ==================================================
# SIDEBAR SETTINGS
# ==================================================

st.sidebar.title("⚙️ Planner Settings")

segment = st.sidebar.selectbox(
    "Customer Segment",
    ["Regular", "Premium", "Budget"],
    key="customer_segment"
)

region = st.sidebar.selectbox(
    "Select Region",
    ["Hyderabad", "Vijayawada", "Guntur", "Chennai"],
    key="selected_region"
)

preferences = {
    "Regular": ["Beauty", "Food"],
    "Premium": ["Beauty", "Personal Care"],
    "Budget": ["Grocery", "Food"]
}

st.sidebar.divider()

st.sidebar.subheader("Customer Preferences")

for category in preferences[segment]:
    st.sidebar.write("✓", category)


# ==================================================
# CSV INVENTORY UPLOAD
# ==================================================

st.sidebar.divider()
st.sidebar.header("📂 Upload Your Inventory")

uploaded_file = st.sidebar.file_uploader(
    "Upload Product CSV",
    type=["csv"],
    key="inventory_upload"
)

# Load database products by default
products = load_products(region)

if uploaded_file is not None:

    try:

        if uploaded_file.size == 0:
            st.sidebar.error("The uploaded CSV file is empty.")

        else:

            uploaded_products = pd.read_csv(uploaded_file)

            required_columns = [
                "Product",
                "Category",
                "Stock",
                "Price",
                "Cost",
                "Demand"
            ]

            missing_columns = [
                col for col in required_columns
                if col not in uploaded_products.columns
            ]

            if missing_columns:

                st.sidebar.error(
                    "Missing CSV columns: " +
                    ", ".join(missing_columns)
                )

            else:

                uploaded_products = uploaded_products.copy()

                # Optional region filtering
                if "Region" in uploaded_products.columns:

                    uploaded_products["Region"] = (
                        uploaded_products["Region"]
                        .astype(str)
                        .str.strip()
                    )

                    uploaded_products = uploaded_products[
                        uploaded_products["Region"].str.lower()
                        == region.lower()
                    ]

                # Keep only required columns
                uploaded_products = uploaded_products[
                    required_columns
                ].copy()

                # Convert numeric columns
                for col in ["Stock", "Price", "Cost"]:
                    uploaded_products[col] = pd.to_numeric(
                        uploaded_products[col],
                        errors="coerce"
                    )

                # Clean text columns
                for col in ["Product", "Category", "Demand"]:
                    uploaded_products[col] = (
                        uploaded_products[col]
                        .astype("string")
                        .str.strip()
                    )

                # Remove invalid records
                uploaded_products = uploaded_products.dropna(
                    subset=required_columns
                )

                uploaded_products = uploaded_products[
                    (uploaded_products["Product"] != "") &
                    (uploaded_products["Category"] != "") &
                    (uploaded_products["Demand"] != "")
                ]

                # Validate values
                valid_demand = ["High", "Medium", "Low"]

                uploaded_products = uploaded_products[
                    (uploaded_products["Stock"] >= 0) &
                    (uploaded_products["Price"] > 0) &
                    (uploaded_products["Cost"] >= 0) &
                    (uploaded_products["Cost"] < uploaded_products["Price"]) &
                    (uploaded_products["Demand"].str.title().isin(valid_demand))
                ].copy()

                uploaded_products["Demand"] = (
                    uploaded_products["Demand"].str.title()
                )

                if uploaded_products.empty:

                    if "Region" in pd.read_csv(
                        uploaded_file
                    ).columns:
                        st.sidebar.warning(
                            "No valid products found for the selected region."
                        )
                    else:
                        st.sidebar.error(
                            "No valid product records found in the CSV."
                        )

                else:

                    products = uploaded_products.reset_index(drop=True)

                    st.sidebar.success(
                        f"CSV loaded: {len(products)} products"
                    )

    except pd.errors.EmptyDataError:

        st.sidebar.error(
            "CSV file is empty or has no column headings."
        )

    except Exception as e:

        st.sidebar.error(
            f"Unable to read CSV: {e}"
        )

# Display data source
if uploaded_file is not None:
    st.sidebar.info("Data source: Uploaded CSV")
else:
    st.sidebar.info(f"Data source: {region} database")


# ==================================================
# CHECK PRODUCT DATA
# ==================================================

if products.empty:

    st.warning(
        "No products available for this region. "
        "Upload a valid CSV or choose another region."
    )

    st.stop()


# ==================================================
# PROMOTION RECOMMENDATION ENGINE
# ==================================================

def recommend_promotion(row, segment):

    stock = row["Stock"]
    price = row["Price"]
    cost = row["Cost"]
    demand = row["Demand"]

    margin = ((price - cost) / price) * 100

    # Low inventory protection
    if stock < 20:
        return 0, "Low stock - avoid promotion", "High"

    # Profit protection
    if margin <= 10:
        return 0, "Low profit margin", "Medium"

    # Discount calculation
    if demand == "High" and stock >= 100:
        discount = 10

    elif demand == "Low" and stock >= 100:
        discount = 15

    elif stock >= 50:
        discount = 5

    else:
        discount = 0

    # Maintain at least 10% profit margin
    max_discount = max(
        0,
        ((price - cost - price * 0.10) / price) * 100
    )

    discount = min(discount, max_discount)

    # Customer preference matching
    if row["Category"] in preferences[segment]:
        reason = "Matches customer preferences"
    else:
        reason = "Inventory-based recommendation"

    if demand == "High":
        reason += " | High demand"

    elif demand == "Low":
        reason += " | Improve slow-moving sales"

    risk = "Low" if stock >= 100 else "Medium"

    return round(discount, 2), reason, risk


# ==================================================
# GENERATE RECOMMENDATIONS
# ==================================================

results = []

for _, row in products.iterrows():

    discount, reason, risk = recommend_promotion(
        row,
        segment
    )

    selling_price = row["Price"] * (
        1 - discount / 100
    )

    profit = selling_price - row["Cost"]

    profit_margin = (
        profit / selling_price * 100
        if selling_price > 0 else 0
    )

    results.append({

        "Product": row["Product"],
        "Category": row["Category"],
        "Stock": row["Stock"],
        "Demand": row["Demand"],
        "Discount (%)": round(discount, 2),
        "Original Price": row["Price"],
        "New Price": round(selling_price, 2),
        "Profit / Unit": round(profit, 2),
        "Profit Margin (%)": round(profit_margin, 2),
        "Reason": reason,
        "Risk": risk
    })

recommendations = pd.DataFrame(results)


# ==================================================
# DASHBOARD METRICS
# ==================================================

st.header("📊 Retailer Dashboard")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Products",
    len(products)
)

col2.metric(
    "Total Inventory",
    int(products["Stock"].sum())
)

col3.metric(
    "Recommended Offers",
    int((recommendations["Discount (%)"] > 0).sum())
)

col4.metric(
    "Low Stock Alerts",
    int((products["Stock"] < 20).sum())
)

st.divider()


# ==================================================
# CUSTOMER INSIGHTS
# ==================================================

st.header("👥 Customer Insights")

st.info(
    f"Customer Segment: {segment} | "
    f"Region: {region} | "
    f"Preferred Categories: "
    f"{', '.join(preferences[segment])}"
)

st.write(
    "The planner uses the selected customer segment "
    "to identify relevant product categories."
)


# ==================================================
# INVENTORY OVERVIEW
# ==================================================

st.header("📦 Inventory Overview")

fig = px.bar(
    products,
    x="Product",
    y="Stock",
    color="Demand",
    title="Product Stock Availability",
    text="Stock",
    template="plotly_white"
)

fig.update_layout(
    xaxis_title="Product",
    yaxis_title="Available Stock"
)

st.plotly_chart(fig, width="stretch")


# ==================================================
# SMART PROMOTION TABLE
# ==================================================

st.header("🎯 Smart Promotion Recommendations")

st.dataframe(
    recommendations,
    width="stretch",
    hide_index=True
)


# ==================================================
# PROMOTION EXPLANATIONS
# ==================================================

st.header("💡 Why These Promotions?")

for _, row in recommendations.iterrows():

    with st.expander(row["Product"]):

        st.write("**Recommendation:**", row["Reason"])

        st.write(
            "**Suggested Discount:**",
            f'{row["Discount (%)"]}%'
        )

        st.write(
            "**Expected Profit Per Unit:**",
            f'₹{row["Profit / Unit"]}'
        )

        st.write(
            "**Inventory Risk:**",
            row["Risk"]
        )

        if row["Risk"] == "High":

            st.warning(
                "Avoid promotion because inventory is low."
            )

        elif row["Discount (%)"] > 0:

            st.success(
                "A promotion is suggested while maintaining "
                "the minimum profit margin."
            )

        else:

            st.info(
                "No discount is currently recommended."
            )


# ==================================================
# PROFIT ANALYSIS
# ==================================================

st.header("💰 Profit Analysis")

fig2 = px.bar(
    recommendations,
    x="Product",
    y="Profit / Unit",
    color="Profit / Unit",
    title="Expected Profit Per Unit After Discount",
    template="plotly_white"
)

fig2.update_layout(
    xaxis_title="Product",
    yaxis_title="Profit per Unit (₹)"
)

st.plotly_chart(fig2, width="stretch")


# ==================================================
# RISK ANALYSIS
# ==================================================

st.header("⚠️ Inventory Risk Analysis")

risk_counts = (
    recommendations["Risk"]
    .value_counts()
    .reset_index()
)

risk_counts.columns = [
    "Risk Level",
    "Products"
]

fig3 = px.pie(
    risk_counts,
    names="Risk Level",
    values="Products",
    title="Product Risk Distribution",
    hole=0.4
)

st.plotly_chart(fig3, width="stretch")


# ==================================================
# LOW STOCK ALERTS
# ==================================================

st.header("🚨 Low Stock Alerts")

low_stock = products[
    products["Stock"] < 20
]

if not low_stock.empty:

    st.warning(
        "The following products have critically low inventory."
    )

    st.dataframe(
        low_stock,
        width="stretch",
        hide_index=True
    )

else:

    st.success("No critical stock alerts.")


# ==================================================
# WHAT-IF PROMOTION SIMULATOR
# ==================================================

st.divider()

st.header("🧪 What-if Promotion Simulator")

st.write(
    "Experiment with different discount percentages "
    "and instantly calculate their impact on profit."
)

selected_product = st.selectbox(
    "Select a Product",
    products["Product"].tolist(),
    key="simulator_product"
)

product_row = products[
    products["Product"] == selected_product
].iloc[0]

original_price = float(product_row["Price"])
product_cost = float(product_row["Cost"])
available_stock = int(product_row["Stock"])

discount = st.slider(
    "Adjust Discount (%)",
    min_value=0,
    max_value=50,
    value=10,
    step=5,
    key="simulator_discount"
)

new_price = original_price * (1 - discount / 100)

profit = new_price - product_cost

profit_margin = (
    (profit / new_price) * 100
    if new_price > 0 else 0
)

total_profit = profit * available_stock

st.subheader("📊 Simulation Results")

sim1, sim2, sim3, sim4 = st.columns(4)

sim1.metric(
    "Original Price",
    f"₹{original_price:.2f}"
)

sim2.metric(
    "New Selling Price",
    f"₹{new_price:.2f}",
    delta=f"-₹{original_price - new_price:.2f}"
)

sim3.metric(
    "Profit Per Unit",
    f"₹{profit:.2f}"
)

sim4.metric(
    "Profit Margin",
    f"{profit_margin:.2f}%"
)

st.metric(
    "Potential Profit if All Available Units Sell",
    f"₹{total_profit:.2f}"
)

st.subheader("⚠️ Discount Safety Analysis")

if available_stock < 20:

    st.error(
        "HIGH RISK: Very low inventory. "
        "Avoid running a promotion for this product."
    )

elif profit < 0:

    st.error(
        "LOSS ALERT: This discount makes the product unprofitable."
    )

elif profit_margin < 10:

    st.warning(
        "WARNING: Profit margin is below the minimum 10% target."
    )

else:

    st.success(
        "SAFE: This discount maintains at least a 10% profit margin."
    )

st.write(f"Available Stock: {available_stock} units")

comparison = pd.DataFrame({
    "Scenario": ["Original Price", "Discounted Price"],
    "Profit Per Unit": [
        original_price - product_cost,
        profit
    ]
})

fig_sim = px.bar(
    comparison,
    x="Scenario",
    y="Profit Per Unit",
    color="Scenario",
    title="Profit Comparison",
    template="plotly_white"
)

st.plotly_chart(fig_sim, width="stretch")


# ==================================================
# DOWNLOAD REPORT
# ==================================================

st.header("📥 Download Promotion Report")

csv = recommendations.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="⬇️ Download CSV Report",
    data=csv,
    file_name="PromoPilot_AI_Report.csv",
    mime="text/csv"
)


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.success(
    "PromoPilot AI is ready to help retailers make smarter decisions!"
)

st.caption(
    "Prototype using synthetic sample data and rule-based "
    "recommendations. It is not connected to live retail inventory "
    "or a trained demand forecasting model."
)
