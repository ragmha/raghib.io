"""Asks one question of the raw file and of the cleaned table, and keeps every
row it can't use. Needs Java 17 or 21 and: pip install pyspark==3.5.5

  python3 make_orders.py && python3 ready.py
"""
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.master("local[2]").appName("ready").config("spark.ui.enabled", "false").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
raw = spark.read.option("header", True).csv("orders_raw.csv")

in_november = F.col("order_date").like("2026-11-%")
before = raw.where(in_november).agg(F.sum(F.col("amount").cast("double"))).first()[0]

typed = raw.dropDuplicates(["order_id"]).select(
    "order_id",
    F.when(F.trim("customer_id") != "", F.col("customer_id")).alias("customer_id"),
    F.coalesce(F.to_date("order_date", "yyyy-MM-dd"), F.to_date("order_date", "dd/MM/yyyy")).alias("order_date"),
    F.when(F.col("unit") == "EUR", F.col("amount").cast("decimal(12,2)"))
     .when(F.col("unit") == "EUR_CENTS", (F.col("amount").cast("decimal(12,2)") / 100).cast("decimal(12,2)")).alias("amount_eur"),
)
# A missing customer doesn't change revenue, so those rows stay and are flagged.
usable = F.col("order_date").isNotNull() & F.col("amount_eur").isNotNull()
clean = typed.where(usable).withColumn("customer_known", F.col("customer_id").isNotNull())
quarantine = typed.where(~usable)
after = clean.where("order_date BETWEEN '2026-11-01' AND '2026-11-30'").agg(F.sum("amount_eur")).first()[0]

print(f"Raw rows                 {raw.count():>14,}")
print(f"November revenue, raw    {before:>14,.2f}")
print(f"Duplicates removed       {raw.count() - typed.count():>14,}")
print(f"Quarantined              {quarantine.count():>14,}")
print(f"Customer unknown         {clean.where(~F.col('customer_known')).count():>14,}")
print(f"November revenue, clean  {after:>14,.2f}")

assert clean.groupBy("order_id").count().where("count > 1").isEmpty(), "order_id repeats"
unknown = clean.where(~F.col("customer_known")).count() / clean.count()
assert unknown < 0.02, f"customer unknown on {unknown:.1%} of rows"
print("Gate passed: order_id is unique, unknown customers are under 2%")
