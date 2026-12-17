import argparse
import csv
import json
import os


def main():
    parser = argparse.ArgumentParser(description="Uncertainty & Selective Prediction Metrics on test_predictions.csv")
    parser.add_argument("--pred-csv", type=str, default=os.path.join("research_phase3", "test_predictions.csv"))
    parser.add_argument("--out-json", type=str, default=os.path.join("research_phase3", "uncertainty_metrics.json"))
    args = parser.parse_args()

    rows = []
    with open(args.pred_csv, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append((float(r["confidence"]), int(r["correct"])))

    rows.sort(key=lambda x: x[0], reverse=True)
    n = len(rows)
    thresholds = [0.50, 0.60, 0.70, 0.80, 0.90, 0.95]
    threshold_stats = []
    for th in thresholds:
        kept = [c for conf, c in rows if conf >= th]
        cov = len(kept) / max(n, 1)
        sel_acc = (sum(kept) / len(kept)) if kept else 0.0
        threshold_stats.append({
            "threshold": th,
            "coverage": round(cov, 4),
            "abstention_rate": round(1.0 - cov, 4),
            "selective_accuracy": round(sel_acc, 4),
            "selective_risk": round(1.0 - sel_acc, 4) if kept else None,
            "accepted_count": len(kept),
        })

    # AURC (Area Under Risk-Coverage curve)
    risks = []
    correct_so_far = 0
    for i, (_, c) in enumerate(rows, start=1):
        correct_so_far += c
        risks.append(1.0 - (correct_so_far / i))
    aurc = sum(risks) / max(n, 1)

    out = {
        "total_samples": n,
        "aurc": round(aurc, 6),
        "threshold_sweep": threshold_stats,
    }
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"[UNCERTAINTY] N={n} | AURC={aurc:.4f}")


if __name__ == "__main__":
    main()
