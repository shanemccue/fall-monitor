import sys
import cv2
import numpy as np

sys.path.insert(0, 'src/fall_monitor')
from fall_monitor.fall_logic import FallLogic  # noqa: E402

name, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
z = np.load(f'data/keypoints/{name}.npz')
kp, fps = z['kp'], float(z['fps'])

logic = FallLogic()
for i, k in enumerate(kp):
    t = i / fps
    if np.isnan(k).any():
        if t0 <= t <= t1:
            print(f't={t:5.2f}  no person')
        continue
    o = logic.update(t, k)
    if t0 <= t <= t1 and o['valid']:
        print(f"t={t:5.2f} angle={o['angle']:3.0f} drop={o['drop']:4.2f} "
              f"aspect={o['aspect']:4.2f} lying_frac={o['lying_frac']:.2f}"
              f"{'  <-- ALERT' if o['alert'] else ''}")

cap = cv2.VideoCapture(f'videos/urfd/{name}-cam0.mp4')
for label, t in (('before', t0), ('alert', (t0 + t1) / 2), ('after', t1)):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
    ok, frame = cap.read()
    if ok:
        cv2.imwrite(f'docs/{name}_{label}.jpg', frame)
