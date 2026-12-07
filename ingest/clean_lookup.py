
import csv

files = ["L_UNIQUE_CARRIERS", "L_AIRPORT"]

for name in files:
    rows = []
    codes = set()

    with open(f"lookup/{name}.csv", encoding="cp1252", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            code = row["Code"]
            description = row["Description"]

            description = description.replace("\t", " ")
            description = description.replace("\r", " ")
            description = description.replace("\n", " ")

            if code in codes:
                raise ValueError(f"Duplicate code: {code}")

            codes.add(code)
            rows.append((code, description))

    with open(f"lookup/{name}.tsv", "w", encoding="utf-8") as file:
        for code, description in rows:
            file.write(code + "\t" + description + "\n")

    print(name, len(rows), "records")

