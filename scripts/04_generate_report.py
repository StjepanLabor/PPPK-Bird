import yaml
import pandas as pd
from pymongo import MongoClient
from thefuzz import fuzz

def load_config():
    with open("config.yml", "r") as f:
        return yaml.safe_load(f)

def get_mongo_db(config):
    client = MongoClient(config["mongodb"]["uri"])
    return client[config["mongodb"]["database"]]

def fuzzy_filter(df, species_filter, threshold=70):
    if not species_filter:
        return df
    mask = df.apply(
        lambda row: fuzz.partial_ratio(
            species_filter.lower(), str(row.get("scientific_name", "")).lower()
        ) >= threshold or fuzz.partial_ratio(
            species_filter.lower(), str(row.get("common_name", "")).lower()
        ) >= threshold,
        axis=1
    )
    return df[mask]

def main(species_filter=None):
    config = load_config()
    db = get_mongo_db(config)

    print("Dohvaćam klasifikacije iz MongoDB...")
    classifications = list(db["classifications"].find({}))

    if not classifications:
        print("Nema klasifikacija u bazi!")
        return

    df = pd.DataFrame(classifications)

    df = df.drop(columns=["_id"], errors="ignore")
    df = df.dropna(subset=["scientific_name"])
    df["scientific_name"] = df["scientific_name"].str.strip()
    df["common_name"] = df["common_name"].str.strip() if "common_name" in df.columns else ""
    df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce")

    if species_filter:
        print(f"Primjenjujem fuzzy filter: '{species_filter}'")
        df = fuzzy_filter(df, species_filter)
        print(f"Nakon filtera: {len(df)} rezultata")

    if df.empty:
        print("Nema rezultata nakon filtera!")
        return

    report = df.groupby("scientific_name").agg(
        common_name=("common_name", "first"),
        num_classifications=("scientific_name", "count"),
        avg_confidence=("confidence", "mean"),
        latitude=("latitude", "first"),
        longitude=("longitude", "first")
    ).reset_index()

    report["avg_confidence"] = report["avg_confidence"].round(4)
    report = report.sort_values("num_classifications", ascending=False)

    output_file = "report.csv"
    report.to_csv(output_file, index=False)
    print(f"\nIzvješće spremljeno: {output_file}")
    print(report.to_string(index=False))

if __name__ == "__main__":
    import sys
    species_filter = sys.argv[1] if len(sys.argv) > 1 else None
    main(species_filter)