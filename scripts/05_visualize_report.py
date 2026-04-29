import pandas as pd
import matplotlib.pyplot as plt
import os

def main():
    report_file = "report.csv"
    
    if not os.path.exists(report_file):
        print("Nema report.csv datoteke! Prvo pokreni 04_generate_report.py")
        return

    df = pd.read_csv(report_file)
    
    if df.empty:
        print("Izvješće je prazno!")
        return

    print("Generiram vizualizaciju...")

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("Bird Classification Report", fontsize=16, fontweight="bold")

    # Graf 1 — broj klasifikacija po vrsti
    axes[0].barh(df["scientific_name"], df["num_classifications"], color="steelblue")
    axes[0].set_xlabel("Broj klasifikacija")
    axes[0].set_title("Klasifikacije po vrsti")
    axes[0].invert_yaxis()

    # Graf 2 — prosječna pouzdanost po vrsti
    axes[1].barh(df["scientific_name"], df["avg_confidence"], color="seagreen")
    axes[1].set_xlabel("Prosječna pouzdanost")
    axes[1].set_title("Pouzdanost klasifikacije")
    axes[1].set_xlim(0, 1)
    axes[1].invert_yaxis()

    plt.tight_layout()
    output_file = "report_visualization.png"
    plt.savefig(output_file, dpi=150, bbox_inches="tight")
    print(f"Vizualizacija spremljena: {output_file}")
    plt.show()

if __name__ == "__main__":
    main()