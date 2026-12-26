import os
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# SETTINGS
DATABASE = "nutriscan.db"
CSV_FILE = "cleaned_food_data.csv"
OUTPUT = "eda_outputs"
os.makedirs(OUTPUT, exist_ok=True)

NUTRIENTS = ["energy_kcal", "sugars_g", "proteins_g",
             "carbohydrates_g", "fat_g", "saturated_fat_g", "salt_g"]
BLUE = "#2a78d6"

# 1. LOAD THE CLEANED DATA
# Use the database if it exists; otherwise read the cleaned CSV.
if os.path.exists(DATABASE):
    with sqlite3.connect(DATABASE) as connection:
        df = pd.read_sql("SELECT * FROM food_products", connection)
else:
    df = pd.read_csv(CSV_FILE, dtype={"product_code": str},
                     encoding="utf-8-sig")

print("Total products:", len(df))
print(df[["product_name", "brand", "energy_kcal", "sugars_g"]].head())

# 2. PUT PRODUCTS INTO FOOD GROUPS
# A product is assigned a group when its category contains one of these words.
groups = {
    "Waters": ["water"],
    "Dairy": ["cheese", "cheddar", "fromage", "yogurt", "skyr",
              "kefir", "milk", "dairy"],
    "Biscuits": ["biscuit", "wafer", "cracker"],
    "Breads": ["bread", "rusk", "brioche", "pain"],
    "Cereals": ["cereal", "muesli", "oat"],
    "Spreads": ["spread", "butter", "margarine", "tartiner"],
    "Chocolate": ["chocolate"],
    "Drinks": ["beverage", "drink", "juice", "cola"]
}

def find_group(category):
    if pd.isna(category):
        return "Other"
    for group in groups:
        for word in groups[group]:
            if word in category.lower():
                return group
    return "Other"

df["food_group"] = df["category"].apply(find_group)
print("\nProducts in each group:\n", df["food_group"].value_counts())

# 3. DESCRIPTIVE STATISTICS
# These numbers summarize each nutrient across all products.
stats = df[NUTRIENTS].agg(["count", "mean", "median", "min", "max"]).T
stats = stats.round(2)
stats.columns = ["Products with value", "Mean", "Median", "Minimum", "Maximum"]
print("\nNutrient statistics:\n", stats)
stats.to_csv(OUTPUT + "/descriptive_statistics.csv")

# 4. COMPARE FOOD GROUPS
# Calculate the average sugar, calories and protein for each group.
averages = df.groupby("food_group").agg({
    "product_name": "count",
    "sugars_g": "mean",
    "energy_kcal": "mean",
    "proteins_g": "mean"
}).round(1)
averages.columns = ["products", "avg_sugar_g",
                    "avg_calories_kcal", "avg_protein_g"]
averages = averages.sort_values("avg_sugar_g", ascending=False)
print("\nAverage nutrition by food group:\n", averages)
averages.to_csv(OUTPUT + "/averages_by_food_group.csv")

# 5. EDA QUESTION 1: Are sugar and calories related?
correlation = df["sugars_g"].corr(df["energy_kcal"])
print("\nQuestion 1: Are sugar and calories related?")
print("Correlation:", round(correlation, 2))
if correlation > 0.7:
    print("Answer: They have a strong positive relationship.")
elif correlation > 0.3:
    print("Answer: They have a moderate positive relationship.")
elif correlation < -0.3:
    print("Answer: They have a negative relationship.")
else:
    print("Answer: Their relationship is weak.")

# 6. FIND THE FIVE HIGHEST PRODUCTS FOR SELECTED NUTRIENTS
top_products = []
for nutrient in ["sugars_g", "energy_kcal", "fat_g", "salt_g", "proteins_g"]:
    top = df.nlargest(5, nutrient)
    top = top[["product_name", "food_group", nutrient]]
    print("\nTop 5 for", nutrient, ":\n", top.to_string(index=False))
    top = top.rename(columns={nutrient: "value"})
    top["nutrient"] = nutrient
    top_products.append(top[["nutrient", "product_name", "food_group", "value"]])

pd.concat(top_products).to_csv(OUTPUT + "/top_products.csv", index=False)

# 7. CHECK MISSING NUTRITION VALUES
missing = df[NUTRIENTS].isna().sum().sort_values(ascending=False)
missing_table = pd.DataFrame({
    "missing_products": missing,
    "missing_percent": (missing / len(df) * 100).round(1)
})
print("\nMissing nutrition values:\n", missing_table)
missing_table.to_csv(OUTPUT + "/missing_values.csv")
print("Products missing at least one nutrient:",
      df[NUTRIENTS].isna().any(axis=1).sum())
print("Products without a nutrition grade:",
      df["nutrition_grade"].isna().sum())

# 8. GRAPH 1: AVERAGE SUGAR BY FOOD GROUP (BAR CHART)
sugar = averages["avg_sugar_g"].sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(9, 5))  # figure and axes
ax.bar(sugar.index, sugar.values, color=BLUE)
ax.set_title("1. Average sugar by food group")
ax.set_xlabel("Food group")
ax.set_ylabel("Average sugar (g per 100 g)")
ax.tick_params(axis="x", rotation=30)
ax.grid(axis="y")
fig.tight_layout()
fig.savefig(OUTPUT + "/1_avg_sugar_by_group.png", dpi=150)
plt.close(fig)

# 9. GRAPH 2: AVERAGE CALORIES BY FOOD GROUP (BAR CHART)
calories = averages["avg_calories_kcal"].sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(9, 5))
ax.bar(calories.index, calories.values, color=BLUE)
ax.set_title("2. Average calories by food group")
ax.set_xlabel("Food group")
ax.set_ylabel("Average energy (kcal per 100 g)")
ax.tick_params(axis="x", rotation=30)
ax.grid(axis="y")
fig.tight_layout()
fig.savefig(OUTPUT + "/2_avg_calories_by_group.png", dpi=150)
plt.close(fig)

# 10. GRAPH 3: HOW SUGAR VALUES ARE DISTRIBUTED (HISTOGRAM)
fig, ax = plt.subplots(figsize=(9, 5))
ax.hist(df["sugars_g"].dropna(), bins=range(0, 65, 5),
        color=BLUE, edgecolor="white")
ax.set_title("3. Distribution of sugar content")
ax.set_xlabel("Sugar (g per 100 g)")
ax.set_ylabel("Number of products")
ax.grid(axis="y")
fig.tight_layout()
fig.savefig(OUTPUT + "/3_sugar_distribution.png", dpi=150)
plt.close(fig)

# 11. GRAPH 4: SUGAR COMPARED WITH CALORIES (SCATTER PLOT)
valid = df.dropna(subset=["sugars_g", "energy_kcal"])
fig, ax = plt.subplots(figsize=(9, 6))
ax.scatter(valid["sugars_g"], valid["energy_kcal"], color=BLUE)
ax.set_title("4. Sugar vs calories (r = " + str(round(correlation, 2)) + ")")
ax.set_xlabel("Sugar (g per 100 g)")
ax.set_ylabel("Energy (kcal per 100 g)")
ax.grid()
fig.tight_layout()
fig.savefig(OUTPUT + "/4_sugar_vs_calories.png", dpi=150)
plt.close(fig)

# 12. GRAPH 5: PRODUCTS WITH MISSING NUTRIENT VALUES (BAR CHART)
fig, ax = plt.subplots(figsize=(9, 5))
ax.bar(missing.index, missing.values, color=BLUE)
ax.set_title("5. Products with missing nutrition information")
ax.set_xlabel("Nutrient")
ax.set_ylabel("Number of products with no value")
ax.tick_params(axis="x", rotation=30)
ax.grid(axis="y")
fig.tight_layout()
fig.savefig(OUTPUT + "/5_missing_values.png", dpi=150)
plt.close(fig)

# 13. A SECOND EDA QUESTION, ANSWERED WITH PANDAS
# Which food group has the highest average sugar?
highest_sugar_group = averages["avg_sugar_g"].idxmax()
highest_sugar_value = averages["avg_sugar_g"].max()
print("\nQuestion 2: Which food group has the highest average sugar?")
print("Answer:", highest_sugar_group,
      "with", highest_sugar_value, "g per 100 g on average.")

print("\nEDA complete. Tables and five graphs are saved in", OUTPUT)
