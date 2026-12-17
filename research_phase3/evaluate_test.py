import argparse
import csv
import json
import os
import platform
import sys
import time
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from torch.utils.data import DataLoader
from torchvision import transforms

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from hybrid_model.hybrid_predict import get_efficientnet_b0_model
from research_phase3.train_efficientnet_phase3 import ManifestCoffeeDataset


def main():
    parser = argparse.ArgumentParser(description="Independent Test Evaluation on test_manifest.csv Only")
    parser.add_argument("--manifest", type=str, default=os.path.join(PROJECT_ROOT, "research_splits", "test_manifest.csv"))
    parser.add_argument("--checkpoint", type=str, default=os.path.join(PROJECT_ROOT, "research_phase3", "checkpoints", "effnet_best.pth"))
    parser.add_argument("--cal-json", type=str, default=os.path.join(PROJECT_ROOT, "research_phase3", "calibration_params.json"))
    parser.add_argument("--out-dir", type=str, default=os.path.join(PROJECT_ROOT, "research_phase3"))
    args = parser.parse_args()

    device = torch.device("cpu")
    ckpt = torch.load(args.checkpoint, map_location=device)
    class_names = ckpt["class_names"]
    model = get_efficientnet_b0_model(num_classes=len(class_names))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    temperature = 1.0
    if os.path.exists(args.cal_json):
        with open(args.cal_json, "r", encoding="utf-8") as f:
            temperature = float(json.load(f).get("temperature", 1.0))

    eval_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    ds = ManifestCoffeeDataset(args.manifest, transform=eval_tf)
    loader = DataLoader(ds, batch_size=4, shuffle=False, num_workers=0)

    y_true, y_pred, y_conf = [], [], []
    t0 = time.time()
    with torch.inference_mode():
        for imgs, lbls in loader:
            logits = model(imgs) / temperature
            probs = torch.softmax(logits, dim=1)
            confs, preds = torch.max(probs, dim=1)
            y_true.extend(lbls.tolist())
            y_pred.extend(preds.tolist())
            y_conf.extend(confs.tolist())
    elapsed = time.time() - t0

    acc = float(accuracy_score(y_true, y_pred))
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)
    per_class = classification_report(y_true, y_pred, target_names=class_names, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names)))).tolist()

    os.makedirs(args.out_dir, exist_ok=True)
    pred_csv = os.path.join(args.out_dir, "test_predictions.csv")
    with open(pred_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image_path", "true_label", "pred_label", "confidence", "correct"])
        for (img_p, _), yt, yp, cf in zip(ds.samples, y_true, y_pred, y_conf):
            w.writerow([os.path.relpath(img_p, PROJECT_ROOT), class_names[yt], class_names[yp], f"{cf:.6f}", int(yt == yp)])

    report = {
        "test_samples": len(ds),
        "temperature": temperature,
        "accuracy": round(acc, 4),
        "macro_precision": round(float(macro_p), 4),
        "macro_recall": round(float(macro_r), 4),
        "macro_f1": round(float(macro_f1), 4),
        "per_class": per_class,
        "confusion_matrix": cm,
        "class_names": class_names,
        "inference_sec": round(elapsed, 3),
        "ms_per_image": round((elapsed / max(len(ds), 1)) * 1000, 2),
        "hardware": {"processor": platform.processor(), "machine": platform.machine(), "device": str(device)},
    }
    report_path = os.path.join(args.out_dir, "test_evaluation_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"[TEST EVAL] N={len(ds)} | Acc={acc:.4f} | MacroF1={macro_f1:.4f} | Time={elapsed:.2f}s ({report['ms_per_image']} ms/img)")


if __name__ == "__main__":
    main()
