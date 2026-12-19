from pathlib import Path
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

OUT = Path("charts")
OUT.mkdir(parents=True, exist_ok=True)
COLORS = {"csv": "#64748b", "parquet": "#2563eb", "orc": "#16a34a"}


def save(name):
    plt.tight_layout()
    plt.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight")
    plt.close()


df_stor = pd.read_csv("logs/storage_sample.csv")
df_stor["format"] = df_stor["format"].str.lower()
df_stor["mb"] = df_stor["bytes"] / 1e6
csv_bytes = df_stor.loc[df_stor["format"] == "csv", "bytes"].iloc[0]

fig, ax = plt.subplots(figsize=(7.5, 4.5))
bars = ax.bar(
    df_stor["format"].str.upper(),
    df_stor["mb"],
    color=[COLORS[f] for f in df_stor["format"]],
    width=0.55,
)
ax.set_ylabel("Logical Size on HDFS (MB)")
ax.set_xlabel("Storage Format")
ax.set_title("Columnar formats cut HDFS storage by >82% vs CSV (July 2019 sample)")
ax.set_ylim(0, df_stor["mb"].max() * 1.18)
ax.grid(axis="y", alpha=0.25)
for bar, b in zip(bars, df_stor["bytes"]):
    ratio = csv_bytes / b
    pct = (1 - b / csv_bytes) * 100
    label = f"{b/1e6:.2f} MB\n({ratio:.2f}x | -{pct:.1f}%)" if ratio > 1.01 else f"{b/1e6:.2f} MB\n(1.00x baseline)"
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5, label, ha="center", va="bottom", fontsize=9)
save("c1_storage")

df_bench = pd.read_csv("logs/benchmark_sample_summary.csv")
df_bench["format"] = df_bench["table"].str.split("_").str[-1]

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), sharey=False)
for ax, engine, title in zip(
    axes,
    ["hive", "spark"],
    ["Hive (Beeline) - Median Query Latency", "Spark SQL - Median Query Latency"],
):
    sub = df_bench[df_bench["engine"] == engine].pivot(
        index="query", columns="format", values="median_seconds"
    )[["csv", "parquet", "orc"]]
    sub.plot(kind="bar", ax=ax, color=[COLORS["csv"], COLORS["parquet"], COLORS["orc"]], rot=0, width=0.72)
    ax.set_title(title)
    ax.set_ylabel("Median Execution Time (seconds)")
    ax.set_xlabel("Benchmark Query (B1-B5)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(["CSV", "Parquet (Snappy)", "ORC (Zlib)"], frameon=True)
fig.suptitle("Parquet and ORC outperform CSV up to 6.3x in Hive and 4.4x in Spark SQL", fontsize=12, fontweight="bold", y=1.02)
save("c2_benchmark")

df_duck = pd.read_csv("results/benchmark_summary.csv")
df_duck["format"] = df_duck["table"].str.split("_").str[-1]
piv_duck = df_duck.pivot(index="query", columns="format", values="median_seconds")[["csv", "parquet", "orc"]]

df_d4 = pd.read_csv("logs/bench_day4.csv")
d4_med = df_d4.groupby("table")["sec"].median()
d4_vals = [d4_med["csv_t"], d4_med["pq_t"], d4_med["orc_t"]]

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
piv_duck.plot(kind="bar", ax=axes[0], color=[COLORS["csv"], COLORS["parquet"], COLORS["orc"]], rot=0, width=0.72)
axes[0].set_title("DuckDB + PyArrow (B1-B5 Median)")
axes[0].set_ylabel("Median Execution Time (seconds)")
axes[0].set_xlabel("Benchmark Query")
axes[0].grid(axis="y", alpha=0.25)
axes[0].legend(["CSV", "Parquet", "ORC"], frameon=True)

bars = axes[1].bar(["CSV", "Parquet", "ORC"], d4_vals, color=[COLORS["csv"], COLORS["parquet"], COLORS["orc"]], width=0.55)
axes[1].set_title("Day 4 Spark Full-Scan Timing (5 Runs Median)")
axes[1].set_ylabel("Median Execution Time (seconds)")
axes[1].set_xlabel("Storage Format")
axes[1].set_ylim(0, max(d4_vals) * 1.2)
axes[1].grid(axis="y", alpha=0.25)
for bar, v in zip(bars, d4_vals):
    axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.06, f"{v:.3f} s", ha="center", va="bottom", fontsize=9, fontweight="bold")
fig.suptitle("Parquet is fastest across both DuckDB (0.257 s total) and Day 4 Spark (0.758 s)", fontsize=12, fontweight="bold", y=1.02)
save("c3_engine_comparison")

df_a1 = pd.read_csv("results/sample/a1_airlines.csv").sort_values("on_time_pct")
avg_ontime = pd.read_csv("results/sample/a8_trend.csv")["on_time_pct"].iloc[0]

fig, ax = plt.subplots(figsize=(9.5, 6.8))
bar_colors = ["#dc2626" if v < 75 else "#2563eb" if v < 82 else "#16a34a" for v in df_a1["on_time_pct"]]
ax.barh(df_a1["carrier"] + " - " + df_a1["name"].str.slice(0, 26), df_a1["on_time_pct"], color=bar_colors)
ax.axvline(avg_ontime, linestyle="--", color="#111827", linewidth=1.4, label=f"Sample average ({avg_ontime:.1f}%)")
ax.set_xlabel("On-Time Arrivals (%)")
ax.set_xlim(60, 95)
ax.set_title("Hawaiian (89.6%) and Alaska (84.1%) lead on-time rate; Frontier (67.7%) trails")
ax.grid(axis="x", alpha=0.25)
ax.legend(loc="lower right")
for i, v in enumerate(df_a1["on_time_pct"]):
    ax.text(v + 0.4, i, f"{v:.1f}%", va="center", fontsize=8.5)
save("c4_airlines")

df_a3 = pd.read_csv("results/day4/a3_airports.csv").nlargest(15, "delay").sort_values("delay")
fig, ax = plt.subplots(figsize=(9.5, 6.2))
ax.barh(df_a3["airport"], df_a3["delay"], color="#ea580c")
ax.set_xlabel("Average Departure Delay (minutes)")
ax.set_ylabel("Origin Airport (IATA)")
ax.set_title("New York area hubs (HPN 27.7 min, EWR 27.2 min) lead worst departure delays")
ax.set_xlim(0, df_a3["delay"].max() * 1.15)
ax.grid(axis="x", alpha=0.25)
for i, (v, fl) in enumerate(zip(df_a3["delay"], df_a3["flights"])):
    ax.text(v + 0.3, i, f"{v:.1f} min ({fl:,} flights)", va="center", fontsize=8.5)
save("c5_airports")

df_wd = pd.read_csv("results/day4/a2_weekday.csv")
wd_names = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}
df_wd["day_name"] = df_wd["weekday"].map(wd_names)

fig, ax = plt.subplots(figsize=(8.5, 4.5))
wd_colors = ["#dc2626" if d == 4 else "#16a34a" if d == 2 else "#2563eb" for d in df_wd["weekday"]]
bars = ax.bar(df_wd["day_name"], df_wd["delay"], color=wd_colors, width=0.58)
ax.set_ylabel("Average Departure Delay (minutes)")
ax.set_xlabel("Day of Week")
ax.set_title("Thursday has the highest average delay (18.6 min); Tuesday is lowest (11.8 min)")
ax.set_ylim(0, df_wd["delay"].max() * 1.18)
ax.grid(axis="y", alpha=0.25)
for bar, v in zip(bars, df_wd["delay"]):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3, f"{v:.1f} min", ha="center", va="bottom", fontsize=9)
save("c6_weekday")

df_hr = pd.read_csv("results/sample/a4_hour.csv")
fig, ax1 = plt.subplots(figsize=(10, 4.8))
l1 = ax1.plot(df_hr["dep_hour"], df_hr["late_dep_pct"], marker="o", color="#dc2626", linewidth=2, label="Late departures (%)")
ax1.set_xlabel("Scheduled Departure Hour (local time)")
ax1.set_ylabel("Late Departures (%)", color="#dc2626")
ax1.set_xticks(range(5, 24))
ax1.grid(alpha=0.25)

ax2 = ax1.twinx()
l2 = ax2.plot(df_hr["dep_hour"], df_hr["avg_dep_delay_min"], marker="s", linestyle="--", color="#2563eb", linewidth=1.8, label="Avg departure delay (min)")
ax2.set_ylabel("Average Departure Delay (minutes)", color="#2563eb")

lines = l1 + l2
labels = [l.get_label() for l in lines]
ax1.legend(lines, labels, loc="upper left")
plt.title("Delays compound through the day: 6.2% late at 05:00 vs 31.1% at 19:00")
save("c7_hour")

df_c5 = pd.read_csv("results/sample/a5_causes.csv").set_index("year")
df_c5.columns = ["Carrier", "Weather", "NAS (Airspace)", "Security", "Late Aircraft"]
fig, ax = plt.subplots(figsize=(8.5, 4.5))
vals = df_c5.iloc[0]
cause_colors = ["#2563eb", "#0891b2", "#eab308", "#64748b", "#dc2626"]
bars = ax.barh(vals.index, vals.values, color=cause_colors)
ax.set_xlabel("Share of Total Delay Minutes (%)")
ax.set_xlim(0, 48)
ax.set_title("Late-arriving aircraft (39.9%) and carrier issues (29.7%) drive 70% of delay minutes")
ax.grid(axis="x", alpha=0.25)
for bar, v in zip(bars, vals.values):
    ax.text(v + 0.6, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9.5, fontweight="bold")
save("c8_causes")

df_a6 = pd.read_csv("results/sample/a6_airline_season.csv").sort_values("avg_arr_delay_min", ascending=False)
fig, ax = plt.subplots(figsize=(9.5, 6.2))
sc = ax.scatter(df_a6["late_pct"], df_a6["avg_arr_delay_min"], s=130, c=df_a6["avg_arr_delay_min"], cmap="RdYlGn_r", edgecolors="#1e293b", linewidth=0.8)
for _, row in df_a6.iterrows():
    ax.annotate(row["carrier"], (row["late_pct"] + 0.35, row["avg_arr_delay_min"] + 0.25), fontsize=9, fontweight="bold")
ax.set_xlabel("Late Arrival Rate (%)")
ax.set_ylabel("Average Arrival Delay (minutes)")
ax.set_title("Carrier delay profile (July 2019): ExpressJet & JetBlue highest mean delay; Frontier highest late %")
ax.grid(alpha=0.25)
plt.colorbar(sc, label="Avg Arrival Delay (min)")
save("c9_carrier_matrix")
