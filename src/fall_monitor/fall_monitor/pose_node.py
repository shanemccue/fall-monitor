import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Float64MultiArray
from cv_bridge import CvBridge
from ultralytics import YOLO


class PoseNode(Node):
    def __init__(self):
        super().__init__('pose_node')
        self.bridge = CvBridge()
        self.model = YOLO('yolo11n-pose.pt')
        self.create_subscription(Image, '/camera/image_raw', self.on_image, 1)
        self.kp_pub = self.create_publisher(Float64MultiArray, '/patient/keypoints', 10)
        self.img_pub = self.create_publisher(Image, '/patient/annotated', 10)

    def on_image(self, msg):
        t0 = time.perf_counter()
        frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        result = self.model(frame, device='cpu', verbose=False)[0]
        latency_ms = (time.perf_counter() - t0) * 1000

        # data = [video_time, x0, y0, c0, ..., x16, y16, c16]; just [video_time] if no person
        video_t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        data = [video_t]
        if result.keypoints is not None and len(result.keypoints) > 0:
            data += result.keypoints.data[0].cpu().numpy().flatten().tolist()
        out = Float64MultiArray()
        out.data = data
        self.kp_pub.publish(out)

        annotated = self.bridge.cv2_to_imgmsg(result.plot(), 'bgr8')
        annotated.header = msg.header
        self.img_pub.publish(annotated)
        self.get_logger().info(f't={video_t:.2f}s latency {latency_ms:.0f} ms, '
                               f'people: {len(result.boxes)}')


def main():
    rclpy.init()
    rclpy.spin(PoseNode())
    rclpy.shutdown()
