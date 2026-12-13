import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Float64MultiArray, String

from fall_monitor.fall_logic import FallLogic, DEFAULTS


class FallDetector(Node):
    def __init__(self):
        super().__init__('fall_detector')
        # every FallLogic setting is a ROS parameter, with the same defaults
        for k, v in DEFAULTS.items():
            self.declare_parameter(k, float(v))
        self.logic = FallLogic(**{k: self.get_parameter(k).value for k in DEFAULTS})

        self.create_subscription(Float64MultiArray, '/patient/keypoints', self.on_kp, 10)
        self.alert_pub = self.create_publisher(String, '/fall_alert', 10)
        self.risk_pub = self.create_publisher(Float32, '/risk_score', 10)

    def on_kp(self, msg):
        d = msg.data
        t = d[0]                                              # video time in seconds
        kp = np.array(d[1:52]).reshape(17, 3) if len(d) >= 52 else None
        out = self.logic.update(t, kp)

        if out['valid']:
            self.risk_pub.publish(Float32(data=float(out['risk'])))
            self.get_logger().info(
                f"t={t:.2f} angle={out['angle']:.0f} drop={out['drop']:.2f} "
                f"aspect={out['aspect']:.2f} lying={out['lying_frac']:.2f}",
                throttle_duration_sec=0.5)
        if out['alert']:
            text = f'FALL DETECTED video_t={t:.2f}s'
            self.alert_pub.publish(String(data=text))
            self.get_logger().warn(text)


def main():
    rclpy.init()
    rclpy.spin(FallDetector())
    rclpy.shutdown()
