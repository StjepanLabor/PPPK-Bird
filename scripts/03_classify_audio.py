import yaml
import json
import requests
from datetime import datetime, UTC
from pymongo import MongoClient
from minio import Minio

def load_config():
    with open("config.yml", "r") as f:
        return yaml.safe_load(f)

def get_mongo_db(config):
    client = MongoClient(config["mongodb"]["uri"])
    return client[config["mongodb"]["database"]]

def get_minio_client(config):
    return Minio(
        config["minio"]["endpoint"],
        access_key=config["minio"]["access_key"],
        secret_key=config["minio"]["secret_key"],
        secure=config["minio"]["secure"]
    )

def classify_audio(filepath):
    url = "https://aves.regoch.net/api/classify"
    with open(filepath, "rb") as f:
        response = requests.post(url, files={"file": f})
    response.raise_for_status()
    return response.json()

def ensure_bucket(minio_client, bucket_name):
    if not minio_client.bucket_exists(bucket_name):
        minio_client.make_bucket(bucket_name)

def main():
    config = load_config()
    db = get_mongo_db(config)
    minio_client = get_minio_client(config)

    audio_collection = db[config["mongodb"]["collections"]["audio_files"]]
    classifications_collection = db[config["mongodb"]["collections"]["classifications"]]
    logs_bucket = config["minio"]["buckets"]["logs"]

    ensure_bucket(minio_client, logs_bucket)

    # Dohvati sve audio datoteke koje još nisu klasificirane
    pending = list(audio_collection.find({"classified": False}))
    print(f"Pronađeno {len(pending)} datoteka za klasifikaciju.")

    for audio_doc in pending:
        filename = audio_doc["filename"]
        file_id = audio_doc["file_id"]
        print(f"\nKlasificiram: {filename}")

        try:
            # Preuzmi datoteku iz MinIO
            tmp_path = f"tmp_{filename}"
            minio_client.fget_object(
                audio_doc["bucket"],
                audio_doc["object_name"],
                tmp_path
            )

            # Pošalji na classify API
            result = classify_audio(tmp_path)
            print(f"Rezultat klasifikacije: {result}")

            # Spremi log u MinIO
            log_data = {
                "file_id": file_id,
                "filename": filename,
                "timestamp": datetime.now(UTC).isoformat(),
                "result": result
            }
            log_filename = f"log_{file_id}.json"
            with open(log_filename, "w") as f:
                json.dump(log_data, f)
            minio_client.fput_object(logs_bucket, log_filename, log_filename)

            # Spremi klasifikaciju u MongoDB
            for detection in result.get("results", []):
                classifications_collection.insert_one({
                    "file_id": file_id,
                    "filename": filename,
                    "scientific_name": detection.get("scientific_name"),
                    "common_name": detection.get("common_name"),
                    "confidence": detection.get("confidence"),
                    "start_time": detection.get("start_time"),
                    "end_time": detection.get("end_time"),
                    "label": detection.get("label"),
                    "latitude": audio_doc.get("latitude"),
                    "longitude": audio_doc.get("longitude"),
                    "classified_at": datetime.now(UTC)
                })
            

            # Označi kao klasificirano
            audio_collection.update_one(
                {"file_id": file_id},
                {"$set": {"classified": True}}
            )
            print(f"Klasifikacija spremljena za: {filename}")

        except Exception as e:
            print(f"Greška pri klasifikaciji {filename}: {e}")

        finally:
            import os
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            if os.path.exists(log_filename):
                os.remove(log_filename)

    print("\nKlasifikacija završena!")

if __name__ == "__main__":
    main()