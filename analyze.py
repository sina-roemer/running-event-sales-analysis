"""Run DuckDB analysis and create portfolio screenshots, a PDF, and application text."""

import os
import re
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import FuncFormatter
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image, ImageDraw, ImageFont


PROJECT_DIR = Path(__file__).resolve().parent
SQL_FILE = PROJECT_DIR / "analysis.sql"
OUTPUT_DIR = PROJECT_DIR / "outputs"
SCREENSHOTS_DIR = OUTPUT_DIR / "screenshots"
CHART_FILE = OUTPUT_DIR / "channel_performance.png"
PDF_FILE = OUTPUT_DIR / "work_sample.pdf"
DESCRIPTION_FILE = OUTPUT_DIR / "application_description.txt"
PLATFORM_SCREENSHOT_FILE = SCREENSHOTS_DIR / "github_repository.png"
PYTHON_SCREENSHOT_FILE = SCREENSHOTS_DIR / "python_analysis_excerpt.png"
SQL_SCREENSHOT_FILE = SCREENSHOTS_DIR / "sql_channel_view.png"
RESULTS_SCREENSHOT_FILE = SCREENSHOTS_DIR / "sql_channel_results.png"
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


def screenshot_font(size, family="DejaVu Sans", weight="normal"):
    path = font_manager.findfont(
        font_manager.FontProperties(family=family, weight=weight)
    )
    return ImageFont.truetype(path, size)


def create_code_screenshot(source_path, target_path, title, start_marker, end_marker):
    source_lines = source_path.read_text(encoding="utf-8").splitlines()
    start = next(
        index for index, line in enumerate(source_lines) if start_marker in line
    )
    end = next(
        index
        for index in range(start, len(source_lines))
        if end_marker in source_lines[index]
    )
    excerpt = [(index + 1, source_lines[index]) for index in range(start, end + 1)]

    font = screenshot_font(26, family="DejaVu Sans Mono")
    title_font = screenshot_font(26, weight="bold")
    line_height = 40
    left = 44
    line_number_width = 72
    code_x = left + line_number_width
    text_width = max(
        int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(line, font=font))
        for _, line in excerpt
    )
    width = max(1500, code_x + text_width + 54)
    height = 100 + len(excerpt) * line_height + 34

    image = Image.new("RGB", (width, height), "#0D1726")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 78), fill="#172438")
    draw.ellipse((30, 30, 46, 46), fill="#F77669")
    draw.ellipse((57, 30, 73, 46), fill="#E5B567")
    draw.ellipse((84, 30, 100, 46), fill="#73C991")
    draw.text((124, 25), title, font=title_font, fill="#E8EEF6")

    keywords = re.compile(
        r"^\s*(CREATE|SELECT|FROM|WHERE|GROUP|AS|def|return|try|finally|"
        r"connection|SUM|RANK|ORDER|BY)\b",
        re.IGNORECASE,
    )
    for row, (line_number, line) in enumerate(excerpt):
        y = 96 + row * line_height
        if row % 2 == 0:
            draw.rectangle((24, y - 3, width - 24, y + line_height - 3), fill="#111E2F")
        number = str(line_number)
        number_width = draw.textlength(number, font=font)
        draw.text(
            (left + line_number_width - number_width - 14, y),
            number,
            font=font,
            fill="#718198",
        )
        if line.lstrip().startswith(("--", "#")):
            color = "#8CB79A"
        elif keywords.match(line):
            color = "#8BD5CA"
        else:
            color = "#DCE6F2"
        draw.text((code_x, y), line, font=font, fill=color)

    image.save(target_path, optimize=True)


def create_sql_results_screenshot(channel_results):
    width = 1900
    margin = 52
    header_height = 132
    table_header_height = 78
    row_height = 78
    footer_height = 80
    height = header_height + table_header_height + len(channel_results) * row_height + footer_height
    image = Image.new("RGB", (width, height), "#F3F6FA")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (24, 20, width - 24, height - 20),
        radius=22,
        fill="#FFFFFF",
        outline="#D9E2EC",
        width=2,
    )
    draw.rounded_rectangle(
        (24, 20, width - 24, header_height),
        radius=22,
        fill="#18304B",
    )
    draw.rectangle((24, 86, width - 24, header_height), fill="#18304B")
    title_font = screenshot_font(31, weight="bold")
    label_font = screenshot_font(21)
    header_font = screenshot_font(24, weight="bold")
    row_font = screenshot_font(28)
    draw.text((margin, 42), "DuckDB query output", font=title_font, fill="#FFFFFF")
    draw.text(
        (margin, 86),
        "channel_performance  |  4 channel rows",
        font=label_font,
        fill="#C5D3E2",
    )

    columns = [
        ("Channel", 330),
        ("Registrations", 320),
        ("CTR", 220),
        ("Visit → registration", 450),
        ("Cost / registration", 370),
    ]
    x_positions = [margin]
    for _, column_width in columns:
        x_positions.append(x_positions[-1] + column_width)
    if x_positions[-1] > width - margin:
        columns[-1] = (columns[-1][0], columns[-1][1] - (x_positions[-1] - (width - margin)))
        x_positions[-1] = width - margin

    table_top = header_height
    draw.rectangle((margin, table_top, width - margin, table_top + table_header_height), fill="#EAF0F6")
    for index, (label, _) in enumerate(columns):
        draw.text(
            (x_positions[index] + 14, table_top + 26),
            label,
            font=header_font,
            fill="#40566D",
        )

    for row_index, row in enumerate(channel_results):
        y = table_top + table_header_height + row_index * row_height
        if row_index % 2 == 0:
            draw.rectangle((margin, y, width - margin, y + row_height), fill="#F8FAFC")
        values = [
            row["channel"],
            "{:,}".format(row["attributed_registrations"]),
            "{:.2%}".format(row["click_through_rate"]),
            "{:.2%}".format(row["visit_to_registration_rate"]),
            "EUR {:.2f}".format(row["cost_per_registration_eur"]),
        ]
        for index, value in enumerate(values):
            draw.text(
                (x_positions[index] + 14, y + 25),
                value,
                font=row_font,
                fill="#18304B",
            )
        draw.line((margin, y + row_height, width - margin, y + row_height), fill="#E2E8F0")

    disclosure = "Synthetic data — illustrative only, not historical Hikimus results."
    draw.text(
        (margin, height - footer_height + 18),
        disclosure,
        font=label_font,
        fill="#68788A",
    )
    image.save(RESULTS_SCREENSHOT_FILE, optimize=True)


def create_screenshot_assets(channel_results):
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    if not PLATFORM_SCREENSHOT_FILE.exists():
        raise FileNotFoundError(
            "Capture the public GitHub repository screenshot at {}".format(
                PLATFORM_SCREENSHOT_FILE
            )
        )
    create_code_screenshot(
        PROJECT_DIR / "analyze.py",
        PYTHON_SCREENSHOT_FILE,
        "analyze.py  |  DuckDB execution",
        "connection.execute(SQL_FILE.read_text",
        "return event_rows, [dict",
    )
    create_code_screenshot(
        PROJECT_DIR / "analysis.sql",
        SQL_SCREENSHOT_FILE,
        "analysis.sql  |  channel_performance",
        "CREATE OR REPLACE VIEW channel_performance AS",
        "GROUP BY channel;",
    )
    create_sql_results_screenshot(channel_results)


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


def add_pdf_header(fig, title, subtitle):
    fig.add_artist(
        Rectangle(
            (0, 0.89),
            1,
            0.11,
            transform=fig.transFigure,
            facecolor="#18304B",
            edgecolor="none",
            zorder=0,
        )
    )
    fig.text(
        0.08,
        0.965,
        "RUNNING EVENT MARKETING  /  PORTFOLIO WORK SAMPLE",
        fontsize=8,
        color="#A8D8D4",
        weight="bold",
    )
    fig.text(0.08, 0.916, title, fontsize=18, color="white", weight="bold")
    fig.text(0.08, 0.855, subtitle, fontsize=10, color="#506174")


def add_pdf_footer(fig, page_number):
    fig.text(
        0.08,
        0.035,
        "Synthetic data — illustrative only, not historical Hikimus results.",
        fontsize=7.5,
        color="#68788A",
    )
    fig.text(
        0.92,
        0.035,
        "{}/3".format(page_number),
        fontsize=7.5,
        color="#68788A",
        ha="right",
    )


def add_pdf_image(fig, image_path, bounds):
    axis = fig.add_axes(bounds)
    with Image.open(image_path) as image:
        axis.imshow(image.copy())
    axis.axis("off")


def create_pdf(channel_results, event_count):
    leader = channel_results[0]
    with PdfPages(PDF_FILE) as pdf:
        overview = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        add_pdf_header(
            overview,
            "Running event marketing",
            "Which channels bring the most attributed registrations?",
        )
        add_pdf_image(overview, PLATFORM_SCREENSHOT_FILE, [0.08, 0.19, 0.40, 0.62])
        add_rounded_box(overview, 0.54, 0.19, 0.38, 0.62, "#F2F6FA")
        overview.text(0.575, 0.755, "PROJECT SNAPSHOT", fontsize=8, color="#197C78", weight="bold")
        overview.text(0.575, 0.70, "11 running events", fontsize=12, color="#18304B", weight="bold")
        overview.text(0.575, 0.665, "4 marketing channels", fontsize=11, color="#40566D")
        overview.text(0.575, 0.63, "{} event-channel observations".format(event_count), fontsize=10, color="#40566D")
        overview.text(0.575, 0.555, "METHOD", fontsize=8, color="#197C78", weight="bold")
        overview.text(0.575, 0.465, "DuckDB SQL\nPython\nReproducible synthetic data", fontsize=10, color="#40566D", linespacing=1.7)
        overview.text(0.575, 0.39, "PUBLIC REPOSITORY", fontsize=8, color="#197C78", weight="bold")
        overview.text(
            0.575,
            0.29,
            "github.com/sina-roemer/\nrunning-event-marketing-\nsql-work-sample",
            fontsize=9,
            color="#3569A8",
            linespacing=1.5,
        )
        overview.text(0.575, 0.245, "Synthetic data — not historical Hikimus results.", fontsize=8, color="#9B4D20", wrap=True)
        overview.text(0.08, 0.16, "Public GitHub repository", fontsize=8, color="#68788A")
        add_pdf_footer(overview, 1)
        pdf.savefig(overview)
        plt.close(overview)

        results_page = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        add_pdf_header(
            results_page,
            "Channel performance",
            "SQL results across 44 synthetic event-channel observations",
        )
        add_pdf_image(results_page, CHART_FILE, [0.08, 0.515, 0.84, 0.31])
        results_page.text(
            0.08,
            0.48,
            "Email leads this generated sample; the ranking reflects generator assumptions.",
            fontsize=8.5,
            color="#40566D",
        )
        add_pdf_image(results_page, RESULTS_SCREENSHOT_FILE, [0.08, 0.19, 0.84, 0.24])
        results_page.text(
            0.08,
            0.155,
            "DuckDB view: channel_performance",
            fontsize=8,
            color="#68788A",
        )
        results_page.text(
            0.08,
            0.095,
            "Next-step hypothesis: test a small Email allocation at one event; compare cost per registration.",
            fontsize=8,
            color="#40566D",
        )
        add_pdf_footer(results_page, 2)
        pdf.savefig(results_page)
        plt.close(results_page)

        code_page = plt.figure(figsize=(8.27, 11.69), facecolor="white")
        add_pdf_header(
            code_page,
            "SQL and execution",
            "Code excerpts from the public repository",
        )
        add_pdf_image(code_page, PYTHON_SCREENSHOT_FILE, [0.08, 0.545, 0.84, 0.285])
        code_page.text(
            0.08,
            0.515,
            "Python — execute the SQL and retrieve channel-level results.",
            fontsize=8.5,
            color="#40566D",
        )
        add_pdf_image(code_page, SQL_SCREENSHOT_FILE, [0.08, 0.17, 0.84, 0.30])
        code_page.text(
            0.08,
            0.14,
            "SQL — aggregate signups, CTR, conversion, and cost per registration.",
            fontsize=8.5,
            color="#40566D",
        )
        add_pdf_footer(code_page, 3)
        pdf.savefig(code_page)
        plt.close(code_page)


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
    create_screenshot_assets(channel_results)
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
    print("Created chart, three-page PDF, screenshots, and application description in outputs/.")


if __name__ == "__main__":
    main()
