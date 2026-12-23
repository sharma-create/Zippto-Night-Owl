
import csv
import json
from pathlib import Path

DATA_DIR = Path("data/raw/extracted")

print("=" * 65)
print("ZIP P T O NIGHT OWL - RAW DATA PROFILING")
print("=" * 65)

# 1. Read dataset documentation
for filename in ["README.md", "questions.md"]:
    path = DATA_DIR / filename

    print(f"\n{'=' * 20} {filename} {'=' * 20}")

    if path.exists():
        print(path.read_text(encoding="utf-8"))

# 2. Inspect all CSV files
csv_files = sorted(DATA_DIR.glob("*.csv"))

for path in csv_files:
    print(f"\n{'=' * 65}")
    print(f"FILE: {path.name}")
    print("=" * 65)

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        print("COLUMNS:")
        print(reader.fieldnames)

        row_count = 0
        samples = []

        for row in reader:
            row_count += 1

            if len(samples) < 2:
                samples.append(row)

        print(f"\nTOTAL DATA ROWS: {row_count}")
        print("\nFIRST TWO ROWS:")
        for sample in samples:
            print(sample)

# 3. Inspect cost sheet
cost_path = DATA_DIR / "cost_sheet.json"

print(f"\n{'=' * 65}")
print("COST SHEET")
print("=" * 65)

with cost_path.open("r", encoding="utf-8") as file:
    cost_data = json.load(file)

print(json.dumps(cost_data, indent=4))

print("\nRAW DATA PROFILING COMPLETED")
