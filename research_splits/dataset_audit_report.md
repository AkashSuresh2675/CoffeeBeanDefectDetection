# Coffee Bean Defect Dataset Audit & Split Report (Regenerated)

- **Seed**: `42`
- **Original clean `DataCoffee_2022` images** (excluding nested `datasets/` and `.ipynb_checkpoints/`): `1,159`
- **Canonical unique MD5 images**: `592`
- **Exact duplicates logged**: `567` (`duplicate_manifest.csv`)
- **Suspected near-duplicates (dHash <= 6)**: `7,258` pairs (`suspected_near_duplicates.csv`)
- **Zero-distance dHash (`d=0`) review**: `78` pairs (`near_duplicate_zero_distance_review.csv`)

## Partition Sizes & Proportions
- **Train**: `402` (`67.9%`), `372` groups
- **Calibration**: `110` (`18.6%`), `80` groups
- **Test**: `80` (`13.5%`), `80` groups

## Grouping & Validation Rules
- Groups derived from filename metadata (`Class_YYYYMMDD_Session_Range_Weight`); `IMMATURE` grouped by `date+time+range` (`35` ambiguous groups).
- Zero MD5 overlap, zero `group_id` overlap, all `592` canonical images assigned once, all paths verified on disk.

## Taxonomy Mismatch
- EfficientNet-B0 uses 9 classes including `MIXED`; YOLO11 Stage 2 (`data_yolo11_9class.yaml`) uses `LIGHTFM_HEAVYFM` (class 8). No silent mapping applied.

## Checkpoint Leakage Warning
> Existing checkpoints (`yolo11_stage2_best.pt`, `efficientnet_improved_best.pth`) were trained on prior un-deduplicated splits with train/validation overlap.
> Any evaluation on `test_manifest.csv` is potentially contaminated by prior training exposure.
