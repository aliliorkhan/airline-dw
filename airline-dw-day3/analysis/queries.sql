
CREATE OR REPLACE TEMP VIEW f AS
SELECT *,
    CASE
        WHEN month IN (12,1,2) THEN 'Winter'
        WHEN month IN (3,4,5) THEN 'Spring'
        WHEN month IN (6,7,8) THEN 'Summer'
        ELSE 'Fall'
    END AS season,
    CAST(crs_dep_time / 100 AS INT) AS dep_hour,
    CASE
        WHEN cancelled = 0 AND diverted = 0 THEN 1
        ELSE 0
    END AS flown
FROM {t};

SELECT f.carrier, c.description AS name,
       COUNT(*) AS flights,
       ROUND(100 * AVG(1 - arr_del15), 1) AS on_time_pct,
       ROUND(AVG(arr_delay), 1) AS avg_arr_delay_min
FROM f
LEFT JOIN airline.carriers c ON f.carrier = c.code
WHERE flown = 1 AND year BETWEEN 2019 AND 2024
GROUP BY f.carrier, c.description
HAVING COUNT(*) > {airline_min}
ORDER BY on_time_pct DESC;

SELECT origin, a.description AS name,
       COUNT(*) AS departures,
       ROUND(AVG(dep_delay), 1) AS avg_dep_delay_min,
       ROUND(100 * AVG(dep_del15), 1) AS late_dep_pct
FROM f
LEFT JOIN airline.airports a ON f.origin = a.code
WHERE flown = 1
GROUP BY origin, a.description
HAVING COUNT(*) >= {airport_min}
ORDER BY avg_dep_delay_min DESC;

SELECT season, month, COUNT(*) AS flights,
       ROUND(100 * AVG(CASE WHEN flown = 1 THEN arr_del15 END), 1) AS late_pct,
       ROUND(AVG(CASE WHEN flown = 1 THEN arr_delay END), 1) AS avg_arr_delay_min,
       ROUND(100 * AVG(cancelled), 2) AS cancel_pct
FROM f
GROUP BY season, month
ORDER BY month;

SELECT dep_hour,
       ROUND(100 * AVG(dep_del15), 1) AS late_dep_pct,
       ROUND(AVG(dep_delay), 1) AS avg_dep_delay_min,
       COUNT(*) AS flights
FROM f
WHERE flown = 1 AND dep_hour BETWEEN 5 AND 23
GROUP BY dep_hour
ORDER BY dep_hour;

SELECT day_of_week,
       ROUND(100 * AVG(dep_del15), 1) AS late_dep_pct,
       ROUND(AVG(dep_delay), 1) AS avg_dep_delay_min,
       COUNT(*) AS flights
FROM f
WHERE flown = 1
GROUP BY day_of_week
ORDER BY day_of_week;

WITH causes AS (
    SELECT year,
           SUM(carrier_delay) AS carrier,
           SUM(weather_delay) AS weather,
           SUM(nas_delay) AS nas,
           SUM(security_delay) AS security,
           SUM(late_aircraft_delay) AS late_aircraft
    FROM f
    WHERE arr_del15 = 1 AND flown = 1
      AND carrier_delay IS NOT NULL
      AND weather_delay IS NOT NULL
      AND nas_delay IS NOT NULL
      AND security_delay IS NOT NULL
      AND late_aircraft_delay IS NOT NULL
    GROUP BY year
),
totals AS (
    SELECT *,
           carrier + weather + nas + security + late_aircraft AS total
    FROM causes
)
SELECT year,
       ROUND(100 * carrier / NULLIF(total, 0), 1) AS carrier_pct,
       ROUND(100 * weather / NULLIF(total, 0), 1) AS weather_pct,
       ROUND(100 * nas / NULLIF(total, 0), 1) AS nas_pct,
       ROUND(100 * security / NULLIF(total, 0), 1) AS security_pct,
       ROUND(100 * late_aircraft / NULLIF(total, 0), 1) AS late_aircraft_pct
FROM totals
ORDER BY year;

SELECT carrier, season,
       ROUND(AVG(arr_delay), 1) AS avg_arr_delay_min,
       ROUND(100 * AVG(arr_del15), 1) AS late_pct
FROM f
WHERE flown = 1 AND year BETWEEN 2019 AND 2024
GROUP BY carrier, season
ORDER BY carrier, season;

SELECT origin, dest, COUNT(*) AS flights,
       ROUND(100 * AVG(arr_del15), 1) AS late_pct,
       ROUND(AVG(arr_delay), 1) AS avg_arr_delay_min
FROM f
WHERE flown = 1
GROUP BY origin, dest
ORDER BY flights DESC
LIMIT 20;

SELECT year, COUNT(*) AS flights,
       ROUND(100 * AVG(CASE WHEN flown = 1 THEN 1 - arr_del15 END), 1) AS on_time_pct,
       ROUND(100 * AVG(cancelled), 2) AS cancel_pct
FROM f
GROUP BY year
ORDER BY year;
