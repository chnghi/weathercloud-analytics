"""AWS Glue ETL Job: Gộp file nhỏ trong processed/ sang Parquet trong curated/ (ghi đè theo partition)."""

import sys
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql import functions as F
from pyspark.sql.utils import AnalysisException
from pyspark.sql.window import Window


def main() -> None:
    args = getResolvedOptions(sys.argv, ["JOB_NAME", "S3_BUCKET"])
    bucket = args["S3_BUCKET"]

    sc = SparkContext()
    glue_ctx = GlueContext(sc)
    spark = glue_ctx.spark_session
    # Chỉ ghi đè các partition có trong lô hiện tại, không xóa toàn bộ curated/
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")

    job = Job(glue_ctx)
    job.init(args["JOB_NAME"], args)

    for loai in ("thoi_tiet", "chat_luong_khong_khi"):
        duong_dan_nguon = f"s3://{bucket}/processed/{loai}/"
        duong_dan_dich = f"s3://{bucket}/curated/{loai}/"

        try:
            df = spark.read.json(duong_dan_nguon)
        except AnalysisException as err:
            if "Path does not exist" in str(err):
                print(f"Chưa có dữ liệu nguồn tại {duong_dan_nguon}, bỏ qua.")
                continue
            raise

        if df.rdd.isEmpty():
            continue

        cua_so = Window.partitionBy("id_ban_ghi").orderBy(F.col("thoi_gian_thu_thap_utc").desc())
        df_sach = (
            df.withColumn("thu_tu", F.row_number().over(cua_so))
            .filter(F.col("thu_tu") == 1)
            .drop("thu_tu")
            .withColumn("nam", F.substring("thoi_gian_utc", 1, 4))
            .withColumn("thang", F.substring("thoi_gian_utc", 6, 2))
            .withColumn("ngay", F.substring("thoi_gian_utc", 9, 2))
        )

        df_sach.coalesce(1).write.mode("overwrite").partitionBy("nguon", "nam", "thang", "ngay").parquet(duong_dan_dich)

    job.commit()


if __name__ == "__main__":
    main()
