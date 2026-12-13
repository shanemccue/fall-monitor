import math
from collections import deque

L_SH, R_SH, L_HIP, R_HIP = 5, 6, 11, 12

DEFAULTS = dict(
    angle_thresh=55.0,   # torso tilt from vertical (deg) that counts as "lying"
    aspect_thresh=1.0,   # keypoint box width/height above this counts as "lying"
    drop_thresh=0.6,     # hip drop (in torso lengths) that counts as a fast drop
    window_sec=1.5,      # window over which the drop is measured
    confirm_sec=2.0,     # after a drop BEGINS, how long we wait for the person to be lying
    lying_sec=1.0,       # length of the "is the person lying" window
    lying_frac=0.5,      # fraction of that window that must look like lying
    min_conf=0.3,
)


class FallLogic:
    def __init__(self, **params):
        self.p = {**DEFAULTS, **params}
        self.reset()

    def reset(self):
        self.hist = deque()          # (t, hip_y, torso_len)
        self.lying = deque()         # (t, is_lying)
        self.drop_edge_t = None      # when the current hip drop began
        self.prev_drop_high = False
        self.alerted = False
        self.last_t = None

    def update(self, t, kp):
        """t: time in seconds. kp: 17x3 array of (x, y, conf), or None.
        Returns a dict; out['alert'] is True only on the frame an alert fires."""
        p = self.p
        out = {'valid': False, 'alert': False}
        if self.last_t is not None and t < self.last_t:
            self.reset()                      # time went backwards (clip looped)
        self.last_t = t
        if kp is None:
            return out

        core = [kp[L_SH], kp[R_SH], kp[L_HIP], kp[R_HIP]]
        if min(float(k[2]) for k in core) < p['min_conf']:
            return out

        sh_x = (float(kp[L_SH][0]) + float(kp[R_SH][0])) / 2
        sh_y = (float(kp[L_SH][1]) + float(kp[R_SH][1])) / 2
        hip_x = (float(kp[L_HIP][0]) + float(kp[R_HIP][0])) / 2
        hip_y = (float(kp[L_HIP][1]) + float(kp[R_HIP][1])) / 2
        dx, dy = hip_x - sh_x, hip_y - sh_y
        torso = math.hypot(dx, dy)
        if torso < 1e-3:
            return out
        angle = math.degrees(math.atan2(abs(dx), abs(dy)))

        good = [k for k in kp if float(k[2]) >= p['min_conf']]
        xs = [float(k[0]) for k in good]
        ys = [float(k[1]) for k in good]
        aspect = (max(xs) - min(xs)) / max(max(ys) - min(ys), 1.0)

        # hip drop over the last window, in torso lengths
        self.hist.append((t, hip_y, torso))
        while self.hist and t - self.hist[0][0] > p['window_sec']:
            self.hist.popleft()
        drop = (hip_y - min(h[1] for h in self.hist)) / max(h[2] for h in self.hist)

        # fraction of the last lying_sec that looked "lying" (tilted OR wide)
        self.lying.append((t, angle > p['angle_thresh'] or aspect > p['aspect_thresh']))
        while self.lying and t - self.lying[0][0] > p['lying_sec']:
            self.lying.popleft()
        frac = sum(1 for _, l in self.lying if l) / len(self.lying)
        window_full = (t - self.lying[0][0]) >= 0.8 * p['lying_sec']

        # remember when a hip drop BEGAN (rising edge), not when it last looked high
        drop_high = drop > p['drop_thresh']
        if drop_high and not self.prev_drop_high:
            self.drop_edge_t = t
        self.prev_drop_high = drop_high
        recent_drop = (self.drop_edge_t is not None
                       and t - self.drop_edge_t <= p['confirm_sec'])

        if recent_drop and window_full and frac >= p['lying_frac'] and not self.alerted:
            self.alerted = True
            out['alert'] = True
        if self.alerted and not recent_drop and frac == 0.0:
            self.alerted = False              # upright again, re-arm

        risk = min(1.0, 0.5 * angle / p['angle_thresh'] + 0.5 * drop / p['drop_thresh'])
        out.update(valid=True, angle=angle, drop=drop, aspect=aspect,
                   risk=risk, lying_frac=frac)
        return out
