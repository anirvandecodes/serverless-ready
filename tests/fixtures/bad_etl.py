"""Sample ETL file with serverless incompatibilities."""
import os
from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
sc = spark.sparkContext

# RDD usage - not supported
data = sc.parallelize([1, 2, 3])
result = data.rdd.map(lambda x: x * 2)
rdd_result = data.mapPartitions(lambda it: [sum(it)])

# DBFS access - not supported
df = spark.read.csv("dbfs:/mnt/raw/data.csv")
df2 = spark.read.parquet("/dbfs/mnt/processed/")

# Caching - not supported
df.cache()
df2.persist()

# Environment variables - use widgets instead
db_host = os.environ.get("DB_HOST", "localhost")
token = os.getenv("DATABRICKS_TOKEN")

# Spark config - only specific properties allowed
spark.conf.set("spark.executor.memory", "4g")
spark.conf.set("spark.driver.maxResultSize", "2g")

# Streaming trigger - only AvailableNow supported
from pyspark.sql.streaming import Trigger

query = (
    df.writeStream
    .trigger(Trigger.Once())
    .start()
)

# Allowed spark config - should NOT be flagged
spark.conf.set("spark.sql.shuffle.partitions", "200")
spark.conf.set("spark.sql.session.timeZone", "UTC")
