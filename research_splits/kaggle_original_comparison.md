# Original Kaggle Coffee Beans Dataset vs. Project Dataset Comparison

## 1. Executive Summary

- **No new unique images exist in the original Kaggle dataset.** Both the original Kaggle dataset (`C:\CoffeeBeans_Kaggle_Original\archive (1)`) and the existing project dataset (`research_splits/full_dataset_inventory.csv`) contain **exactly 592 globally unique images** (by MD5 hash).
- **100% MD5 overlap:** All 592 unique MD5 hashes in the original Kaggle dataset are present in the project dataset, and all 592 unique MD5 hashes in the project dataset are present in the original Kaggle dataset (`0` missing from project, `0` absent from Kaggle).
- **Why the file counts differ:** The original Kaggle dataset contains **2,319 image files** (`1,160` in `DataCoffee_2022`, `948` in `train`, `211` in `valid`)—which is 592 unique images duplicated across `DataCoffee_2022` and YOLO `train`/`valid` splits (1,727 extra duplicate image files). The project's `archive/` directory contains **4,636 image entries** because the Kaggle `datasets/` folder was extracted twice: once at `archive/datasets/` (`top_*`) and once nested inside `archive/archive/datasets/` (`nested_*`).

---

## 2. File & Annotation Counts

| Metric | Original Kaggle Dataset | Project Inventory (`full_dataset_inventory.csv`) |
|---|---|---|
| Total image files | **2,319** | **4,636** |
| Globally unique images (MD5) | **592** | **592** |
| Extra duplicate image files | **1,727** | **4,044** |
| Total annotation files | **2,319** (`1,160` `.xml`, `1,159` `.txt`) | **4,304** annotated entries (`2,318` `xml`, `1,986` `txt`, `332` `none`) |
| Other files | `2` (`.cache` files) | — |

### Folder Structure Breakdown (Original Kaggle Dataset)
Root: `C:\CoffeeBeans_Kaggle_Original\archive (1)\datasets`
- `DataCoffee_2022`: **1,160** images, **1,160** `.xml` annotations
- `train`: **948** images, **948** `.txt` YOLO annotations
- `valid`: **211** images, **211** `.txt` YOLO annotations

### Folder Structure Breakdown (Project Inventory)
- `top_DataCoffee_2022`: **1,159** images
- `nested_DataCoffee_2022`: **1,159** images
- `top_yolo_train`: **948** images
- `nested_yolo_train`: **948** images
- `top_yolo_valid`: **211** images
- `nested_yolo_valid`: **211** images

---

## 3. MD5 Uniqueness & Duplicate Analysis

- **Globally unique MD5s in Kaggle:** **592**
- **Duplicate MD5 groups in Kaggle:** **592** (every single one of the 592 unique images appears more than once across the 2,319 files).
- **Globally unique MD5s with annotations in Kaggle:** **592** (100% of unique images have at least one annotation).
- **Images missing from project dataset (by MD5):** **0**
- **Images in project dataset absent from Kaggle (by MD5):** **0**

---

## 4. Class Labels & Annotations Comparison

### XML Annotations (`DataCoffee_2022`, 1,160 files, 0 empty)
Total object instances across 1,160 XML files:
- `BLACK`: 13,334
- `MOLD`: 12,122
- `BigBroken`: 11,146
- `HEAVYFM`: 9,344
- `INSECT`: 8,132
- `BROKEN`: 7,996
- `PartlyBlack`: 6,272
- `LIGHTFM`: 5,622
- `BROWN`: 5,146
- `IMMATURE`: 2,263
- `A4`: 1,160 (reference/background marker)
- `CHERRY`: 4

### YOLO `.txt` Annotations (`train` + `valid`, 1,159 files, 0 empty)
Total object instances across 1,159 YOLO `.txt` files (10 defect classes, `0`–`9`):
- `0` (`BLACK`): 13,334
- `1` (`BROKEN`): 7,996
- `2` (`BROWN`): 5,146
- `3` (`BigBroken`): 11,024
- `4` (`IMMATURE`): 2,263
- `5` (`INSECT`): 8,132
- `6` (`MOLD`): 12,122
- `7` (`PartlyBlack`): 6,272
- `8` (`LIGHTFM`): 5,622
- `9` (`HEAVYFM`): 9,344

`A4` (1,160 instances) and `CHERRY` (4 instances) are present in the XML annotations but excluded from the 10-class YOLO `.txt` labels.

---

## 5. Relationship Between Original Kaggle Dataset and Project Directories

1. The project's `archive/datasets/` (`top_*`) is a direct copy of the Kaggle `datasets/` directory (`DataCoffee_2022`, `train`, `valid`), minus 1 image in `DataCoffee_2022` (1,159 vs. 1,160; its MD5 is still present among the 592 unique MD5s).
2. The project's `archive/archive/datasets/` (`nested_*`) is a second, nested copy of the same `datasets/` directory, doubling the file count from 2,318 to 4,636.
3. **Conclusion:** The original Kaggle dataset does **not** contain more genuinely unique labelled images than the existing **592**.

---

## 6. Generated Artifacts

- `research_splits/kaggle_original_inventory.csv`: Full per-file MD5 inventory of all 2,319 images in `C:\CoffeeBeans_Kaggle_Original\archive (1)`.
- `research_splits/kaggle_original_comparison.md`: This comparison report.
