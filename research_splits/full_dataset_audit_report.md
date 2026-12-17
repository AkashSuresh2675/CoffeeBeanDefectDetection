# Full Dataset Audit Report (`archive/datasets/`)

## 1. Complete Inventory Summary
- **Total images scanned** (excluding `.ipynb_checkpoints/`): **`4,636`**
- **Global unique MD5 images**: **`592`**
- **Images by source directory**:
  - `top_DataCoffee_2022`: `1,159`
  - `nested_DataCoffee_2022` (`DataCoffee_2022/datasets/DataCoffee_2022`): `1,159`
  - `top_yolo_train` (`archive/datasets/train`): `948`
  - `top_yolo_valid` (`archive/datasets/valid`): `211`
  - `nested_yolo_train` (`DataCoffee_2022/datasets/train`): `948`
  - `nested_yolo_valid` (`DataCoffee_2022/datasets/valid`): `211`
- **Images by class** (across all `4,636` files):
  - `BLACK`: `208`, `BROKEN`: `212`, `BROWN`: `196`, `BigBroken`: `248`, `IMMATURE`: `66`, `INSECT`: `220`, `MIXED`: `628`, `MOLD`: `284`, `PartlyBlack`: `256`, `YOLO_MULTI_BOX`: `2,318`.

## 2. How ~4,000 / 3,479 / 1,159 / 592 Counts Relate
1. **`4,636` total (~4,000+ collection)**: `4` copies of the same `1,159`-image set (`top_DataCoffee_2022` + `nested_DataCoffee_2022` + `top_yolo` + `nested_yolo`).
2. **`3,479` inside `DataCoffee_2022/`**: `1,159` top-level + `2,319` nested `datasets/` + `1` `.ipynb_checkpoints` file.
3. **`1,159` clean `DataCoffee_2022`**: `592` unique images plus `567` `*(1).jpg` exact MD5 duplicates.
4. **`592` unique MD5 images**: True global unique image count across the entire repository.

## 3. Nested `DataCoffee_2022/datasets/` Comparison
- **Unique MD5s in top-level**: `592`
- **Unique MD5s in nested `datasets/`**: `592`
- **Genuinely additional images in nested `datasets/`**: **`0`** (`ONLY_IN_NESTED = 0`).
- **Conclusion**: `DataCoffee_2022/datasets/` is an **exact mirror/copy** of the top-level `DataCoffee_2022`, `train`, and `valid` directories, not a larger or newer dataset version.
- **Different filenames, identical content**: `559` MD5 groups have multiple filenames (e.g., `foo.jpg` and `foo(1).jpg`).

## 4. Label Consistency
- **Folder label conflicts for identical MD5s**: `0` (`LABEL_CONFLICT_GROUPS = 0`).
- **Taxonomy distinction preserved**: EfficientNet uses `MIXED` (containing `HEAVYFM_*` files); YOLO Stage 2 (`data_yolo11_9class.yaml`) uses `LIGHTFM_HEAVYFM` (class 8). No silent label merging performed.

## 5. Recommendation
- **Genuinely usable unique labelled images for research**: **`592` unique images** (all already captured in `research_splits/train_manifest.csv`, `calibration_manifest.csv`, and `test_manifest.csv`).
- **Master inventory**: [full_dataset_inventory.csv](file:///c:/Users/SURESH%20BABU/OneDrive/Desktop/CoffeebeanDefect/research_splits/full_dataset_inventory.csv).
