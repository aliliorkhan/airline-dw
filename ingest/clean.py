
import csv
import zipfile
import io
import sys
from pathlib import Path

columns = [
    "FlightDate",
    "DayofMonth",
    "DayOfWeek",
    "Reporting_Airline",
    "Flight_Number_Reporting_Airline",
    "Tail_Number",
    "Origin",
    "OriginState",
    "Dest",
    "DestState",
    "CRSDepTime",
    "DepTime",
    "DepDelay",
    "DepDel15",
    "DepTimeBlk",
    "TaxiOut",
    "TaxiIn",
    "CRSArrTime",
    "ArrTime",
    "ArrDelay",
    "ArrDel15",
    "Cancelled",
    "CancellationCode",
    "Diverted",
    "CRSElapsedTime",
    "ActualElapsedTime",
    "AirTime",
    "Distance",
    "CarrierDelay",
    "WeatherDelay",
    "NASDelay",
    "SecurityDelay",
    "LateAircraftDelay"
]

text_columns = [
    "FlightDate", "Reporting_Airline", "Tail_Number",
    "Origin", "OriginState", "Dest", "DestState",
    "DepTimeBlk", "CancellationCode"
]

year = int(sys.argv[1])
month = int(sys.argv[2])

zip_path = Path(
    f"data/zips/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)

output_dir = Path(f"data/clean/year={year}/month={month}")
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "flights.csv"
temp_file = output_dir / "flights.tmp"

rows_in = 0
rows_out = 0
rows_dropped = 0

with zipfile.ZipFile(zip_path) as archive:

    csv_files = [
        name for name in archive.namelist()
        if name.endswith(".csv")
    ]

    if len(csv_files) != 1:
        raise ValueError("Expected one CSV file in the ZIP")

    with archive.open(csv_files[0]) as source:
        reader = csv.DictReader(
            io.TextIOWrapper(source, encoding="latin-1", newline="")
        )

        for column in columns:
            if column not in reader.fieldnames:
                raise ValueError(f"Missing column: {column}")

        with open(temp_file, "w", newline="", encoding="utf-8") as output:
            writer = csv.writer(output, lineterminator="\n")

            for row in reader:
                rows_in += 1

                # Skip rows without essential information
                if not row["FlightDate"] or not row["Origin"] or not row["Dest"]:
                    rows_dropped += 1
                    continue

                cleaned_row = []

                for column in columns:
                    value = row[column].strip()

                    if column not in text_columns and value.endswith(".00"):
                        value = value[:-3]

                    if any(char in value for char in [",", '"', "\n", "\r"]):
                        raise ValueError(f"Unexpected character in {column}")

                    cleaned_row.append(value)

                writer.writerow(cleaned_row)
                rows_out += 1

temp_file.replace(output_file)

# Save cleaning statistics
log_file = Path("logs/clean_counts.csv")
previous_rows = []

if log_file.exists():
    with open(log_file, newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            if row["year"] != str(year) or row["month"] != str(month):
                previous_rows.append(row)

with open(log_file, "w", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["year", "month", "rows_in", "rows_out", "rows_dropped"]
    )

    writer.writeheader()
    writer.writerows(previous_rows)

    writer.writerow({
        "year": year,
        "month": month,
        "rows_in": rows_in,
        "rows_out": rows_out,
        "rows_dropped": rows_dropped
    })

print("Year:", year)
print("Month:", month)
print("Rows in:", rows_in)
print("Rows out:", rows_out)
print("Rows dropped:", rows_dropped)
print("Output:", output_file)
