import argparse
import json
import os
import sys
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import transforms

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from hybrid_model.hybrid_predict import get_efficientnet_b0_model
from research_phase3.train_efficientnet_phase3 import ManifestCoffeeDataset


def compute_ece(probs, labels, n_bins=10):
    confidences, preds = torch.max(probs, dim=1)
    accuracies = preds.eq(labels)
    ece = torch.zeros(1)
    bins = torch.linspace(0, 1, n_bins + 1)
    for b_low, b_high in zip(bins[:-1], bins[1:]):
        in_bin = (confidences > b_low) & (confidences <= b_high)
        prop = in_bin.float().mean()
        if prop.item() > 0:
            ece += torch.abs(accuracies[in_bin].float().mean() - confidences[in_bin].mean()) * prop
    return float(ece.item())


def main():
    parser = argparse.ArgumentParser(description="Temperature Scaling on Calibration Manifest Only")
    parser.add_argument("--manifest", type=str, default=os.path.join(PROJECT_ROOT, "research_splits", "calibration_manifest.csv"))
    parser.add_argument("--checkpoint", type=str, default=os.path.join(PROJECT_ROOT, "research_phase3", "checkpoints", "effnet_best.pth"))
    parser.add_argument("--out-json", type=str, default=os.path.join(PROJECT_ROOT, "research_phase3", "calibration_params.json"))
    args = parser.parse_args()

    device = torch.device("cpu")
    ckpt = torch.load(args.checkpoint, map_location=device)
    class_names = ckpt["class_names"]
    model = get_efficientnet_b0_model(num_classes=len(class_names))
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    eval_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    ds = ManifestCoffeeDataset(args.manifest, transform=eval_tf)
    loader = DataLoader(ds, batch_size=4, shuffle=False, num_workers=0)

    logits_list, labels_list = [], []
    with torch.inference_mode():
        for imgs, lbls in loader:
            logits_list.append(model(imgs))
            labels_list.append(lbls)
    logits = torch.cat(logits_list, dim=0)
    labels = torch.cat(labels_list, dim=0)

    nll = nn.CrossEntropyLoss()
    before_nll = float(nll(logits, labels).item())
    before_ece = compute_ece(torch.softmax(logits, dim=1), labels)

    log_temp = nn.Parameter(torch.zeros(1))
    optimizer = optim.LBFGS([log_temp], lr=0.05, max_iter=50)

    def closure():
        optimizer.zero_grad()
        loss = nll(logits / torch.exp(log_temp), labels)
        loss.backward()
        return loss

    optimizer.step(closure)
    temperature = float(torch.exp(log_temp).item())
    scaled_logits = logits / temperature
    after_nll = float(nll(scaled_logits, labels).item())
    after_ece = compute_ece(torch.softmax(scaled_logits, dim=1), labels)

    out = {
        "temperature": round(temperature, 6),
        "calibration_samples": len(ds),
        "nll_before": round(before_nll, 6),
        "nll_after": round(after_nll, 6),
        "ece_before": round(before_ece, 6),
        "ece_after": round(after_ece, 6),
        "checkpoint": args.checkpoint,
    }
    os.makedirs(os.path.dirname(args.out_json), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"[CALIBRATION] T={temperature:.4f} | NLL {before_nll:.4f}->{after_nll:.4f} | ECE {before_ece:.4f}->{after_ece:.4f}")


if __name__ == "__main__":
    main()
