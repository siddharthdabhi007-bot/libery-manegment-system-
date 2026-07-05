"""QR / Barcode scanner for Library Management System.
Works with webcam or QR image file. QR text can be:
1) plain ISBN / Book ID
2) JSON: {"isbn":"978...", "title":"...", "author":"...", "category":"...", "price":250, "qty":5}
3) pipe format: ISBN|Title|Author|Category|Qty|Price
"""
import json
from tkinter import filedialog, messagebox

try:
    import cv2
    CV2_OK = True
except Exception:
    CV2_OK = False

try:
    from pyzbar import pyzbar
    PYZBAR_OK = True
except Exception:
    pyzbar = None
    PYZBAR_OK = False


def parse_qr_text(text: str) -> dict:
    text = (text or "").strip()
    if not text:
        return {}

    # JSON QR
    if text.startswith("{") and text.endswith("}"):
        try:
            data = json.loads(text)
            return {
                "isbn": str(data.get("isbn") or data.get("book_id") or data.get("id") or ""),
                "title": str(data.get("title") or ""),
                "author": str(data.get("author") or ""),
                "category": str(data.get("category") or data.get("cat") or ""),
                "quantity": str(data.get("quantity") or data.get("qty") or "1"),
                "price": str(data.get("price") or "0"),
                "raw": text,
            }
        except Exception:
            pass

    # Pipe format: ISBN|Title|Author|Category|Qty|Price
    if "|" in text:
        parts = [p.strip() for p in text.split("|")]
        while len(parts) < 6:
            parts.append("")
        return {
            "isbn": parts[0],
            "title": parts[1],
            "author": parts[2],
            "category": parts[3],
            "quantity": parts[4] or "1",
            "price": parts[5] or "0",
            "raw": text,
        }

    # Plain QR text. Use as ISBN / ID.
    return {"isbn": text, "title": "", "author": "", "category": "", "quantity": "1", "price": "0", "raw": text}


class QRScanner:
    @staticmethod
    def _decode_frame(frame):
        if PYZBAR_OK:
            found = pyzbar.decode(frame) # type: ignore
            if found:
                return found[0].data.decode("utf-8", errors="ignore")
        if CV2_OK:
            detector = cv2.QRCodeDetector() # type: ignore
            data, _, _ = detector.detectAndDecode(frame)
            if data:
                return data
        return None

    @staticmethod
    def scan_from_image():
        if not CV2_OK:
            messagebox.showerror("Missing package", "Install opencv-python first: pip install opencv-python")
            return None
        path = filedialog.askopenfilename(title="Select QR Image", filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp")])
        if not path:
            return None
        img = cv2.imread(path) # type: ignore
        if img is None:
            messagebox.showerror("QR Error", "Image file could not be opened.")
            return None
        text = QRScanner._decode_frame(img)
        if not text:
            messagebox.showwarning("No QR Found", "No QR / barcode detected in this image.")
            return None
        return parse_qr_text(text)

    @staticmethod
    def scan_from_webcam():
        if not CV2_OK:
            messagebox.showerror("Missing package", "Install opencv-python first: pip install opencv-python")
            return None
        cap = cv2.VideoCapture(0) # type: ignore
        if not cap.isOpened():
            messagebox.showerror("Camera Error", "Webcam not found. Try Scan QR Image instead.")
            return None
        result = None
        try:
            messagebox.showinfo("QR Scanner", "Camera will open now. Show QR code to camera. Press Q to close.")
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                text = QRScanner._decode_frame(frame)
                cv2.putText(frame, "Show QR code - Press Q to quit", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2) # type: ignore
                cv2.imshow("Library QR Scanner", frame) # type: ignore
                if text:
                    result = parse_qr_text(text)
                    break
                if cv2.waitKey(1) & 0xFF == ord('q'): # type: ignore
                    break
        finally:
            cap.release()
            cv2.destroyAllWindows() # type: ignore
        return result
