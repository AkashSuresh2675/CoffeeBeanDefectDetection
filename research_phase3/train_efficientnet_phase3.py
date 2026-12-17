import argparse
import csv
import os
import random
import sys
import time
import numpy as np
from PIL import Image

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from hybrid_model.hybrid_predict import DEFAULT_CLASSES

CLASS_NAMES = list(DEFAULT_CLASSES)
CLASS_TO_IDX = {c: i for i, c in enumerate(CLASS_NAMES)}


class ManifestCoffeeDataset(Dataset):
    """Streams images from disk on demand to keep RAM usage minimal."""

    def __init__(self, manifest_csv, transform=None):
        self.samples = []
        self.transform = transform
        with open(manifest_csv, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cls = row["class_label"]
                if cls not in CLASS_TO_IDX:
                    raise ValueError(f"Unknown class_label '{cls}' in {manifest_csv}")
                abs_path = os.path.join(PROJECT_ROOT, row["image_path"])
                self.samples.append((abs_path, CLASS_TO_IDX[cls]))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        path, target = self.samples[idx]
        with Image.open(path) as img:
            rgb = img.convert("RGB")
            if self.transform is not None:
                rgb = self.transform(rgb)
        return rgb, target


def build_efficientnet_b0(num_classes=9):
    try:
        from torchvision.models import efficientnet_b0, EfficientNet_B0_Weights
        model = efficientnet_b0(weights=EfficientNet_B0_Weights.DEFAULT)
    except (ImportError, AttributeError):
        from torchvision.models import efficientnet_b0
        model = efficientnet_b0(pretrained=True)
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, num_classes)
    return model


def set_seed(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def main():
    parser = argparse.ArgumentParser(description="Phase 3 Resumable EfficientNet-B0 Training (Train Manifest Only)")
    parser.add_argument("--manifest", type=str, default=os.path.join(PROJECT_ROOT, "research_splits", "train_manifest.csv"))
    parser.add_argument("--out-dir", type=str, default=os.path.join(PROJECT_ROOT, "research_phase3"))
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--patience", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--resume", action="store_true", help="Resume from checkpoints/effnet_latest.pth")
    args = parser.parse_args()

    set_seed(args.seed)
    device = torch.device("cpu")
    ckpt_dir = os.path.join(args.out_dir, "checkpoints")
    os.makedirs(ckpt_dir, exist_ok=True)
    latest_path = os.path.join(ckpt_dir, "effnet_latest.pth")
    best_path = os.path.join(ckpt_dir, "effnet_best.pth")
    log_csv = os.path.join(args.out_dir, "training_log.csv")

    train_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomVerticalFlip(p=0.5),
        transforms.ColorJitter(brightness=0.15, contrast=0.15),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    dataset = ManifestCoffeeDataset(args.manifest, transform=train_transform)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True, num_workers=0, pin_memory=False)

    model = build_efficientnet_b0(num_classes=len(CLASS_NAMES)).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    start_epoch = 1
    best_loss = float("inf")
    patience_counter = 0

    if args.resume and os.path.exists(latest_path):
        ckpt = torch.load(latest_path, map_location=device)
        model.load_state_dict(ckpt["model_state_dict"])
        optimizer.load_state_dict(ckpt["optimizer_state_dict"])
        scheduler.load_state_dict(ckpt["scheduler_state_dict"])
        start_epoch = ckpt["epoch"] + 1
        best_loss = ckpt.get("best_loss", float("inf"))
        patience_counter = ckpt.get("patience_counter", 0)
        print(f"[RESUME] Loaded {latest_path} at epoch {ckpt['epoch']} (best_loss={best_loss:.4f})")

    if not os.path.exists(log_csv):
        with open(log_csv, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["epoch", "train_loss", "train_acc", "lr", "duration_sec", "checkpoint_path"])

    print(f"[INFO] Training samples: {len(dataset)} | Batch size: {args.batch_size} | Max epochs: {args.epochs}")
    for epoch in range(start_epoch, args.epochs + 1):
        t0 = time.time()
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * images.size(0)
            preds = torch.argmax(outputs, dim=1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)

        scheduler.step()
        epoch_loss = running_loss / max(total, 1)
        epoch_acc = correct / max(total, 1)
        cur_lr = optimizer.param_groups[0]["lr"]
        duration = time.time() - t0

        improved = epoch_loss < best_loss - 1e-4
        if improved:
            best_loss = epoch_loss
            patience_counter = 0
            torch.save({
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "class_names": CLASS_NAMES,
                "class_to_idx": CLASS_TO_IDX,
                "train_loss": epoch_loss,
                "train_acc": epoch_acc,
                "seed": args.seed,
            }, best_path)
        else:
            patience_counter += 1

        torch.save({
            "epoch": epoch,
            "model_state_dict": model.state_dict(),
            "optimizer_state_dict": optimizer.state_dict(),
            "scheduler_state_dict": scheduler.state_dict(),
            "best_loss": best_loss,
            "patience_counter": patience_counter,
            "class_names": CLASS_NAMES,
            "class_to_idx": CLASS_TO_IDX,
            "seed": args.seed,
        }, latest_path)

        with open(log_csv, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([epoch, f"{epoch_loss:.6f}", f"{epoch_acc:.6f}", f"{cur_lr:.8f}", f"{duration:.2f}", best_path if improved else latest_path])

        print(f"Epoch {epoch:02d}/{args.epochs} | loss={epoch_loss:.4f} | acc={epoch_acc:.4f} | lr={cur_lr:.6f} | time={duration:.1f}s | saved={best_path if improved else latest_path}")

        if patience_counter >= args.patience:
            print(f"[EARLY STOP] No loss improvement for {args.patience} epochs.")
            break


if __name__ == "__main__":
    main()
