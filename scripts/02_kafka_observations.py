import yaml
import json
from datetime import datetime, UTC
from kafka import KafkaConsumer
from pymongo import MongoClient

def load_config():
    with open("config.yml", "r") as f:
        return yaml.safe_load(f)

def get_mongo_collection(config, collection_name):
    client = MongoClient(config["mongodb"]["uri"])
    db = client[config["mongodb"]["database"]]
    return db[config["mongodb"]["collections"][collection_name]]

def consume_observations(config, collection):
    consumer = KafkaConsumer(
        config["kafka"]["topic"],
        bootstrap_servers=config["kafka"]["bootstrap_servers"],
        group_id=config["kafka"]["group_id"],
        auto_offset_reset="earliest",
        consumer_timeout_ms=10000,
        value_deserializer=lambda m: json.loads(m.decode("utf-8"))
    )

    print(f"Čitam poruke s Kafka topica: {config['kafka']['topic']}")
    saved = 0

    for message in consumer:
        observation = message.value
        print(f"Primljena poruka: {observation}")

        observation["received_at"] = datetime.now(UTC)
        collection.insert_one(observation)
        saved += 1
        print(f"Spremljeno opažanje #{saved}")

    consumer.close()
    print(f"\nUkupno spremljeno opažanja: {saved}")

def main():
    config = load_config()
    collection = get_mongo_collection(config, "observations")

    print("Spajanje na Kafka broker...")
    consume_observations(config, collection)
    print("Gotovo!")

if __name__ == "__main__":
    main()