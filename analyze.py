"""Run DuckDB analysis and create a chart, one-page PDF, and application text."""

import os
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


PROJECT_DIR = Path(__file__).resolve().parent
SQL_FILE = PROJECT_DIR / "analysis.sql"
OUTPUT_DIR = PROJECT_DIR / "outputs"
CHART_FILE = OUTPUT_DIR / "channel_performance.png"
PDF_FILE = OUTPUT_DIR / "work_sample.pdf"
DESCRIPTION_FILE = OUTPUT_DIR / "application_description.txt"
DISCLOSURE = "Synthetic data — illustrative only, not historical Hikimus results."


def run_sql():
    connection = duckdb.connect(database=":memory:")
    previous_directory = Path.cwd()
    try:
        os.chdir(PROJECT_DIR)
        connection.execute(SQL_FILE.read_text(encoding="utf-8"))
        event_rows = connection.execute(
            "SELECT * FROM event_channel_metrics ORDER BY event, channel"
        ).fetchall()
        channel_rows = connection.execute(
            "SELECT * FROM channel_performance "
            "ORDER BY attributed_registrations DESC"
        ).fetchall()
        column_names = [
            description[0]
            for description in connection.execute(
                "SELECT * FROM channel_performance LIMIT 0"
            ).description
        ]
        return event_rows, [dict(zip(column_names, row)) for row in channel_rows]
    finally:
        os.chdir(previous_directory)
        connection.close()


def create_chart(channel_results):
    channels = [row["channel"] for row in channel_results]
    registrations = [row["attributed_registrations"] for row in channel_results]

    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    bars = ax.bar(channels, registrations, color="#3569A8")
    ax.set_title("Attributed registrations by marketing channel", loc="left", weight="bold")
    ax.set_ylabel("Attributed registrations")
    ax.set_xlabel("Marketing channel")
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.bar_label(bars, padding=3, fmt="%d")
    fig.text(0.5, 0.015, DISCLOSURE, ha="center", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(CHART_FILE, dpi=180, bbox_inches="tight")
    plt.close(fig)


def create_pdf(channel_results, event_count):
    leader = channel_results[0]
    finding = (
        "In this generated sample, {} recorded the most attributed registrations "
        "({:,}), with {:.2%} visit-to-registration conversion and EUR {:.2f} cost "
        "per registration. This ranking reflects the generator's channel assumptions, "
        "not measured campaign performance."
    ).format(
        leader["channel"],
        leader["attributed_registrations"],
        leader["visit_to_registration_rate"],
        leader["cost_per_registration_eur"],
    )
    hypothesis = (
        "Next-step hypothesis: test a small, measurable allocation to {} at one "
        "event, then compare registrations and cost per registration with the "
        "other channels. This is a testable hypothesis, not a causal conclusion."
    ).format(leader["channel"])

    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    fig.text(
        0.08,
        0.95,
        "RUNNING EVENT MARKETING",
        fontsize=10,
        color="#3569A8",
        weight="bold",
    )
    fig.text(
        0.08,
        0.91,
        "Which channels bring the most registrations?",
        fontsize=20,
        weight="bold",
    )
    fig.text(
        0.08,
        0.865,
        "Scope: 11 running events, 4 channels, {} event-channel observations. "
        "DuckDB SQL analysis of impressions, clicks, visits, registrations, and spend."
        .format(event_count),
        fontsize=10,
        color="#333333",
        wrap=True,
    )

    chart_ax = fig.add_axes([0.08, 0.43, 0.84, 0.37])
    chart_ax.imshow(plt.imread(CHART_FILE))
    chart_ax.axis("off")

    fig.text(0.08, 0.365, "SQL-derived finding", fontsize=12, weight="bold")
    fig.text(0.08, 0.325, finding, fontsize=11, wrap=True, color="#222222")
    fig.text(0.08, 0.245, "Practical next-step hypothesis", fontsize=12, weight="bold")
    fig.text(0.08, 0.205, hypothesis, fontsize=10, wrap=True, color="#222222")

    fig.text(
        0.08,
        0.10,
        "Data disclosure",
        fontsize=10,
        weight="bold",
        color="#9B3D24",
    )
    fig.text(
        0.08,
        0.065,
        "Synthetic data — illustrative portfolio project, not historical Hikimus "
        "performance. The analysis is an independent work sample, not a claim "
        "that this analysis was conducted at Hikimus.",
        fontsize=9,
        color="#555555",
        wrap=True,
    )
    with PdfPages(PDF_FILE) as pdf:
        pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def create_application_description(channel_results):
    leader = channel_results[0]
    description = (
        "In this seeded sample, {} ranks first with {:,} attributed registrations, "
        "{:.2%} visit-to-registration conversion, and EUR {:.2f} cost per registration. "
        "These results reflect generator assumptions, not measured campaign effects. "
        "DuckDB SQL evaluates 44 observations across 11 events and four channels, "
        "calculating click-through rate, conversion, and cost efficiency. A small "
        "allocation test at one event could compare channel outcomes. All data are "
        "synthetic, not historical Hikimus results."
    ).format(
        leader["channel"],
        leader["attributed_registrations"],
        leader["visit_to_registration_rate"],
        leader["cost_per_registration_eur"],
    )
    word_count = len(description.split())
    if not 50 <= word_count <= 80:
        raise ValueError("Application description must contain 50–80 words.")
    DESCRIPTION_FILE.write_text(description + "\n", encoding="utf-8")
    return description


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    event_results, channel_results = run_sql()
    if len(event_results) != 44 or len(channel_results) != 4:
        raise ValueError("Expected 44 event-channel rows and 4 channel summaries.")

    create_chart(channel_results)
    create_pdf(channel_results, len(event_results))
    description = create_application_description(channel_results)

    print("Channel performance from DuckDB:")
    for row in channel_results:
        print(
            "{}: {} registrations, CTR {:.2%}, conversion {:.2%}, "
            "EUR {:.2f} per registration".format(
                row["channel"],
                row["attributed_registrations"],
                row["click_through_rate"],
                row["visit_to_registration_rate"],
                row["cost_per_registration_eur"],
            )
        )
    print("Event-channel observations: {}".format(len(event_results)))
    print("Application description words: {}".format(len(description.split())))
    print("Created chart, one-page PDF, and application description in outputs/.")


if __name__ == "__main__":
    main()
