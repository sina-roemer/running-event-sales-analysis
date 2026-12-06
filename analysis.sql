-- Load one row per event and marketing channel from the reproducible CSV.
CREATE OR REPLACE VIEW campaign_data AS
SELECT *
FROM read_csv_auto('data/marketing_performance.csv', header = true);

-- Calculate event-level metrics so channel differences can be inspected by event.
CREATE OR REPLACE VIEW event_channel_metrics AS
SELECT
    event,
    channel,
    SUM(impressions) AS impressions,
    SUM(clicks) AS clicks,
    SUM(visits) AS visits,
    SUM(attributed_registrations) AS attributed_registrations,
    SUM(spend_eur) AS spend_eur,
    SUM(clicks)::DOUBLE / NULLIF(SUM(impressions), 0) AS click_through_rate,
    SUM(attributed_registrations)::DOUBLE / NULLIF(SUM(visits), 0)
        AS visit_to_registration_rate,
    SUM(spend_eur) / NULLIF(SUM(attributed_registrations), 0)
        AS cost_per_registration_eur
FROM campaign_data
GROUP BY event, channel;

-- Compare channels across all events using volume-weighted funnel rates.
CREATE OR REPLACE VIEW channel_performance AS
SELECT
    channel,
    SUM(impressions) AS impressions,
    SUM(clicks) AS clicks,
    SUM(visits) AS visits,
    SUM(attributed_registrations) AS attributed_registrations,
    SUM(spend_eur) AS spend_eur,
    SUM(clicks)::DOUBLE / NULLIF(SUM(impressions), 0) AS click_through_rate,
    SUM(attributed_registrations)::DOUBLE / NULLIF(SUM(visits), 0)
        AS visit_to_registration_rate,
    SUM(spend_eur) / NULLIF(SUM(attributed_registrations), 0)
        AS cost_per_registration_eur,
    RANK() OVER (ORDER BY SUM(attributed_registrations) DESC)
        AS registration_rank
FROM campaign_data
GROUP BY channel;

-- Inspect the event-level and overall channel results.
SELECT *
FROM event_channel_metrics
ORDER BY event, attributed_registrations DESC;

SELECT *
FROM channel_performance
ORDER BY attributed_registrations DESC;
