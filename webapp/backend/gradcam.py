import base64
import threading
import cv2
import numpy as np
import torch
from PIL import Image


class EfficientNetGradCAM:
    """
    Lightweight Grad-CAM generator for torchvision EfficientNet-B0 checkpoints.
    Uses the existing loaded model in eval mode without altering weights or pipeline behavior.
    """

    def __init__(self, model, transform, class_names, device):
        self.model = model
        self.transform = transform
        self.class_names = list(class_names)
        self.device = device
        self.target_layer_name = "features[-1]"
        self.target_layer = self.model.features[-1]
        self._lock = threading.Lock()

    @staticmethod
    def _encode_png_base64(image_bgr):
        ok, buf = cv2.imencode(".png", image_bgr)
        if not ok:
            raise RuntimeError("Failed to encode image as PNG.")
        b64 = base64.b64encode(buf.tobytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"

    def generate(self, crop_bgr, target_class=None, alpha=0.45):
        """
        Generates a Grad-CAM heatmap overlaid on the original detected bean crop.

        Args:
            crop_bgr (np.ndarray): Original detected bean crop in BGR format.
            target_class (str | None): Optional class name to explain; defaults to top predicted class.
            alpha (float): Heatmap blend weight in [0, 1].

        Returns:
            dict: Predicted class, confidence, target class, layer name, and base64 crop/overlay images.
        """
        if crop_bgr is None or crop_bgr.size == 0 or crop_bgr.shape[0] < 3 or crop_bgr.shape[1] < 3:
            raise ValueError("Detected bean crop is empty or too small for Grad-CAM.")

        crop_h, crop_w = crop_bgr.shape[:2]
        crop_rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
        pil_crop = Image.fromarray(crop_rgb)
        input_tensor = self.transform(pil_crop).unsqueeze(0).to(self.device)
        input_tensor.requires_grad_(True)

        captured_activations = {}
        captured_gradients = {}

        def save_grad(grad):
            captured_gradients["value"] = grad.detach()

        def forward_hook(_module, _inputs, output):
            captured_activations["value"] = output.detach()
            if output.requires_grad:
                output.register_hook(save_grad)

        with self._lock:
            was_training = self.model.training
            self.model.eval()
            handle = self.target_layer.register_forward_hook(forward_hook)
            try:
                self.model.zero_grad(set_to_none=True)
                with torch.enable_grad():
                    logits = self.model(input_tensor)
                    probs = torch.softmax(logits, dim=1)
                    pred_idx = int(torch.argmax(probs, dim=1).item())
                    pred_conf = float(probs[0, pred_idx].item())

                    target_idx = pred_idx
                    if target_class and target_class in self.class_names:
                        target_idx = self.class_names.index(target_class)

                    target_score = logits[0, target_idx]
                    target_score.backward()
            finally:
                handle.remove()
                if was_training:
                    self.model.train()

        activations = captured_activations.get("value")
        gradients = captured_gradients.get("value")
        if activations is None or gradients is None:
            raise RuntimeError("Grad-CAM failed to capture target layer activations or gradients.")

        # Global average pooling of gradients over spatial dimensions -> channel importance weights
        weights = gradients.mean(dim=(2, 3), keepdim=True)
        cam = torch.relu((weights * activations).sum(dim=1)).squeeze(0)
        cam_np = cam.cpu().numpy().astype(np.float32)

        cam_min = float(cam_np.min())
        cam_np = cam_np - cam_min
        cam_max = float(cam_np.max())
        if cam_max > 1e-8:
            cam_np = cam_np / cam_max
        else:
            cam_np = np.zeros_like(cam_np, dtype=np.float32)

        cam_resized = cv2.resize(cam_np, (crop_w, crop_h), interpolation=cv2.INTER_CUBIC)
        cam_resized = np.clip(cam_resized, 0.0, 1.0)
        heatmap_uint8 = np.uint8(255 * cam_resized)
        heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)

        overlay_bgr = cv2.addWeighted(crop_bgr, 1.0 - alpha, heatmap_bgr, alpha, 0)

        predicted_class = (
            self.class_names[pred_idx]
            if pred_idx < len(self.class_names)
            else f"Class_{pred_idx}"
        )
        explained_class = (
            self.class_names[target_idx]
            if target_idx < len(self.class_names)
            else predicted_class
        )

        return {
            "predicted_class": predicted_class,
            "target_class": explained_class,
            "confidence": round(pred_conf, 4),
            "confidence_percent": f"{round(pred_conf * 100, 1)}%",
            "target_layer": self.target_layer_name,
            "crop_width": int(crop_w),
            "crop_height": int(crop_h),
            "crop_image": self._encode_png_base64(crop_bgr),
            "gradcam_overlay": self._encode_png_base64(overlay_bgr),
        }
