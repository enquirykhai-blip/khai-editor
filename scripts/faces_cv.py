"""Largest face per image with OpenCV's YuNet detector: the Windows (and Linux) stand-in for faces.swift.
Usage: <cvenv python> -I faces_cv.py a.png b.png ...
Prints one line per image: "<path>\t<top>\t<bottom>\t<left>\t<right>" in pixels from the top-left, or "<path>\t-".

Unlike macOS Vision, YuNet's box already reaches the chin, so facesafe.py adds no extra jaw margin for it.
The model (~230 KB) is downloaded once to ~/.cache/khai-editor/yunet.onnx.
"""
import os, sys, urllib.request
import cv2

URL = ("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
       "face_detection_yunet/face_detection_yunet_2023mar.onnx")
MODEL = os.path.join(os.path.expanduser("~"), ".cache", "khai-editor", "yunet.onnx")
if not os.path.exists(MODEL) or os.path.getsize(MODEL) < 100_000:
    os.makedirs(os.path.dirname(MODEL), exist_ok=True)
    urllib.request.urlretrieve(URL, MODEL + ".part"); os.replace(MODEL + ".part", MODEL)

det = None
for path in sys.argv[1:]:
    img = cv2.imread(path)
    if img is None: print(f"{path}\t-"); continue
    h, w = img.shape[:2]
    if det is None: det = cv2.FaceDetectorYN.create(MODEL, "", (w, h), 0.6, 0.3, 5)
    det.setInputSize((w, h))
    _, faces = det.detect(img)
    if faces is None or len(faces) == 0: print(f"{path}\t-"); continue
    x, y, fw, fh = max(faces, key=lambda f: f[2])[:4]
    print(f"{path}\t{max(0, y):.0f}\t{min(h, y + fh):.0f}\t{max(0, x):.0f}\t{min(w, x + fw):.0f}")
