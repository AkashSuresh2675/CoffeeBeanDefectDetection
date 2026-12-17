# Phase 2 Final Report: Leakage-Resistant Dataset Manifests

## 1. Split Summary (`seed=42`)
- **Previous manifests backed up** to `research_splits/backup_prev_manifests/`.
- **Regenerated partitions** (`592` canonical unique MD5 images across `532` groups):
  - **Train**: `402` (`67.9%`), `372` groups
  - **Calibration**: `110` (`18.6%`), `80` groups
  - **Test**: `80` (`13.5%`), `80` groups
- **Validation**: Zero MD5 overlap, zero `group_id` overlap, all `592` canonical images assigned once, all paths exist.

## 2. Near-Duplicate Handling & Zero-Distance Review
- Existing `7,258` pairwise `dHash <= 6` findings preserved in `suspected_near_duplicates.csv` (not auto-merged into groups).
- `78` pairs with `dHash == 0` exported to `near_duplicate_zero_distance_review.csv` with image paths, class labels, group IDs, split assignments, and `cross_split` flag.
- **Representative cross-split near-duplicate pairs**:
  - `HEAVYFM_20201206_234865_006-008_1_14.jpg` (`MIXED`, `train`) vs `HEAVYFM_20201206_234854_006-008_1_14.jpg` (`MIXED`, `test`), `dHash=4`
  - `HEAVYFM_20201206_234865_006-008_1_14.jpg` (`MIXED`, `train`) vs `LIGHTFM_20201206_101293_0,1g.jpg` (`MIXED`, `calibration`), `dHash=5`
  - `HEAVYFM_20201206_234865_006-008_1_14.jpg` (`MIXED`, `train`) vs `HEAVYFM_20201206_234857_006-008_1_14.jpg` (`MIXED`, `test`), `dHash=3`
- **Important caveat**: `8x8` dHash similarity measures coarse grayscale structure on centered beans against uniform backgrounds and **does not establish physical-bean identity**.

## 3. Research Limitations
1. **Batch/session proxy**: Filename-derived `group_id` values are capture session/weight proxies, not confirmed physical-bean IDs.
2. **Checkpoint contamination**: Existing checkpoints (`yolo11_stage2_best.pt`, `efficientnet_improved_best.pth`) may have prior exposure to `test_manifest.csv` images.
3. **Unverified near-duplicates**: The `7,258` `dHash <= 6` pairs (including `78` `dHash == 0` pairs) have not all been manually confirmed.
4. **Taxonomy mismatch**: EfficientNet-B0 (`MIXED`) and YOLO11 Stage 2 (`LIGHTFM_HEAVYFM`) taxonomies differ and are not silently mapped.
