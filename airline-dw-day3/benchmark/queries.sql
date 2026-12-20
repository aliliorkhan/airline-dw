
SELECT COUNT(*) FROM {t};

SELECT carrier, AVG(arr_delay)
FROM {t}
GROUP BY carrier;

SELECT origin, COUNT(*), AVG(dep_delay)
FROM {t}
WHERE year = 2019 AND month = 7
GROUP BY origin;

SELECT flight_date, origin, dest, arr_delay
FROM {t}
WHERE tail_num = '249NV';

SELECT year, month, carrier, origin,
       COUNT(*), AVG(arr_delay), SUM(cancelled)
FROM {t}
GROUP BY year, month, carrier, origin
ORDER BY year, month;
