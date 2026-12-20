
USE airline;

SELECT COUNT(*) AS total_flights
FROM flights_csv;

SELECT COUNT(*) AS missing_values
FROM flights_csv
WHERE flight_date IS NULL
   OR carrier IS NULL
   OR origin IS NULL
   OR dest IS NULL;

SELECT COUNT(*) AS cancelled_flights
FROM flights_csv
WHERE cancelled = 1;

SELECT COUNT(*) AS diverted_flights
FROM flights_csv
WHERE diverted = 1;

SELECT COUNT(*) AS missing_arr_delay
FROM flights_csv
WHERE arr_delay IS NULL;

SELECT MIN(dep_delay) AS min_dep_delay,
       MAX(dep_delay) AS max_dep_delay,
       MIN(arr_delay) AS min_arr_delay,
       MAX(arr_delay) AS max_arr_delay
FROM flights_csv;

SELECT flight_date, carrier, flight_num,
       origin, dest, crs_dep_time,
       COUNT(*) AS occurrences
FROM flights_csv
GROUP BY flight_date, carrier, flight_num,
         origin, dest, crs_dep_time
HAVING COUNT(*) > 1
LIMIT 20;

SHOW PARTITIONS flights_csv;

SELECT year, COUNT(*) AS total_flights
FROM flights_csv
GROUP BY year
ORDER BY year;

SELECT year, month, COUNT(*) AS total_flights
FROM flights_csv
GROUP BY year, month
ORDER BY year, month;
