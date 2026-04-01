-- Legacy transformation SQL — multiple serverless incompatibilities

-- Blocked spark configs
SET spark.sql.autoBroadcastJoinThreshold = 10485760;
SET spark.executor.memory = 4g;
SET spark.driver.maxResultSize = 2g;

-- Allowed config — should NOT be flagged
SET spark.sql.shuffle.partitions = 200;
SET spark.sql.session.timeZone = 'UTC';

-- Hive-style table creation with SerDe
CREATE TABLE IF NOT EXISTS raw.clickstream (
  user_id STRING,
  event_type STRING,
  ts TIMESTAMP
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe'
STORED AS TEXTFILE
LOCATION 'dbfs:/mnt/raw/clickstream/';

-- Load data from DBFS (not supported on serverless)
LOAD DATA INPATH 'dbfs:/mnt/staging/clicks.csv' INTO TABLE raw.clickstream;

-- Hive variable syntax (not supported)
SELECT * FROM ${hivevar:source_table}
WHERE dt = '${hivevar:run_date}';

-- Cache table (not supported on serverless)
CACHE TABLE raw.clickstream;
CACHE TABLE silver.user_sessions;

-- Global temp view reference
INSERT INTO gold.summary
SELECT user_id, COUNT(*) as cnt
FROM global_temp.session_view
GROUP BY user_id;

-- DBFS path in SQL
SELECT * FROM csv.`dbfs:/mnt/data/orders.csv`;

-- Valid UC query — should NOT be flagged
SELECT *
FROM main.silver.events
WHERE event_date >= current_date() - 7;
