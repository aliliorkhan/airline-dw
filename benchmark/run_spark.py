
import time
import csv
import sys
from pathlib import Path
from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("Airline Benchmark") \
    .enableHiveSupport() \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

queries = [
    q.strip()
    for q in Path("benchmark/queries.sql").read_text().split(";")
    if q.strip()
]

tables = [
    "airline.flights_csv",
    "airline.flights_parquet",
    "airline.flights_orc"
]

output = sys.argv[1]

with open(output, "x", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["engine", "table", "query", "run", "seconds"])

    for run in range(1, 4):
        offset = run - 1
        order = tables[offset:] + tables[:offset]

        for qid, query in enumerate(queries, 1):
            for table in order:
                spark.catalog.clearCache()

                start = time.perf_counter()

                spark.sql(query.format(t=table)).collect()

                elapsed = round(time.perf_counter() - start, 3)

                writer.writerow(["spark", table, f"B{qid}", run, elapsed])
                file.flush()

                print(f"Run {run} B{qid} {table}: {elapsed}s")

spark.stop()
