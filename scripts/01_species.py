import requests
import yaml
from pymongo import MongoClient

def load_config():
    with open("config.yml", "r") as f:
        return yaml.safe_load(f)

def get_mongo_collection(config, collection_name):
    client = MongoClient(config["mongodb"]["uri"])
    db = client[config["mongodb"]["database"]]
    return db[config["mongodb"]["collections"][collection_name]]

def fetch_species():
    url = "https://aves.regoch.net/aves.json"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()

def save_species(collection, species_list):
    saved = 0
    skipped = 0
    for species in species_list:
        existing = collection.find_one({"key": species.get("key")})
        if existing is None:
            collection.insert_one(species)
            saved += 1
        else:
            skipped += 1
    print(f"Saved: {saved}, Skipped (duplicates): {skipped}")

def main():
    config = load_config()
    collection = get_mongo_collection(config, "species")

    print("Fetching species from aves.regoch.net...")
    species_list = fetch_species()
    print(f"Fetched {len(species_list)} species.")

    print("Saving to MongoDB...")
    save_species(collection, species_list)
    print("Done!")

if __name__ == "__main__":
    main()