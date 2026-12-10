import math
from collections import deque

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Float32MultiArray, String

# COCO keypoint indices
L_SH, R_SH, L_HIP, R_HIP = 5, 6, 11, 12


class FallDetector(Node):
    def __init__(self):
        super().__init__('fall_detector')
        self.declare_parameter('angle_thresh', 60.0)   # torso angle from vertical (deg)
        self.declare_parameter('drop_thresh', 0.8)     # hip drop, in torso lengths
        self.declare_parameter('hold_sec', 1.0)        # time spent "down" before alerting
        self.declare_parameter('min_conf', 0.3)

        self.history = deque()      # (t, hip_y, torso_len, angle)
        self.down_since = None
        self.alerted = False
        self.last_big_drop = -1e9

        self.create_subscription(Float32MultiArray, '/patient/keypoints', self.on_kp, 10)
        self.alert_pub = self.create_publisher(String, '/fall_alert', 10)
        self.risk_pub = self.create_publisher(Float32, '/risk_score', 10)

    def on_kp(self, msg):
        p = self.get_parameter
        d = msg.data
        if len(d) < 51:
            return  # no person detected this frame

        def pt(i):
            return d[i * 3], d[i * 3 + 1], d[i * 3 + 2]

        pts = [pt(i) for i in (L_SH, R_SH, L_HIP, R_HIP)]
        if min(c for _, _, c in pts) < p('min_conf').value:
            return  # keypoints too uncertain

        sh_x = (pts[0][0] + pts[1][0]) / 2
        sh_y = (pts[0][1] + pts[1][1]) / 2
        hip_x = (pts[2][0] + pts[3][0]) / 2
        hip_y = (pts[2][1] + pts[3][1]) / 2

        dx, dy = hip_x - sh_x, hip_y - sh_y
        torso_len = math.hypot(dx, dy)
        if torso_len < 1e-3:
            return
        angle = math.degrees(math.atan2(abs(dx), abs(dy)))  # 0 = upright, 90 = horizontal

        now = self.get_clock().now().nanoseconds / 1e9
        self.history.append((now, hip_y, torso_len, angle))
        while self.history and now - self.history[0][0] > 2.0:
            self.history.popleft()

        ref_len = max(h[2] for h in self.history)
        drop = (hip_y - min(h[1] for h in self.history)) / ref_len

        risk = min(1.0, 0.5 * angle / p('angle_thresh').value
                        + 0.5 * drop / p('drop_thresh').value)
        self.risk_pub.publish(Float32(data=float(risk)))

        self.get_logger().info(
            f'angle={angle:.0f} drop={drop:.2f} risk={risk:.2f} '
            f'down_since={self.down_since} alerted={self.alerted}',
            throttle_duration_sec=0.3)

        if drop > p('drop_thresh').value:
            self.last_big_drop = now
        recent_drop = (now - self.last_big_drop) < 3.0   # big drop seen in last 3 s

        is_down = angle > p('angle_thresh').value
        if is_down and recent_drop:
            if self.down_since is None:
                self.down_since = now
            if not self.alerted and now - self.down_since >= p('hold_sec').value:
                self.alerted = True
                text = f'FALL DETECTED t={now:.2f} angle={angle:.0f} drop={drop:.2f}'
                self.alert_pub.publish(String(data=text))
                self.get_logger().warn(text)
        elif angle < 30.0:
            self.down_since = None
            self.alerted = False  # upright again, re-arm


def main():
    rclpy.init()
    rclpy.spin(FallDetector())
    rclpy.shutdown()
