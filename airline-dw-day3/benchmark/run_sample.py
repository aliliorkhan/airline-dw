"""Build and measure the included July 2019 sample on a local filesystem."""

import csv
import gzip
import re
import shutil
import tempfile
from pathlib import Path
from time import perf_counter

import duckdb
import pyarrow as pa
import pyarrow.csv as arrow_csv
import pyarrow.dataset as ds
import pyarrow.orc as orc
import pyarrow.parquet as parquet

from summarize import summarize, write_handoff


ROOT = Path(__file__).resolve().parents[1]
FORMATS = ("csv", "parquet", "orc")
PARTITION = Path("year=2019/month=7")
SCOPE = "sample_2019_07"
THREADS = 4


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows(rows)


def source_schema():
    """Use the same types as the Day 2 Hive table."""
    types = {
        "DATE": pa.date32(),
        "TINYINT": pa.int8(),
        "SMALLINT": pa.int16(),
        "INT": pa.int32(),
        "STRING": pa.string(),
    }
    ddl = (ROOT / "hive/01_raw.sql").read_text(encoding="utf-8")
    columns = re.findall(r"^\s+(\w+) (DATE|TINYINT|SMALLINT|INT|STRING),?\s*$", ddl, re.M)
    if len(columns) != 33:
        raise ValueError(f"Expected 33 flight columns, found {len(columns)}")
    return pa.schema((name, types[type_name]) for name, type_name in columns)


def prepare_sample(scratch, schema):
    csv_path = scratch / "flights_csv" / PARTITION / "flights.csv"
    csv_path.parent.mkdir(parents=True)
    with gzip.open(ROOT / "samples/2019_07.csv.gz", "rb") as source:
        with csv_path.open("wb") as output:
            shutil.copyfileobj(source, output)

    read = arrow_csv.ReadOptions(column_names=schema.names)
    convert = arrow_csv.ConvertOptions(
        column_types=schema, strings_can_be_null=True, null_values=[""]
    )
    baseline = arrow_csv.read_csv(csv_path, read_options=read, convert_options=convert)
    if baseline.num_rows != 659_029:
        raise ValueError(f"Expected 659,029 rows, found {baseline.num_rows:,}")

    paths = {"csv": csv_path}
    columnar_root = ROOT / "samples/day3"
    for name, writer, reader in (
        ("parquet", parquet.write_table, lambda path: parquet.ParquetFile(path).read()),
        ("orc", orc.write_table, orc.read_table),
    ):
        path = columnar_root / f"flights_{name}" / PARTITION / f"part-00000.{name}"
        path.parent.mkdir(parents=True, exist_ok=True)
        writer(baseline, path, compression="snappy")
        actual = reader(path)
        if not baseline.equals(actual):
            raise ValueError(f"{name.upper()} rows or column types differ from CSV")
        paths[name] = path

    csv_format = ds.CsvFileFormat(read_options=read, convert_options=convert)
    partitioning = ds.partitioning(pa.schema([("year", pa.int16()), ("month", pa.int8())]),
                                   flavor="hive")
    datasets = {}
    for name, path in paths.items():
        datasets[name] = ds.dataset(
            str(path.parents[2]), format=csv_format if name == "csv" else name,
            schema=pa.schema(list(schema) + list(partitioning.schema)),
            partitioning=partitioning,
        )
    return paths, datasets, baseline.num_rows


def benchmark(datasets):
    queries = [
        query.strip()
        for query in (ROOT / "benchmark/queries.sql").read_text(encoding="utf-8").split(";")
        if query.strip()
    ]
    if len(queries) != 5:
        raise ValueError("Expected five benchmark queries")

    rows = [("engine", "table", "query", "run", "seconds", "scope")]
    # Use the same SQL engine and Arrow scan interface for every format.
    with duckdb.connect(config={"threads": THREADS}) as connection:
        connection.execute("CREATE SCHEMA airline")
        for name, dataset in datasets.items():
            connection.register(f"source_{name}", dataset)
            connection.execute(f"CREATE VIEW airline.flights_{name} AS SELECT * FROM source_{name}")

        # Warm up each query and verify that all three scans return the same result.
        for query in queries:
            expected = None
            for name in FORMATS:
                result = connection.execute(query.format(t=f"airline.flights_{name}")).fetchall()
                comparable = sorted(result, key=repr)
                if name == "csv":
                    expected = comparable
                elif comparable != expected:
                    raise ValueError(f"{name.upper()} query results differ from CSV")

        for run in range(1, 4):
            offset = run - 1
            order = FORMATS[offset:] + FORMATS[:offset]
            for number, query in enumerate(queries, 1):
                for name in order:
                    table = f"airline.flights_{name}"
                    start = perf_counter()
                    connection.execute(query.format(t=table)).fetchall()
                    elapsed = perf_counter() - start
                    rows.append(("duckdb_arrow", table, f"B{number}", run, f"{elapsed:.6f}", SCOPE))
                    print(f"Run {run} B{number} {name}: {elapsed:.6f}s", flush=True)
    return rows


def main():
    logs = ROOT / "logs"
    results = ROOT / "results"
    logs.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    pa.set_cpu_count(THREADS)
    pa.set_io_thread_count(THREADS)
    with tempfile.TemporaryDirectory(prefix="day3-sample-") as directory:
        paths, datasets, count = prepare_sample(Path(directory), source_schema())
        raw = benchmark(datasets)
        write_csv(logs / "benchmark.csv", raw)
        write_csv(logs / "storage.csv", [
            ("format", "bytes", "scope"),
            *((name, path.stat().st_size, SCOPE) for name, path in paths.items()),
        ])
    write_csv(results / "partition_validation.csv", [
        ("year", "month", "csv_rows", "parquet_rows", "orc_rows", "status", "scope"),
        (2019, 7, count, count, count, "PASS", SCOPE),
    ])
    summary = summarize(results / "benchmark_summary.csv", [logs / "benchmark.csv"])
    write_handoff(
        ROOT / "handoff/day3_to_rahib.md", summary, count, 1,
        "July 2019 sample",
        f"DuckDB {duckdb.__version__} with PyArrow {pa.__version__} and four threads, "
        "reading local files. All 33 source columns in each columnar file matched CSV "
        "row for row. The warm-up results of all five SQL queries matched across formats.",
    )


if __name__ == "__main__":
    main()
