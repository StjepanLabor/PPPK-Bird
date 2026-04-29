configfile: "config.yml"

SPECIES_FILTER = config.get("species_filter", None)

rule all:
    input:
        "report.csv"

rule fetch_species:
    output:
        touch(".done_species")
    script:
        "scripts/01_species.py"

rule kafka_observations:
    input:
        ".done_species"
    output:
        touch(".done_kafka")
    script:
        "scripts/02_kafka_observations.py"

rule upload_audio:
    input:
        ".done_species"
    output:
        touch(".done_upload")
    script:
        "scripts/03_upload_audio.py"

rule classify_audio:
    input:
        ".done_upload"
    output:
        touch(".done_classify")
    script:
        "scripts/03_classify_audio.py"

rule generate_report:
    input:
        ".done_classify",
        ".done_kafka"
    output:
        "report.csv"
    script:
        "scripts/04_generate_report.py"