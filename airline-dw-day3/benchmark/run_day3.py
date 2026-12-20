"""Build and validate the Day 3 columnar tables on the project's Hive warehouse."""

import csv
import getpass
import os
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from summarize import TABLES, summarize, write_handoff


ROOT = Path(__file__).resolve().parents[1]
SCOPE = "full_2008_2024"
FORMATS = ("csv", "parquet", "orc")
EXPECTED = {(year, month) for year in range(2008, 2025) for month in range(1, 13)}
PARTITION_COLUMNS = [("year", "smallint"), ("month", "tinyint")]
INPUT_FORMATS = {
    "csv": "org.apache.hadoop.mapred.TextInputFormat",
    "parquet": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
    "orc": "org.apache.hadoop.hive.ql.io.orc.OrcInputFormat",
}


def hive_command(args, log, env):
    command = [
        env["BEELINE"], "-u", env["HIVE_JDBC_URL"], "-n", env["HIVE_USER"],
        "--force=false", "--silent=true", "--outputformat=tsv2", "--showHeader=false",
        *args,
    ]
    result = subprocess.run(
        command, cwd=ROOT, env=env, text=True, encoding="utf-8", errors="replace",
        capture_output=True,
    )
    log.write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Beeline exited with status {result.returncode}. See {log}")
    return result.stdout


def source_columns():
    sql = (ROOT / "hive/01_raw.sql").read_text(encoding="utf-8")
    columns = re.findall(r"^[ \t]+(\w+)[ \t]+(DATE|TINYINT|SMALLINT|INT|STRING),?[ \t]*$", sql, re.M)
    if len(columns) != 33:
        raise ValueError(f"Expected 33 source columns, found {len(columns)}")
    return [(column, kind.lower()) for column, kind in columns]


def table_metadata(text, name, columns):
    rows = [line.split("\t") for line in text.splitlines()]
    data = []
    partitions = []
    properties = {}
    fields = data
    for row in rows:
        key = row[0].strip()
        value = row[1].strip() if len(row) > 1 else ""
        if key.startswith("# Partition Information"):
            fields = partitions
        elif key.startswith("# Detailed Table Information"):
            fields = None
        elif fields is not None and key and key != "NULL" and not key.startswith("#"):
            fields.append((key, value.lower()))
        if key in {"Location:", "InputFormat:"}:
            properties[key] = value
        if value == "transactional" and len(row) > 2:
            properties["transactional"] = row[2].strip().lower()

    if data not in (columns, columns + PARTITION_COLUMNS) or partitions != PARTITION_COLUMNS:
        raise ValueError(f"Unexpected column names, types or partition keys in flights_{name}")
    if properties.get("InputFormat:") != INPUT_FORMATS[name] or not properties.get("Location:"):
        raise ValueError(f"Unexpected input format or missing location for flights_{name}")
    if name != "csv" and properties.get("transactional") == "true":
        raise ValueError(f"flights_{name} is transactional. Day 3 needs partition overwrite support")
    return properties["Location:"]


def check_partitions(actual, table, allow_subset=False):
    unexpected = sorted(actual - EXPECTED)
    missing = [] if allow_subset else sorted(EXPECTED - actual)
    if unexpected or missing:
        raise ValueError(
            f"{table} has {len(actual)} partitions against the expected 204. "
            f"Missing examples: {missing[:6]}. Unexpected examples: {unexpected[:6]}."
        )


def partitions_from(text):
    found = set()
    for line in text.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"year=(\d+)/month=(\d+)", line.strip())
        if not match:
            raise ValueError(f"Unexpected SHOW PARTITIONS row: {line!r}")
        partition = tuple(map(int, match.groups()))
        if partition in found:
            raise ValueError(f"Duplicate partition: {partition}")
        found.add(partition)
    return found


def partition_stats(table, columns, stage, env):
    fields = ", ".join(name for name, _ in columns)
    query = (
        f"SELECT year, month, COUNT(*), SUM(CAST(hash({fields}) AS BIGINT)) "
        f"FROM {table} GROUP BY year, month"
    )
    output = hive_command(["-e", query], stage / f"{table}-stats.log", env)
    stats = {}
    for line in output.splitlines():
        if line.strip():
            year, month, count, fingerprint = map(int, line.split("\t"))
            partition = (year, month)
            if partition in stats or count < 1:
                raise ValueError(f"Invalid statistics for {table} partition {partition}")
            stats[partition] = count, fingerprint
    check_partitions(stats.keys(), table)
    return stats


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def logical_size(location):
    result = subprocess.run(
        ["hdfs", "dfs", "-du", "-s", location], text=True, capture_output=True
    )
    if result.returncode:
        raise RuntimeError(f"HDFS size check failed for {location}: {result.stderr.strip()}")
    return int(result.stdout.split()[0])


def build_and_validate(stage, env):
    column_defs = source_columns()
    raw = TABLES[0]
    print("Checking all 204 source partitions", flush=True)
    raw_partitions = hive_command(["-e", f"SHOW PARTITIONS {raw}"], stage / "csv-partitions.log", env)
    check_partitions(partitions_from(raw_partitions), raw)
    for ddl in ("02_parquet.sql", "03_orc.sql"):
        hive_command(["-f", f"hive/{ddl}"], stage / f"{ddl}.log", env)

    locations = {}
    for name, table in zip(FORMATS, TABLES):
        metadata = hive_command(["-e", f"DESCRIBE FORMATTED {table}"],
                                stage / f"{name}-metadata.log", env)
        locations[name] = table_metadata(metadata, name, column_defs)
        if name != "csv":
            before = hive_command(["-e", f"SHOW PARTITIONS {table}"],
                                  stage / f"{name}-partitions-before.log", env)
            check_partitions(partitions_from(before), table, allow_subset=True)

    # Guard against writing to a table root that contains another table's files.
    roots = [PurePosixPath(urlsplit(location).path) for location in locations.values()]
    for index, root in enumerate(roots):
        if not root.is_absolute() or any(
            root == other or root in other.parents or other in root.parents
            for other in roots[:index]
        ):
            raise ValueError(f"Table locations must be separate absolute paths: {locations}")

    baseline = partition_stats(raw, column_defs, stage, env)
    print("Loading Parquet and ORC partitions", flush=True)
    hive_command(["-f", "hive/05_load_columnar.sql"], stage / "columnar-load.log", env)

    print("Validating columnar partition counts and row fingerprints", flush=True)
    for name, table in zip(FORMATS[1:], TABLES[1:]):
        after = hive_command(["-e", f"SHOW PARTITIONS {table}"],
                             stage / f"{name}-partitions-after.log", env)
        check_partitions(partitions_from(after), table)
        actual = partition_stats(table, column_defs, stage, env)
        mismatches = [partition for partition in sorted(EXPECTED) if actual[partition] != baseline[partition]]
        if mismatches:
            raise ValueError(f"{table} differs from CSV in {len(mismatches)} partitions: {mismatches[:6]}")

    write_csv(
        stage / "partition_validation.csv",
        ("year", "month", "csv_rows", "parquet_rows", "orc_rows", "status", "scope"),
        ((*key, count, count, count, "PASS", SCOPE) for key, (count, _) in sorted(baseline.items())),
    )
    write_csv(
        stage / "storage.csv", ("format", "bytes", "scope"),
        ((name, logical_size(location), SCOPE) for name, location in locations.items()),
    )
    return sum(count for count, _ in baseline.values())


def main():
    env = os.environ.copy()
    hive_home = env.get("HIVE_HOME")
    env.setdefault("BEELINE", str(Path(hive_home) / "bin/beeline") if hive_home else "beeline")
    env.setdefault("HIVE_JDBC_URL", "jdbc:hive2://127.0.0.1:10000/default")
    env.setdefault("HIVE_USER", getpass.getuser())
    env["DAY3_SCOPE"] = SCOPE
    log_root = ROOT / "logs/day3_hive"
    log_root.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="run-", dir=log_root))
    env["DAY3_HIVE_LOG_DIR"] = str(stage / "benchmark-queries")
    print(f"Day 3 diagnostics: {stage}", flush=True)
    count = build_and_validate(stage, env)
    print("Running five Hive queries for each format, with three repetitions", flush=True)
    subprocess.run(
        ["bash", "benchmark/run_hive.sh", str(stage / "benchmark.csv")],
        cwd=ROOT, env=env, check=True,
    )
    summary = summarize(stage / "benchmark_summary.csv", [stage / "benchmark.csv"])
    write_handoff(
        stage / "day3_to_rahib.md", summary, count, len(EXPECTED),
        "January 2008 through December 2024 Hive warehouse",
        "Hive matched the row count and aggregate full-row fingerprint in each partition. "
        "Beeline reported the query time including fetching results. Query-result caching "
        "and statistics-only evaluation were disabled.",
    )
    for directory, name in [
        ("logs", "benchmark.csv"),
        ("logs", "storage.csv"),
        ("results", "benchmark_summary.csv"),
        ("results", "partition_validation.csv"),
        ("handoff", "day3_to_rahib.md"),
    ]:
        target = ROOT / directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        (stage / name).replace(target)
    print(f"Validated {count:,} rows in {len(EXPECTED)} partitions and published the benchmark.", flush=True)


if __name__ == "__main__":
    main()
