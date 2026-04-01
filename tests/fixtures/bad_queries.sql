-- SQL with serverless incompatibilities

-- Hive LOAD DATA - not supported
LOAD DATA INPATH '/mnt/data/input.csv' INTO TABLE raw_orders;

-- Hive SerDe - not supported
CREATE TABLE legacy_table
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe'
STORED AS TEXTFILE;

-- Global temp view - not supported
SELECT * FROM global_temp.my_view;

-- Cache table - not supported
CACHE TABLE orders;

-- Blocked spark config via SET
SET spark.executor.memory = 4g;
SET spark.driver.maxResultSize = 2g;

-- Allowed spark config - should NOT be flagged
SET spark.sql.shuffle.partitions = 200;
SET spark.sql.session.timeZone = 'UTC';

-- DBFS path - not supported
SELECT * FROM csv.`dbfs:/mnt/data/orders.csv`;

-- Hive variable syntax
SELECT * FROM ${hivevar:my_table};
