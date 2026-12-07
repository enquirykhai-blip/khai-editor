"""Largest face per image with OpenCV's YuNet detector: the Windows stand-in for faces.swift, and the face finder
analyze_ref.py uses on both systems.
Usage: <cvenv python> -I faces_cv.py a.png b.png ...
Prints one line per image: "<path>\t<top>\t<bottom>\t<left>\t<right>" in pixels from the top-left, or "<path>\t-".
Import: largest(img) -> (top, bottom, left, right) or None, for a BGR numpy image.

Unlike macOS Vision, YuNet's box already reaches the chin, so facesafe.py adds no extra jaw margin for it.
The model (~230 KB) is downloaded once to ~/.cache/khai-editor/yunet.onnx.
"""
import os, sys, urllib.request
import cv2

URL = ("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
       "face_detection_yunet/face_detection_yunet_2023mar.onnx")
MODEL = os.path.join(os.path.expanduser("~"), ".cache", "khai-editor", "yunet.onnx")
_det = None


def largest(img):
    global _det
    if not os.path.exists(MODEL) or os.path.getsize(MODEL) < 100_000:
        os.makedirs(os.path.dirname(MODEL), exist_ok=True)
        urllib.request.urlretrieve(URL, MODEL + ".part"); os.replace(MODEL + ".part", MODEL)
    h, w = img.shape[:2]
    if _det is None: _det = cv2.FaceDetectorYN.create(MODEL, "", (w, h), 0.6, 0.3, 5)
    _det.setInputSize((w, h))
    _, faces = _det.detect(img)
    if faces is None or len(faces) == 0: return None
    x, y, fw, fh = max(faces, key=lambda f: f[2])[:4]
    return max(0, y), min(h, y + fh), max(0, x), min(w, x + fw)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        img = cv2.imread(path)
        b = largest(img) if img is not None else None
        print(f"{path}\t-" if b is None else f"{path}\t{b[0]:.0f}\t{b[1]:.0f}\t{b[2]:.0f}\t{b[3]:.0f}")
