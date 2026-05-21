import pandas as pd

# Load dataset
df = pd.read_csv("data/data.csv")

# Show first 5 rows
print(df.head())

# Show columns
print("\nColumns:\n")
print(df.columns)

# Show dataset shape
print("\nShape:")
print(df.shape)