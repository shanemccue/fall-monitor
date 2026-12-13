import glob
import os
import sys

import cv2
import numpy as np
from ultralytics import YOLO

src = sys.argv[1] if len(sys.argv) > 1 else 'videos/urfd'
dst = 'data/keypoints'
os.makedirs(dst, exist_ok=True)
model = YOLO('yolo11n-pose.pt')

for path in sorted(glob.glob(os.path.join(src, '*-cam0.mp4'))):
    name = os.path.basename(path)[:-4].replace('-cam0', '')     # e.g. fall-01
    out = os.path.join(dst, name + '.npz')
    if os.path.exists(out):
        continue                                                # resume where we left off
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        r = model(frame, device='cpu', verbose=False)[0]
        if r.keypoints is not None and len(r.keypoints) > 0:
            frames.append(r.keypoints.data[0].cpu().numpy())
        else:
            frames.append(np.full((17, 3), np.nan, dtype=np.float32))
    np.savez_compressed(out, kp=np.array(frames, dtype=np.float32), fps=fps)
    print(name, len(frames), 'frames', flush=True)
