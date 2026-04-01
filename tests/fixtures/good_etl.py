"""Sample ETL file with no serverless issues."""
from pyspark.sql import SparkSession
import logging

spark = SparkSession.builder.getOrCreate()
logger = logging.getLogger(__name__)

# UC Volume path - OK
df = spark.read.csv("/Volumes/main/raw/landing/data.csv")

# DataFrame API - OK
result = df.filter("amount > 100").select("id", "amount")

# Allowed spark configs - OK
spark.conf.set("spark.sql.shuffle.partitions", "200")
spark.conf.set("spark.sql.session.timeZone", "UTC")

# Widget instead of env var - OK
# dbutils.widgets.get("env")

# AvailableNow trigger - OK
query = (
    df.writeStream
    .trigger(availableNow=True)
    .start("/Volumes/main/processed/output/")
)

result.write.format("delta").saveAsTable("main.silver.orders")
logger.info("ETL complete")
