"""Summarize three benchmark runs and write the note for Rahib."""

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


TABLES = tuple(f"airline.flights_{fmt}" for fmt in ("csv", "parquet", "orc"))
QUERIES = tuple(f"B{number}" for number in range(1, 6))


def summarize(output, inputs):
    timings = defaultdict(dict)
    for path in inputs:
        with Path(path).open(newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                key = (row["engine"], row["table"], row["query"], row.get("scope", ""))
                run = int(row["run"])
                seconds = float(row["seconds"])
                if run in timings[key] or not math.isfinite(seconds) or seconds < 0:
                    raise ValueError(f"Duplicate run or invalid duration for {key}, run {run}")
                timings[key][run] = seconds

    expected = {
        (engine, table, query, scope)
        for engine, _, _, scope in timings
        for table in TABLES
        for query in QUERIES
    }
    if not timings or timings.keys() != expected:
        raise ValueError("Expected all five queries for CSV, Parquet and ORC in each engine and scope")

    rows = []
    for (engine, table, query, scope), runs in sorted(timings.items()):
        if runs.keys() != {1, 2, 3}:
            raise ValueError(f"Expected runs 1, 2 and 3 for {engine}, {table}, {query}")
        times = [runs[run] for run in (1, 2, 3)]
        rows.append((engine, table, query, *times, median(times), scope))

    with Path(output).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "engine", "table", "query", "run1", "run2", "run3", "median_seconds", "scope",
        ])
        writer.writerows(rows)
    return rows


def write_handoff(path, rows, count, partitions, scope, details):
    times = {table: {} for table in TABLES}
    for _, table, query, _, _, _, middle, _ in rows:
        times[table][query] = middle
    totals = {table: math.fsum(values.values()) for table, values in times.items()}
    best_columnar = min(TABLES[1:], key=totals.get)
    other_columnar = next(table for table in TABLES[1:] if table != best_columnar)
    overall = min(TABLES, key=totals.get)

    def label(table):
        return {"csv": "CSV", "parquet": "Parquet", "orc": "ORC"}[table.rsplit("_", 1)[1]]

    if totals[best_columnar] == totals[other_columnar]:
        verdict = f"**Parquet and ORC tied** at {totals[best_columnar]:.4f} s."
    else:
        verdict = (
            f"**{label(best_columnar)} was the faster columnar format** "
            f"({totals[best_columnar]:.4f} s vs {totals[other_columnar]:.4f} s for "
            f"{label(other_columnar)})."
        )
    leaders = [label(table) for table in TABLES if totals[table] == totals[overall]]
    overall_result = (
        f"{leaders[0]} had the lowest total across all three formats."
        if len(leaders) == 1 else f"{' and '.join(leaders)} tied for the lowest total."
    )
    lines = [
        "# Day 3 handoff to Rahib",
        "",
        f"{verdict} {overall_result} Measured on the {scope}.",
        "",
        "Both `airline.flights_parquet` and `airline.flights_orc` use `year` and `month`",
        f"partitions. Each format matched `airline.flights_csv` across {count:,} rows",
        f"and {partitions} monthly {'partition' if partitions == 1 else 'partitions'}.",
        details,
        "",
        "Each cell is the median of three runs, in seconds. The total adds the five",
        "query medians and represents one execution of the query suite.",
        "",
        "| Query | CSV | Parquet | ORC |",
        "|---|---:|---:|---:|",
    ]
    for query in QUERIES:
        lines.append(f"| {query} | " + " | ".join(f"{times[t][query]:.4f}" for t in TABLES) + " |")
    lines.append("| Total | " + " | ".join(f"{totals[t]:.4f}" for t in TABLES) + " |")
    lines += [
        "",
        "See `results/partition_validation.csv` for validation and",
        "`results/benchmark_summary.csv` for the run times.",
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("inputs", type=Path, nargs="+")
    args = parser.parse_args()
    summarize(args.output, args.inputs)


if __name__ == "__main__":
    main()
