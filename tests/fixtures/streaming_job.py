"""Streaming ETL job — multiple serverless incompatibilities."""

import os
from pyspark.sql import SparkSession
from pyspark.sql.streaming import Trigger
from pyspark.sql.functions import col, from_json, schema_of_json

spark = SparkSession.builder.appName("StreamingETL").getOrCreate()
sc = spark.sparkContext

# Unsupported spark configs
spark.conf.set("spark.streaming.backpressure.enabled", "true")
spark.conf.set("spark.sql.streaming.schemaInference", "true")
spark.conf.set("spark.executor.cores", "4")

# Allowed config — should NOT be flagged
spark.conf.set("spark.sql.shuffle.partitions", "100")

# Read from DBFS mount
raw_stream = (
    spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "json")
    .load("dbfs:/mnt/kafka-landing/events/")
)

# DBFS checkpoint
checkpoint_path = "/dbfs/mnt/checkpoints/streaming_etl"

# RDD-based transformation — not supported
def parse_payload(row):
    return row["payload"].split(",")

parsed_rdd = raw_stream.rdd.map(parse_payload)

# Log4j logger
log4jLogger = sc._jvm.org.apache.log4j
LOGGER = log4jLogger.LogManager.getLogger(__name__)

# Wrong streaming trigger
query = (
    raw_stream
    .writeStream
    .trigger(Trigger.ProcessingTime("30 seconds"))
    .option("checkpointLocation", checkpoint_path)
    .format("delta")
    .start("/Volumes/main/silver/stream_output/")
)

# Also wrong trigger
query2 = (
    raw_stream
    .writeStream
    .trigger(Trigger.Once())
    .format("delta")
    .start("dbfs:/mnt/output/")
)

LOGGER.info("Streaming jobs started")
