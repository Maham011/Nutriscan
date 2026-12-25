import os
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# SETTINGS
CSV_FILE = "cleaned_food_data.csv"
DATABASE_FILE = "nutriscan.db"
OUTPUT_FOLDER = "eda_outputs"
NUTRIENTS = ["energy_kcal", "sugars_g", "proteins_g", "carbohydrates_g",
             "fat_g", "saturated_fat_g", "salt_g"]
BLUE = "#2a78d6"
GREY = "#52514e"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# 1. LOAD DATA
if os.path.exists(DATABASE_FILE):
    with sqlite3.connect(DATABASE_FILE) as conn:
        df = pd.read_sql("SELECT * FROM food_products", conn)
else:
    df = pd.read_csv(CSV_FILE, dtype={"product_code": str}, encoding="utf-8-sig")

print("Products:", len(df))
print(df[["product_name", "brand", "energy_kcal", "sugars_g"]].head())

# 2. FOOD GROUPS
RULES = {
    "Waters": ["water"],
    "Dairy": ["cheese", "cheddar", "fromage", "yogurt", "skyr", "kefir", "milk", "dairy"],
    "Biscuits": ["biscuit", "wafer", "cracker"],
    "Breads": ["bread", "rusk", "brioche", "pain"],
    "Cereals": ["cereal", "muesli", "oat"],
    "Spreads": ["spread", "butter", "margarine", "tartiner"],
    "Chocolate": ["chocolate"],
    "Drinks": ["beverage", "drink", "juice", "cola"]
}

def get_food_group(category):
    if pd.isna(category):
        return "Other"
    category = category.lower()
    for group, words in RULES.items():
        if any(word in category for word in words):
            return group
    return "Other"

df["food_group"] = df["category"].apply(get_food_group)
print("\nFood groups:\n", df["food_group"].value_counts())

# 3. DESCRIPTIVE STATISTICS
stats = df[NUTRIENTS].agg(["count", "mean", "median", "min", "max"]).T.round(2)
stats.columns = ["Products with value", "Mean", "Median", "Minimum", "Maximum"]
print("\nStatistics:\n", stats)
stats.to_csv(f"{OUTPUT_FOLDER}/descriptive_statistics.csv")

# 4. FOOD GROUP AVERAGES
by_group = df.groupby("food_group").agg(
    products=("product_name", "count"),
    avg_sugar_g=("sugars_g", "mean"),
    avg_calories_kcal=("energy_kcal", "mean"),
    avg_protein_g=("proteins_g", "mean")
).round(1).sort_values("avg_sugar_g", ascending=False)

print("\nFood group averages:\n", by_group)
by_group.to_csv(f"{OUTPUT_FOLDER}/averages_by_food_group.csv")

# 5. CORRELATION
correlation = df["sugars_g"].corr(df["energy_kcal"])
print("\nSugar-calorie correlation:", round(correlation, 2))
if correlation > 0.7:
    print("Strong positive relation.")
elif correlation > 0.3:
    print("Moderate positive relation.")
else:
    print("Weak relation.")

# 6. TOP 5 PRODUCTS
top_tables = []
for nutrient in ["sugars_g", "energy_kcal", "fat_g", "salt_g", "proteins_g"]:
    top = df.nlargest(5, nutrient)[["product_name", "food_group", nutrient]]
    print("\nTop 5", nutrient, ":\n", top.to_string(index=False))
    top = top.rename(columns={nutrient: "value"})
    top.insert(0, "nutrient", nutrient)
    top_tables.append(top)

pd.concat(top_tables).to_csv(f"{OUTPUT_FOLDER}/top_products.csv", index=False)

# 7. MISSING VALUES
missing = df[NUTRIENTS].isna().sum().sort_values(ascending=False)
missing_table = pd.DataFrame({
    "missing_products": missing,
    "missing_percent": (missing / len(df) * 100).round(1)
})
print("\nMissing values:\n", missing_table)
missing_table.to_csv(f"{OUTPUT_FOLDER}/missing_values.csv")
print("Products with missing nutrients:", df[NUTRIENTS].isna().any(axis=1).sum())
print("Products without nutrition grade:", df["nutrition_grade"].isna().sum())

# 8. GRAPH FUNCTIONS
def style_graph(ax, title, xlabel, ylabel):
    ax.set_title(title, fontsize=14, fontweight="bold", loc="left", pad=12)
    ax.set_xlabel(xlabel, color=GREY)
    ax.set_ylabel(ylabel, color=GREY)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors=GREY)
    ax.grid(axis="y", color="#e5e5e5")
    ax.set_axisbelow(True)

def save_graph(fig, name):
    fig.tight_layout()
    fig.savefig(f"{OUTPUT_FOLDER}/{name}", dpi=150)
    plt.close(fig)

def add_numbers(ax, bars):
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, h, f"{h:.0f}",
                ha="center", va="bottom", fontsize=9, color=GREY)

# 9. AVERAGE SUGAR AND CALORIES GRAPHS
graphs = [
    ("avg_sugar_g", "1. Average sugar by food group", "Average sugar (g per 100 g)", "1_avg_sugar_by_group.png"),
    ("avg_calories_kcal", "2. Average calories by food group", "Average energy (kcal per 100 g)", "2_avg_calories_by_group.png")
]

for column, title, ylabel, filename in graphs:
    values = by_group[column].sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(values.index, values.values, color=BLUE, width=0.6)
    add_numbers(ax, bars)
    style_graph(ax, title, "Food group", ylabel)
    plt.xticks(rotation=30, ha="right")
    save_graph(fig, filename)

# 10. SUGAR DISTRIBUTION
fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(df["sugars_g"].dropna(), bins=range(0, 65, 5),
        color=BLUE, edgecolor="white", linewidth=2)
style_graph(ax, "3. Distribution of sugar content",
            "Sugar (g per 100 g)", "Number of products")
save_graph(fig, "3_sugar_distribution.png")

# 11. SUGAR VS CALORIES
both = df.dropna(subset=["sugars_g", "energy_kcal"])
fig, ax = plt.subplots(figsize=(9, 6))
ax.scatter(both["sugars_g"], both["energy_kcal"], s=50, color=BLUE,
           alpha=0.8, edgecolors="white", linewidths=1.5)
style_graph(ax, f"4. Sugar vs calories (r = {correlation:.2f})",
            "Sugar (g per 100 g)", "Energy (kcal per 100 g)")
ax.grid(axis="x", color="#e5e5e5")

for name in ["Nutella", "Coca-Cola Original Taste", "Menguy's Peanut 100%"]:
    row = both[both["product_name"] == name]
    if not row.empty:
        ax.annotate(name, (row["sugars_g"].iloc[0], row["energy_kcal"].iloc[0]),
                    xytext=(8, 4), textcoords="offset points",
                    fontsize=9, color=GREY)
save_graph(fig, "4_sugar_vs_calories.png")

# 12. MISSING VALUES GRAPH
fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar(missing.index, missing.values, color=BLUE, width=0.6)
add_numbers(ax, bars)
style_graph(ax, "5. Products with missing nutrition information",
            "Nutrient", "Number of products with no value")
ax.set_ylim(0, max(missing.max() + 1, 5))
ax.yaxis.get_major_locator().set_params(integer=True)
plt.xticks(rotation=30, ha="right")
save_graph(fig, "5_missing_values.png")

print("\nEDA finished! Check the", OUTPUT_FOLDER, "folder.")
