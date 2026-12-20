USE airline;

SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=1000;
SET hive.exec.max.dynamic.partitions.pernode=1000;

-- The runner verifies the column order and complete source partition set first.
-- Dynamic partition columns year and month are the last two source columns.
INSERT OVERWRITE TABLE flights_parquet PARTITION (year, month)
SELECT * FROM flights_csv;

INSERT OVERWRITE TABLE flights_orc PARTITION (year, month)
SELECT * FROM flights_csv;
