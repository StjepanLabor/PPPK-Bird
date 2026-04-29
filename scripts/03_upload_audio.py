import os
import yaml
import uuid
from datetime import datetime
from minio import Minio
from pymongo import MongoClient

def load_config():
    with open("config.yml", "r") as f:
        return yaml.safe_load(f)

def get_mongo_collection(config, collection_name):
    client = MongoClient(config["mongodb"]["uri"])
    db = client[config["mongodb"]["database"]]
    return db[config["mongodb"]["collections"][collection_name]]

def get_minio_client(config):
    return Minio(
        config["minio"]["endpoint"],
        access_key=config["minio"]["access_key"],
        secret_key=config["minio"]["secret_key"],
        secure=config["minio"]["secure"]
    )

def ensure_bucket(minio_client, bucket_name):
    if not minio_client.bucket_exists(bucket_name):
        minio_client.make_bucket(bucket_name)
        print(f"Bucket '{bucket_name}' kreiran.")
    else:
        print(f"Bucket '{bucket_name}' već postoji.")

def upload_audio_files(audio_dir, minio_client, bucket_name, collection, latitude=45.8150, longitude=15.9819):
    files = [f for f in os.listdir(audio_dir) if f.endswith(".mp3") or f.endswith(".wav")]
    
    if not files:
        print("Nema audio datoteka u folderu!")
        return []

    uploaded = []
    for filename in files:
        filepath = os.path.join(audio_dir, filename)
        file_id = str(uuid.uuid4())
        object_name = f"{file_id}_{filename}"

        # Upload u MinIO
        minio_client.fput_object(bucket_name, object_name, filepath)
        print(f"Uploadano: {filename} -> {object_name}")

        # Spremi metapodatke u MongoDB
        doc = {
            "file_id": file_id,
            "filename": filename,
            "object_name": object_name,
            "bucket": bucket_name,
            "latitude": latitude,
            "longitude": longitude,
            "uploaded_at": datetime.utcnow(),
            "classified": False
        }
        collection.insert_one(doc)
        uploaded.append(doc)
        print(f"Metapodaci spremljeni u MongoDB za: {filename}")

    return uploaded

def main():
    config = load_config()
    minio_client = get_minio_client(config)
    collection = get_mongo_collection(config, "audio_files")
    
    bucket_name = config["minio"]["buckets"]["audio"]
    audio_dir = "audio"

    print("Provjera MinIO bucketa...")
    ensure_bucket(minio_client, bucket_name)

    print("Upload audio datoteka...")
    uploaded = upload_audio_files(audio_dir, minio_client, bucket_name, collection)
    print(f"\nUkupno uploadano: {len(uploaded)} datoteka.")

if __name__ == "__main__":
    main()