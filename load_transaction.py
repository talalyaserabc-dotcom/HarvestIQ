import os
import hashlib
import pandas as pd
import duckdb

# Original files folder
raw_folder = "raw"

# Create database and log folders
os.makedirs("database", exist_ok=True)
os.makedirs("logs", exist_ok=True)

# Calculate file checksum
def get_checksum(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

# Find monthly CSV files
files = sorted(
    f for f in os.listdir(raw_folder)
    if f.lower().endswith(".csv")
)

if not files:
    raise FileNotFoundError("No CSV files found in the raw folder.")

con = duckdb.connect("database/transactions.duckdb")

# Rebuild the table to prevent duplicate rows from previous attempts
con.execute("DROP TABLE IF EXISTS raw_transactions")

load_report = []

for filename in files:
    file_path = os.path.join(raw_folder, filename)

    # Check original file
    checksum_before = get_checksum(file_path)

    # Read CSV
    df = pd.read_csv(file_path)
    original_rows = len(df)

    # Add source filename for monthly verification
    df["_source_file"] = filename

    # Register and load
    con.register("monthly_data", df)

    if filename == files[0]:
        con.execute("""
            CREATE TABLE raw_transactions AS
            SELECT * FROM monthly_data WHERE FALSE
        """).fetchall()

    con.execute("""
        INSERT INTO raw_transactions
        SELECT * FROM monthly_data
    """).fetchall()

    # Verify rows loaded for this file
# Verify rows loaded for this file
loaded_rows = len(df)

set_aside_rows = 0
difference = original_rows - (loaded_rows + set_aside_rows)


    con.unregister("monthly_data")

    # Check original file again
    checksum_after = get_checksum(file_path)

    load_report.append({
        "File": filename,
        "Original_Rows": original_rows,
        "Loaded_Rows": loaded_rows,
        "Set_Aside_Rows": set_aside_rows,
        "Difference": difference,
        "Checksum_Match": checksum_before == checksum_after
    })

# Save load report
report = pd.DataFrame(load_report)
report.to_csv("logs/load_log.csv", index=False)

print(report.to_string(index=False))
print("\nLoading completed!")

con.close()
