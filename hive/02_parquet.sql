USE airline;

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;

CREATE TABLE flights_parquet
PARTITIONED BY (year, month)
STORED AS PARQUET
AS
SELECT * FROM flights_csv
WHERE year = 2019 AND month = 7;
