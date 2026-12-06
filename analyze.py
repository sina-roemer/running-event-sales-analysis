"""Run DuckDB analysis and create a chart, one-page PDF, and application text."""

import os
import textwrap
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle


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


def draw_channel_chart(ax, channel_results):
    results = list(reversed(channel_results))
    channels = [row["channel"] for row in results]
    registrations = [row["attributed_registrations"] for row in results]
    colors = ["#B8C9DC"] * len(results)
    colors[-1] = "#197C78"

    bars = ax.barh(channels, registrations, color=colors, height=0.58)
    ax.set_title(
        "Attributed registrations by channel",
        loc="left",
        fontsize=11,
        weight="bold",
        color="#18304B",
        pad=10,
    )
    ax.set_xlabel("Attributed registrations", color="#506174", labelpad=7)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: "{:,.0f}".format(value)))
    ax.set_xlim(0, max(registrations) * 1.18)
    ax.grid(axis="x", color="#E5EBF1", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", colors="#506174", labelsize=9, length=0, pad=6)
    ax.bar_label(
        bars,
        labels=["{:,.0f}".format(value) for value in registrations],
        padding=5,
        fontsize=9,
        color="#18304B",
    )
    for spine in ax.spines.values():
        spine.set_visible(False)


def create_chart(channel_results):
    fig, ax = plt.subplots(figsize=(8.5, 4.9), facecolor="white")
    draw_channel_chart(ax, channel_results)
    fig.subplots_adjust(left=0.19, right=0.96, top=0.88, bottom=0.19)
    fig.text(
        0.19,
        0.045,
        DISCLOSURE,
        fontsize=8,
        color="#68788A",
    )
    fig.savefig(CHART_FILE, dpi=180, facecolor="white")
    plt.close(fig)


def add_rounded_box(fig, x, y, width, height, facecolor, edgecolor="#E2E8F0"):
    box = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.006,rounding_size=0.012",
        transform=fig.transFigure,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=0.8,
        zorder=0,
    )
    fig.add_artist(box)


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
    fig.add_artist(
        Rectangle(
            (0, 0.815),
            1,
            0.185,
            transform=fig.transFigure,
            facecolor="#18304B",
            edgecolor="none",
            zorder=0,
        )
    )
    fig.text(
        0.08,
        0.967,
        "RUNNING EVENT MARKETING  /  SQL WORK SAMPLE",
        fontsize=9,
        color="#A8D8D4",
        weight="bold",
    )
    fig.text(
        0.08,
        0.916,
        "Which channels bring the most\nattributed registrations?",
        fontsize=21,
        color="white",
        weight="bold",
        linespacing=1.1,
        va="top",
    )
    fig.text(
        0.08,
        0.842,
        "11 running events     |     4 channels     |     {} observations     |     DuckDB SQL"
        .format(event_count),
        fontsize=9,
        color="#E0E8F0",
    )

    cards = [
        ("TOP CHANNEL", leader["channel"]),
        ("ATTRIBUTED REGISTRATIONS", "{:,}".format(leader["attributed_registrations"])),
        ("COST PER REGISTRATION", "EUR {:.2f}".format(leader["cost_per_registration_eur"])),
    ]
    card_x = [0.08, 0.365, 0.65]
    for x, (label, value) in zip(card_x, cards):
        add_rounded_box(fig, x, 0.714, 0.27, 0.078, "#F2F6FA")
        fig.text(x + 0.018, 0.767, label, fontsize=7, color="#68788A", weight="bold")
        fig.text(x + 0.018, 0.731, value, fontsize=12, color="#18304B", weight="bold")

    chart_ax = fig.add_axes([0.11, 0.425, 0.79, 0.255])
    draw_channel_chart(chart_ax, channel_results)
    chart_ax.set_xlabel("Attributed registrations", fontsize=8, labelpad=5)

    add_rounded_box(fig, 0.08, 0.31, 0.84, 0.09, "#F2F6FA")
    fig.text(0.105, 0.376, "SQL-DERIVED FINDING", fontsize=8, color="#197C78", weight="bold")
    fig.text(
        0.105,
        0.345,
        textwrap.fill(finding, width=108),
        fontsize=8.5,
        color="#26384A",
        linespacing=1.35,
        va="top",
    )

    add_rounded_box(fig, 0.08, 0.185, 0.84, 0.105, "#FFFFFF", edgecolor="#C9D6E2")
    fig.text(
        0.105,
        0.264,
        "PRACTICAL NEXT-STEP HYPOTHESIS",
        fontsize=8,
        color="#3569A8",
        weight="bold",
    )
    fig.text(
        0.105,
        0.235,
        textwrap.fill(hypothesis, width=108),
        fontsize=8.5,
        color="#26384A",
        linespacing=1.35,
        va="top",
    )

    add_rounded_box(fig, 0.08, 0.055, 0.84, 0.105, "#FFF7ED", edgecolor="#F1D4B5")
    fig.text(
        0.105,
        0.134,
        "DATA DISCLOSURE",
        fontsize=8,
        color="#9B4D20",
        weight="bold",
    )
    disclosure = (
        "Synthetic data — illustrative portfolio project, not historical Hikimus "
        "performance. Channel rates reflect generator assumptions, not measured "
        "campaign results. This analysis was created as an independent work sample."
    )
    fig.text(
        0.105,
        0.107,
        textwrap.fill(disclosure, width=108),
        fontsize=8,
        color="#69452E",
        linespacing=1.35,
        va="top",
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
