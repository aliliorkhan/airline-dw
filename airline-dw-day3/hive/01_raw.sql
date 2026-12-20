
CREATE DATABASE IF NOT EXISTS airline;

USE airline;

CREATE EXTERNAL TABLE IF NOT EXISTS flights_csv (
    flight_date DATE,
    day_of_month TINYINT,
    day_of_week TINYINT,
    carrier STRING,
    flight_num INT,
    tail_num STRING,
    origin STRING,
    origin_state STRING,
    dest STRING,
    dest_state STRING,
    crs_dep_time SMALLINT,
    dep_time SMALLINT,
    dep_delay INT,
    dep_del15 TINYINT,
    dep_time_blk STRING,
    taxi_out INT,
    taxi_in INT,
    crs_arr_time SMALLINT,
    arr_time SMALLINT,
    arr_delay INT,
    arr_del15 TINYINT,
    cancelled TINYINT,
    cancellation_code STRING,
    diverted TINYINT,
    crs_elapsed_time INT,
    actual_elapsed_time INT,
    air_time INT,
    distance INT,
    carrier_delay INT,
    weather_delay INT,
    nas_delay INT,
    security_delay INT,
    late_aircraft_delay INT
)
PARTITIONED BY (year SMALLINT, month TINYINT)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/data/airline/raw/flights'
TBLPROPERTIES ('serialization.null.format' = '');

MSCK REPAIR TABLE flights_csv;

SHOW PARTITIONS flights_csv;
