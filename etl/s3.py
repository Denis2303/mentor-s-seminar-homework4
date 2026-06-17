from io import BytesIO
from minio import Minio
from config import MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY, MINIO_BUCKET


def get_client():
    return Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=False,
    )


def create_bucket(client):
    if not client.bucket_exists(MINIO_BUCKET):
        client.make_bucket(MINIO_BUCKET)


def upload_parquet(client, df, path):
    buffer = BytesIO()
    df.to_parquet(buffer, index=False)
    data = buffer.getvalue()
    client.put_object(MINIO_BUCKET, path, BytesIO(data), len(data))


def upload_csv(client, df, path):
    data = df.to_csv(index=False).encode("utf-8")
    client.put_object(MINIO_BUCKET, path, BytesIO(data), len(data))
