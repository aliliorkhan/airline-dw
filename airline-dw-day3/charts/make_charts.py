
import sys
from pathlib import Path
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

mode = sys.argv[1]

if mode == "sample":
    results = Path("results/sample")
    output = Path("charts/sample")
    storage = Path("logs/storage_sample.csv")
    benchmark = Path("logs/benchmark_sample_summary.csv")
    pruning = Path("logs/pruning_sample.csv")
elif mode == "trial":
    results = Path("results/trial_2019")
    output = Path("charts/trial_2019")
    storage = Path("logs/storage_trial_2019.csv")
    benchmark = Path("logs/benchmark_trial_2019_summary.csv")
    pruning = Path("logs/pruning_trial_2019.csv")
elif mode == "full":
    results = Path("results")
    output = Path("charts")
    storage = Path("logs/storage.csv")
    benchmark = Path("logs/benchmark_summary.csv")
    pruning = Path("logs/pruning.csv")
else:
    raise ValueError("Use sample, trial or full")

output.mkdir(parents=True, exist_ok=True)

if mode == "sample":
    period = "July 2019 sample"
elif mode == "trial":
    period = "2019 trial"
else:
    period = "Full dataset"

colors = ["#64748b", "#2563eb", "#16a34a"]


def save(name):
    plt.suptitle(period, fontsize=10, y=1.01)
    plt.tight_layout()
    plt.savefig(output / f"{name}.png", dpi=300,
                bbox_inches="tight")
    plt.close()
    print(f"Created {name}.png")


if storage.exists():
    df = pd.read_csv(storage)
    unit = 1000000 if mode == "sample" else 1000000000
    unit_name = "MB" if mode == "sample" else "GB"

    plt.figure(figsize=(8, 5))
    plt.bar(df["format"], df["bytes"] / unit, color=colors)
    plt.ylabel(f"Logical size ({unit_name})")
    plt.title("Storage size by file format")

    for i, value in enumerate(df["bytes"]):
        ratio = df["bytes"].iloc[0] / value
        plt.text(i, value / unit, f"{ratio:.2f}x", ha="center")

    save("c1_storage")
else:
    print("Skipped C1: storage measurements unavailable")


if benchmark.exists():
    df = pd.read_csv(benchmark)
    df["format"] = df["table"].str.split("_").str[-1]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    for ax, engine in zip(axes, ["hive", "spark"]):
        data = df[df["engine"] == engine]
        data = data.pivot(
            index="query",
            columns="format",
            values="median_seconds"
        )
        data[["csv", "parquet", "orc"]].plot(
            kind="bar", ax=ax, color=colors, rot=0
        )
        ax.set_title(engine.upper())
        ax.set_ylabel("Median execution time (seconds)")
        ax.set_xlabel("Benchmark query")

    save("c2_benchmark")
else:
    print("Skipped C2: benchmark summary unavailable")


if pruning.exists():
    df = pd.read_csv(pruning)

    fig, axes = plt.subplots(1, 2, figsize=(10, 5))

    axes[0].bar(df["format"], df["seconds"])
    axes[0].set_ylabel("Seconds")
    axes[0].set_title("Query execution time")

    axes[1].bar(df["format"], df["mb_read"])
    axes[1].set_ylabel("MB read")
    axes[1].set_title("Data read")

    save("c3_pruning")
else:
    print("Skipped C3: pruning measurements unavailable")


df = pd.read_csv(results / "a1_airlines.csv")
df = df.sort_values("on_time_pct")

plt.figure(figsize=(10, 8))
plt.barh(df["carrier"], df["on_time_pct"])
plt.xlabel("On-time arrivals (%)")
plt.xlim(0, 100)
plt.title("Airline on-time performance")

if mode == "sample":
    average = pd.read_csv(results / "a8_trend.csv")
    plt.axvline(
        average["on_time_pct"].iloc[0],
        linestyle="--", color="black",
        label="Sample average"
    )
    plt.legend()

save("c4_airlines")


df = pd.read_csv(results / "a2_airports.csv")
df = df.nlargest(15, "avg_dep_delay_min")
df = df.sort_values("avg_dep_delay_min")

plt.figure(figsize=(10, 7))
plt.barh(df["origin"], df["avg_dep_delay_min"])
plt.xlabel("Average departure delay (minutes)")
plt.title("15 airports with the highest departure delay")
save("c5_airports")


df = pd.read_csv(results / "a3_seasons.csv")

plt.figure(figsize=(10, 5))
plt.plot(df["month"], df["late_pct"], marker="o",
         label="Late arrivals")
plt.plot(df["month"], df["cancel_pct"], marker="o",
         label="Cancellations")
plt.xticks(range(1, 13))
plt.xlabel("Month")
plt.ylabel("Percentage (%)")
plt.title("Monthly flight performance")
plt.legend()
save("c6_seasons")


df = pd.read_csv(results / "a4_hour.csv")

plt.figure(figsize=(10, 5))
plt.plot(df["dep_hour"], df["late_dep_pct"], marker="o")
plt.xlabel("Scheduled departure hour")
plt.ylabel("Late departures (%)")
plt.title("Departure delays by hour")
plt.xticks(range(5, 24))
plt.grid(alpha=0.3)
save("c7_hour")


df = pd.read_csv(results / "a5_causes.csv")
df = df.set_index("year")

df.plot(kind="bar", stacked=True, figsize=(12, 6))
plt.ylabel("Share of delay minutes (%)")
plt.xlabel("Year")
plt.title("Causes of flight delays")
plt.legend(title="Delay cause")
plt.xticks(rotation=45)
save("c8_causes")


df = pd.read_csv(results / "a6_airline_season.csv")

data = df.pivot(
    index="carrier",
    columns="season",
    values="avg_arr_delay_min"
)

data = data.reindex(
    columns=["Winter", "Spring", "Summer", "Fall"]
)

plt.figure(figsize=(9, 8))
plt.imshow(data.values, aspect="auto", cmap="RdYlGn_r")
plt.colorbar(label="Average arrival delay (minutes)")
plt.xticks(range(len(data.columns)), data.columns)
plt.yticks(range(len(data.index)), data.index)

for i in range(len(data.index)):
    for j in range(len(data.columns)):
        value = data.iloc[i, j]
        if pd.notna(value):
            plt.text(j, i, f"{value:.1f}",
                     ha="center", va="center")

plt.title("Airline arrival delays by season")
save("c9_heatmap")

print("Chart generation completed")
