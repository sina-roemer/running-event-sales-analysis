"""Generate a reproducible synthetic running-event marketing dataset."""

import csv
import random
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = PROJECT_DIR / "data" / "marketing_performance.csv"
RANDOM_SEED = 20261206

# CPM, click-through rate, click-to-visit rate, and visit-to-registration rate.
CHANNELS = {
    "Paid Search": (15.0, 0.038, 0.91, 0.078),
    "Paid Social": (7.5, 0.018, 0.81, 0.052),
    "Email": (4.0, 0.055, 0.96, 0.095),
    "Event Partners": (11.0, 0.030, 0.89, 0.085),
}


def main():
    rng = random.Random(RANDOM_SEED)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            [
                "event",
                "channel",
                "impressions",
                "clicks",
                "visits",
                "attributed_registrations",
                "spend_eur",
            ]
        )

        for event_number in range(1, 12):
            event_factor = rng.uniform(0.84, 1.16)
            for channel, (cpm, ctr, visit_rate, conversion_rate) in CHANNELS.items():
                spend = rng.uniform(250.0, 900.0)
                impressions = max(1, round(spend / cpm * 1000))
                clicks = max(
                    1,
                    min(
                        impressions,
                        round(impressions * ctr * event_factor * rng.uniform(0.88, 1.12)),
                    ),
                )
                visits = max(
                    1,
                    min(clicks, round(clicks * visit_rate * rng.uniform(0.95, 1.02))),
                )
                registrations = max(
                    1,
                    min(
                        visits,
                        round(
                            visits
                            * conversion_rate
                            * event_factor
                            * rng.uniform(0.88, 1.12)
                        ),
                    ),
                )
                writer.writerow(
                    [
                        "Event {:02d}".format(event_number),
                        channel,
                        impressions,
                        clicks,
                        visits,
                        registrations,
                        "{:.2f}".format(spend),
                    ]
                )

    print("Wrote 44 synthetic observations to {}".format(OUTPUT_FILE))


if __name__ == "__main__":
    main()
