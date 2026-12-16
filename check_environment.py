
import sys
import pandas as pd
import duckdb
import pandera.pandas as pa
from importlib.metadata import version

# Check Python version
assert sys.version_info >= (3, 11), "Python 3.11+ is required"

print("HarvestIQ Environment Check")
print("-" * 40)

print("Python:", sys.version.split()[0])
print("Pandas:", pd.__version__)
print("DuckDB:", duckdb.__version__)
print("Pandera:", version("pandera"))

# Test Pandas using synthetic data
df = pd.DataFrame({
    "market": ["Azadpur", "Parala"],
    "price": [100, 120]
})

print("\nPandas Test:")
print(df)

# Test DuckDB
result = duckdb.query("""
    SELECT AVG(price) AS average_price
    FROM df
""").df()

print("\nDuckDB Test:")
print(result)

# Test Pandera
schema = pa.DataFrameSchema({
    "market": pa.Column(str),
    "price": pa.Column(int, checks=pa.Check.ge(0))
})

schema.validate(df)

print("\nPandera Validation: Passed")

print("\nAll environment checks passed successfully!")
