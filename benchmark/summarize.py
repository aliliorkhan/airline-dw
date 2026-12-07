
import csv
import sys
from statistics import median
from collections import defaultdict

results = defaultdict(list)

for filename in sys.argv[2:]:
    with open(filename, newline="") as file:
        for row in csv.DictReader(file):
            key = (row["engine"], row["table"], row["query"])
            results[key].append(float(row["seconds"]))

with open(sys.argv[1], "x", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "engine", "table", "query",
        "run1", "run2", "run3", "median_seconds"
    ])

    for key, times in sorted(results.items()):
        if len(times) != 3:
            raise ValueError(f"Expected three runs: {key}")

        middle = round(median(times), 3)

        writer.writerow([*key, *times, middle])

        print(*key, middle)
