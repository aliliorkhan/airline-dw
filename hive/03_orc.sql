USE airline;

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;

CREATE TABLE flights_orc
PARTITIONED BY (year, month)
STORED AS ORC
AS
SELECT * FROM flights_csv
WHERE year = 2019 AND month = 7;
