import csv
import hashlib
import os
import random
import re
from collections import Counter, defaultdict
from PIL import Image

SEED = 42
TARGET_RATIOS = {"train": 0.70, "calibration": 0.15, "test": 0.15}
VALID_CLASSES = [
    "BLACK", "BROKEN", "BROWN", "BigBroken",
    "IMMATURE", "INSECT", "MIXED", "MOLD", "PartlyBlack"
]

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATASET_ROOT = os.path.join(PROJECT_ROOT, "archive", "datasets", "DataCoffee_2022")
OUT_DIR = os.path.join(PROJECT_ROOT, "research_splits")


def compute_md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_dhash(path, hash_size=8):
    with Image.open(path) as img:
        gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
        pixels = list(gray.getdata())
    bits = 0
    for row in range(hash_size):
        row_start = row * (hash_size + 1)
        for col in range(hash_size):
            if pixels[row_start + col] > pixels[row_start + col + 1]:
                bits |= 1 << (row * hash_size + col)
    return bits


def parse_group_proxy(class_label, filename, rel_dir):
    stem = os.path.splitext(filename)[0]
    clean_stem = re.sub(r"\(\d+\)$", "", stem)

    # IMMATURE filenames lack weight token: IMMATURE_20201207_175032_001-004_116.jpg
    if class_label == "IMMATURE":
        m_imm = re.match(r"^IMMATURE_(\d{8})_(\d{6})_([^_]+)_(\d+)$", clean_stem)
        if m_imm:
            return f"IMMATURE_{m_imm.group(1)}_{m_imm.group(2)}_{m_imm.group(3)}", True, "No weight token; grouped by date+time+range"
        return f"IMMATURE_ambig_{clean_stem}", True, "Unmatched IMMATURE filename"

    # Standard pattern: Prefix_YYYYMMDD_Session_Range_Weight_...
    m_std = re.match(r"^([A-Za-z]+)_(\d{8})_(\d+)_([^_]+)_([^_]+)", clean_stem)
    if m_std:
        return f"{class_label}_{m_std.group(2)}_{m_std.group(3)}_{m_std.group(4)}_{m_std.group(5)}", False, ""

    # PartlyBlack pattern without range token: PartlyBlack_20200810_361741_4,09g_52
    m_pb = re.match(r"^([A-Za-z]+)_(\d{8})_(\d+)_([^_]+g)_", clean_stem)
    if m_pb:
        return f"{class_label}_{m_pb.group(2)}_{m_pb.group(3)}_{m_pb.group(4)}", False, ""

    # Fallback using subfolder + date if present
    m_date = re.search(r"(\d{8})", clean_stem)
    date_tok = m_date.group(1) if m_date else "nodate"
    return f"{class_label}_{date_tok}_{rel_dir.replace(os.sep, '_')}", True, "Fallback grouping (non-standard filename)"


def canonical_sort_key(rel_path):
    fn = os.path.basename(rel_path)
    has_paren = 1 if re.search(r"\(\d+\)", fn) else 0
    return (has_paren, len(rel_path), rel_path)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    all_records = []

    for cls in sorted(os.listdir(DATASET_ROOT)):
        if cls == "datasets":
            continue
        cls_dir = os.path.join(DATASET_ROOT, cls)
        if not os.path.isdir(cls_dir) or cls not in VALID_CLASSES:
            continue
        for dirpath, _, filenames in os.walk(cls_dir):
            if ".ipynb_checkpoints" in dirpath:
                continue
            for fn in sorted(filenames):
                if not fn.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                abs_path = os.path.join(dirpath, fn)
                rel_path = os.path.relpath(abs_path, PROJECT_ROOT).replace("\\", "/")
                rel_dir = os.path.relpath(dirpath, cls_dir)
                md5 = compute_md5(abs_path)
                all_records.append({
                    "abs_path": abs_path,
                    "rel_path": rel_path,
                    "rel_dir": rel_dir,
                    "filename": fn,
                    "class_label": cls,
                    "md5": md5,
                })

    # 1. Exact MD5 Deduplication
    by_md5 = defaultdict(list)
    for rec in all_records:
        by_md5[rec["md5"]].append(rec)

    canonical_records = []
    duplicate_rows = []
    for md5, group in sorted(by_md5.items()):
        group_sorted = sorted(group, key=lambda r: canonical_sort_key(r["rel_path"]))
        canon = group_sorted[0]
        group_id, is_ambig, ambig_reason = parse_group_proxy(
            canon["class_label"], canon["filename"], canon["rel_dir"]
        )
        canon["group_id"] = group_id
        canon["is_ambiguous"] = is_ambig
        canon["ambig_reason"] = ambig_reason
        canonical_records.append(canon)

        for dup in group_sorted[1:]:
            duplicate_rows.append({
                "duplicate_path": dup["rel_path"],
                "canonical_path": canon["rel_path"],
                "md5": md5,
                "class_label": dup["class_label"],
            })

    # Write duplicate_manifest.csv
    dup_csv = os.path.join(OUT_DIR, "duplicate_manifest.csv")
    with open(dup_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["duplicate_path", "canonical_path", "md5", "class_label"])
        w.writeheader()
        w.writerows(duplicate_rows)

    # 2. Perceptual Duplicate Audit (dHash <= 6)
    for rec in canonical_records:
        rec["dhash"] = compute_dhash(rec["abs_path"])

    near_dups = []
    n_canon = len(canonical_records)
    for i in range(n_canon):
        a = canonical_records[i]
        for j in range(i + 1, n_canon):
            b = canonical_records[j]
            dist = (a["dhash"] ^ b["dhash"]).bit_count()
            if dist <= 6:
                near_dups.append({
                    "image_a": a["rel_path"],
                    "image_b": b["rel_path"],
                    "class_a": a["class_label"],
                    "class_b": b["class_label"],
                    "hamming_distance": dist,
                    "same_group_proxy": a["group_id"] == b["group_id"],
                })

    near_csv = os.path.join(OUT_DIR, "suspected_near_duplicates.csv")
    with open(near_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["image_a", "image_b", "class_a", "class_b", "hamming_distance", "same_group_proxy"],
        )
        w.writeheader()
        w.writerows(near_dups)

    # 3. Group-Aware Stratified Split (70 / 15 / 15, seed=42)
    rng = random.Random(SEED)
    groups_by_id = defaultdict(list)
    for rec in canonical_records:
        groups_by_id[rec["group_id"]].append(rec)

    # Group items by primary class, shuffle deterministically, assign greedily
    class_groups = defaultdict(list)
    for gid, items in groups_by_id.items():
        cls = items[0]["class_label"]
        class_groups[cls].append((gid, items))

    split_totals = Counter()
    split_class_counts = {s: Counter() for s in TARGET_RATIOS}
    group_assignments = {}

    for cls in sorted(class_groups.keys()):
        glist = class_groups[cls]
        rng.shuffle(glist)
        # Sort largest groups first for stable packing
        glist.sort(key=lambda x: len(x[1]), reverse=True)
        cls_total = sum(len(items) for _, items in glist)

        for gid, items in glist:
            best_split = None
            best_score = float("inf")
            for sp, ratio in TARGET_RATIOS.items():
                target_cls = cls_total * ratio
                cur_cls = split_class_counts[sp][cls]
                # Penalize exceeding target, reward filling deficit
                deficit = (cur_cls + len(items) - target_cls) / max(target_cls, 1.0)
                score = abs(deficit) + (0.05 * split_totals[sp] / max(n_canon * ratio, 1.0))
                if score < best_score:
                    best_score = score
                    best_split = sp
            group_assignments[gid] = best_split
            split_totals[best_split] += len(items)
            split_class_counts[best_split][cls] += len(items)

    split_rows = {"train": [], "calibration": [], "test": []}
    for rec in canonical_records:
        sp = group_assignments[rec["group_id"]]
        split_rows[sp].append({
            "image_path": rec["rel_path"],
            "md5": rec["md5"],
            "class_label": rec["class_label"],
            "group_id": rec["group_id"],
            "split": sp,
            "seed": SEED,
        })

    for sp, rows in split_rows.items():
        out_csv = os.path.join(OUT_DIR, f"{sp}_manifest.csv")
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["image_path", "md5", "class_label", "group_id", "split", "seed"])
            w.writeheader()
            w.writerows(rows)

    # 4. Programmatic Validation Checks
    md5_sets = {sp: {r["md5"] for r in rows} for sp, rows in split_rows.items()}
    grp_sets = {sp: {r["group_id"] for r in rows} for sp, rows in split_rows.items()}
    assert not (md5_sets["train"] & md5_sets["calibration"]), "MD5 overlap train/cal!"
    assert not (md5_sets["train"] & md5_sets["test"]), "MD5 overlap train/test!"
    assert not (md5_sets["calibration"] & md5_sets["test"]), "MD5 overlap cal/test!"
    assert not (grp_sets["train"] & grp_sets["calibration"]), "Group overlap train/cal!"
    assert not (grp_sets["train"] & grp_sets["test"]), "Group overlap train/test!"
    assert not (grp_sets["calibration"] & grp_sets["test"]), "Group overlap cal/test!"
    assert sum(len(v) for v in split_rows.values()) == n_canon, "Canonical count mismatch!"
    for sp, rows in split_rows.items():
        for r in rows:
            assert r["class_label"] in VALID_CLASSES
            assert os.path.exists(os.path.join(PROJECT_ROOT, r["image_path"]))

    # 5. Write dataset_audit_report.md
    ambig_groups = sorted({r["group_id"] for r in canonical_records if r["is_ambiguous"]})
    cls_dedup_counts = Counter(r["class_label"] for r in canonical_records)

    report_lines = [
        "# Coffee Bean Defect Dataset Audit & Split Report",
        "",
        f"- **Seed**: `{SEED}`",
        f"- **Original clean `DataCoffee_2022` images** (excluding nested `datasets/` and `.ipynb_checkpoints/`): `{len(all_records)}`",
        f"- **Canonical unique MD5 images**: `{n_canon}`",
        f"- **Exact duplicates logged**: `{len(duplicate_rows)}`",
        f"- **Suspected near-duplicates (dHash <= 6)**: `{len(near_dups)}` pairs",
        "",
        "## Partition Sizes & Proportions",
        f"- **Train**: `{len(split_rows['train'])}` ({len(split_rows['train'])/n_canon*100:.1f}%), `{len(grp_sets['train'])}` groups",
        f"- **Calibration**: `{len(split_rows['calibration'])}` ({len(split_rows['calibration'])/n_canon*100:.1f}%), `{len(grp_sets['calibration'])}` groups",
        f"- **Test**: `{len(split_rows['test'])}` ({len(split_rows['test'])/n_canon*100:.1f}%), `{len(grp_sets['test'])}` groups",
        "",
        "## Per-Class Counts (Deduplicated)",
    ]
    for cls in VALID_CLASSES:
        report_lines.append(
            f"- `{cls}`: total `{cls_dedup_counts[cls]}` "
            f"(train `{split_class_counts['train'][cls]}`, "
            f"cal `{split_class_counts['calibration'][cls]}`, "
            f"test `{split_class_counts['test'][cls]}`)"
        )
    report_lines.extend([
        "",
        "## Ambiguous Grouping Cases",
        f"- `{len(ambig_groups)}` groups lacked full session+weight tokens (primarily `IMMATURE` without weight token or fallback folder grouping).",
        "",
        "## Taxonomy Mismatch",
        "- EfficientNet-B0 uses 9 classes including `MIXED` (`MIXED` folder contains `HEAVYFM_*` filenames).",
        "- YOLO11 Stage 2 (`data_yolo11_9class.yaml`) uses 9 classes including `LIGHTFM_HEAVYFM` (class 8).",
        "- No silent mapping between `MIXED` and `LIGHTFM_HEAVYFM` was performed.",
        "",
        "## Checkpoint Leakage Warning",
        "> Existing checkpoints (`yolo11_stage2_best.pt`, `efficientnet_improved_best.pth`) were trained on prior un-deduplicated splits with train/validation overlap.",
        "> Any evaluation of those checkpoints on `test_manifest.csv` is potentially contaminated by prior training exposure and must NOT be reported as independent test performance.",
    ])

    with open(os.path.join(OUT_DIR, "dataset_audit_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    print(f"ORIGINAL={len(all_records)} CANONICAL={n_canon} DUPS={len(duplicate_rows)} NEAR_DUPS={len(near_dups)}")
    print(f"SPLITS: train={len(split_rows['train'])} cal={len(split_rows['calibration'])} test={len(split_rows['test'])}")
    print(f"GROUPS: train={len(grp_sets['train'])} cal={len(grp_sets['calibration'])} test={len(grp_sets['test'])}")
    print(f"AMBIGUOUS_GROUPS={len(ambig_groups)}")
    print("VALIDATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
