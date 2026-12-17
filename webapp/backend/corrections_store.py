import json
import os
import threading
import uuid
from datetime import datetime, timezone


class CorrectionStore:
    """
    Persists human feedback and manual defect class corrections in a separate JSON store
    so original AI predictions remain unaltered and unverified user feedback is clearly marked.
    """

    def __init__(self, storage_path):
        self.storage_path = os.path.abspath(storage_path)
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        if not os.path.exists(self.storage_path):
            self._write_all([])

    def _read_all(self):
        if not os.path.exists(self.storage_path):
            return []
        with open(self.storage_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []

    def _write_all(self, records):
        tmp_path = f"{self.storage_path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, self.storage_path)

    def list_corrections(self, sample_name=None, image_url=None):
        with self._lock:
            records = self._read_all()

        if sample_name:
            records = [r for r in records if r.get("sample_name") == sample_name]
        if image_url:
            records = [r for r in records if r.get("image_url") == image_url]

        return list(reversed(records))

    def add_correction(
        self,
        original_predicted_class,
        corrected_class,
        confidence_score,
        allowed_classes,
        sample_name="Unknown",
        image_url="",
        bean_id=None,
        bbox=None,
        yolo_confidence=None,
        is_uncertain=False,
        notes="",
    ):
        if corrected_class not in allowed_classes:
            raise ValueError(
                f"Invalid corrected_class '{corrected_class}'. Must be one of: {', '.join(allowed_classes)}"
            )

        orig_clean = str(original_predicted_class or "").strip()
        if not orig_clean:
            raise ValueError("original_predicted_class is required.")

        is_changed = corrected_class != orig_clean
        review_status = (
            "Corrected (Pending Expert Validation)"
            if is_changed
            else "Reviewed (Pending Expert Validation)"
        )

        record = {
            "correction_id": uuid.uuid4().hex[:12],
            "sample_name": str(sample_name or "Unknown"),
            "image_url": str(image_url or ""),
            "bean_id": int(bean_id) if bean_id is not None else None,
            "bbox": [float(v) for v in bbox] if isinstance(bbox, list) and len(bbox) == 4 else None,
            "original_predicted_class": orig_clean,
            "corrected_class": corrected_class,
            "confidence_score": round(float(confidence_score), 4),
            "yolo_confidence": round(float(yolo_confidence), 4) if yolo_confidence is not None else None,
            "is_uncertain": bool(is_uncertain),
            "review_status": review_status,
            "verified_ground_truth": False,
            "notes": str(notes or "").strip(),
            "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        }

        with self._lock:
            records = self._read_all()
            records.append(record)
            self._write_all(records)

        return record
