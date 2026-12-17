# Phase 2 Manifest Audit & Review Report

## 1. Near-Duplicate Reconciliation
- **`suspected_near_duplicates.csv` count**: `7,258` rows, representing **pairwise** image comparisons (`image_a, image_b`) with `8x8` dHash Hamming distance `<= 6` (not groups or filtered results).
- **Distance breakdown**: `d=0`: `78`, `d=1`: `268`, `d=2`: `613`, `d=3`: `957`, `d=4`: `1,310`, `d=5`: `1,777`, `d=6`: `2,255`.
- **Cross-split & cross-class**:
  - `2,628` pairs fall in the same split; `4,630` pairs cross `train`/`calibration`/`test` partitions.
  - `3,670` pairs (`50.6%`) are **cross-class** (e.g., `BLACK` vs `PartlyBlack` or `BROWN`), showing `8x8` dHash at `<= 6` is coarse on centered single beans against uniform backgrounds.
  - `78` pairs have `dHash == 0` (visually identical thumbnails despite different MD5s) and should be reviewed manually before any removal.
- *Note on `409` vs `7,258`*: `409` was an earlier transient log line; the persisted `suspected_near_duplicates.csv` and `dataset_audit_report.md` both record `7,258` pairs.

## 2. Grouping Audit
- **Total**: `592` canonical images assigned to `532` groups.
- **Group size distribution**: `530` singleton groups (size `1`) and `2` large groups (size `31` each).
- **Ambiguous groups (`35`)**:
  - `IMMATURE` (`33` images) lacks a weight token in filenames (`IMMATURE_YYYYMMDD_HHMMSS_001-004_116.jpg`), so `parse_group_proxy` grouped by `date+time+range`.
  - `2` fallback groups lacked standard `Class_YYYYMMDD_Session_Range_Weight` tokens and used subfolder+date fallback.
- **Reliability**: Most non-`IMMATURE` images have unique `HHMMSS` timestamps, creating `530` singleton groups. Fallback grouping without weight tokens can separate related captures if timestamps differ by 1 second, or combine unrelated captures if timestamps collide.

## 3. Split Quality & Per-Class Proportions
Actual partition sizes (`592` total):
- **Train**: `256` (`43.2%`)
- **Calibration**: `168` (`28.4%`)
- **Test**: `168` (`28.4%`)

Per-class breakdown (`total | train | cal | test`):
- `BLACK`: `52` | `22 (42.3%)` | `15 (28.8%)` | `15 (28.8%)`
- `BROKEN`: `53` | `23 (43.4%)` | `15 (28.3%)` | `15 (28.3%)`
- `BROWN`: `48` | `20 (41.7%)` | `14 (29.2%)` | `14 (29.2%)`
- `BigBroken`: `62` | `26 (41.9%)` | `18 (29.0%)` | `18 (29.0%)`
- `IMMATURE`: `33` | `15 (45.5%)` | `9 (27.3%)` | `9 (27.3%)`
- `INSECT`: `55` | `25 (45.5%)` | `15 (27.3%)` | `15 (27.3%)`
- `MIXED`: `154` | `66 (42.9%)` | `44 (28.6%)` | `44 (28.6%)`
- `MOLD`: `71` | `31 (43.7%)` | `20 (28.2%)` | `20 (28.2%)`
- `PartlyBlack`: `64` | `28 (43.8%)` | `18 (28.1%)` | `18 (28.1%)`

- **Why `256 / 168 / 168` occurred**: The greedy assignment in `prepare_splits.py` scored splits by `abs((cur_cls + len(items) - target_cls) / target_cls)`. Starting from `0`, `calibration` and `test` (`0.15` targets) had smaller absolute deficits than `train` (`0.70`), causing `calibration` and `test` to absorb ~`28.4%` each.
- **Alternative grouped split**: An in-memory simulation slicing shuffled per-class groups at `70% / 15% / 15%` yields `train=402 (67.9%)`, `calibration=110 (18.6%)`, `test=80 (13.5%)` with zero group leakage.

## 4. Dataset & Checkpoint Compatibility
- **EfficientNet-B0**: `efficientnet_improved_best.pth` `class_names` (`BLACK`, `BROKEN`, `BROWN`, `BigBroken`, `IMMATURE`, `INSECT`, `MIXED`, `MOLD`, `PartlyBlack`) match the 9 `DataCoffee_2022` folder labels exactly.
- **YOLO11 Stage 2**: `data_yolo11_9class.yaml` class `8` is `LIGHTFM_HEAVYFM`, whereas EfficientNet class `6` is `MIXED` (with `HEAVYFM_*` filenames).
- **Metric comparability**:
  - EfficientNet-B0 classification metrics (accuracy, macro/per-class P/R/F1, confusion matrix) can be computed on `test_manifest.csv` **only as potentially contaminated baseline numbers** (prior checkpoint exposure).
  - YOLO11 detection metrics (mAP@50, mAP@50-95) cannot be directly compared class-for-class against EfficientNet `MIXED` without resolving `LIGHTFM_HEAVYFM`.

## 5. Recommendation
- **Regenerate** the split manifests before Phase 3 using proportional grouped slicing (`~68% / 19% / 13%` instead of `43% / 28% / 28%`) so `train` holds ~`70%` while preserving zero MD5 and zero group leakage.
- Keep `suspected_near_duplicates.csv` for manual inspection of the `78` `dHash == 0` pairs; do not auto-remove all `7,258` pairs.
