
import csv
import sys
import time
from pathlib import Path
from pyspark.sql import SparkSession

mode = sys.argv[1]
table = sys.argv[2]

if mode == "sample":
    airline_min = 1000
    airport_min = 1000
    output_dir = Path("results/sample")
elif mode == "trial":
    airline_min = 10000
    airport_min = 20000
    output_dir = Path("results/trial_2019")
elif mode == "full":
    airline_min = 100000
    airport_min = 200000
    output_dir = Path("results")
else:
    raise ValueError("Use sample, trial or full")

if table not in ["flights_parquet", "flights_orc"]:
    raise ValueError("Use flights_parquet or flights_orc")

output_dir.mkdir(parents=True, exist_ok=True)

names = [
    "a1_airlines",
    "a2_airports",
    "a3_seasons",
    "a4_hour",
    "a4_weekday",
    "a5_causes",
    "a6_airline_season",
    "a7_routes",
    "a8_trend"
]

for name in names:
    if (output_dir / f"{name}.csv").exists():
        raise FileExistsError(f"{name}.csv already exists")

spark = SparkSession.builder \
    .appName("Airline Delay Analysis") \
    .enableHiveSupport() \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

queries = [
    q.strip()
    for q in Path("analysis/queries.sql").read_text().split(";")
    if q.strip()
]

queries = [
    q.format(
        t=f"airline.{table}",
        airline_min=airline_min,
        airport_min=airport_min
    )
    for q in queries
]

if len(queries) != 10:
    raise ValueError("Expected 10 SQL statements")

spark.sql(queries[0])

for name, query in zip(names, queries[1:]):
    start = time.perf_counter()

    result = spark.sql(query)
    rows = result.collect()

    with open(output_dir / f"{name}.csv", "x", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(result.columns)
        writer.writerows(rows)

    elapsed = round(time.perf_counter() - start, 3)

    print(f"{name}: {len(rows)} rows, {elapsed}s")

spark.stop()

print("Analysis completed")
