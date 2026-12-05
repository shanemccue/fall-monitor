import time
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Float32MultiArray
from cv_bridge import CvBridge
from ultralytics import YOLO
# YOLO-Pose, with latency measurement built-in

class PoseNode(Node):
    def __init__(self):
        super().__init__('pose_node')
        self.bridge = CvBridge()
        self.model = YOLO('yolo11n-pose.pt')
        self.create_subscription(Image, '/camera/image_raw', self.on_image, 1)
        self.kp_pub = self.create_publisher(Float32MultiArray, '/patient/keypoints', 10)
        self.img_pub = self.create_publisher(Image, '/patient/annotated', 10)

    def on_image(self, msg):
        t0 = time.perf_counter()
        frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        result = self.model(frame, device='cpu', verbose=False)[0]
        latency_ms = (time.perf_counter() - t0) * 1000

        out = Float32MultiArray()
        if result.keypoints is not None and len(result.keypoints) > 0:
            # first detected person: 17 keypoints x (x, y, confidence)
            kp = result.keypoints.data[0].cpu().numpy().flatten().tolist()
            out.data = kp
        self.kp_pub.publish(out)

        annotated = self.bridge.cv2_to_imgmsg(result.plot(), 'bgr8')
        annotated.header = msg.header
        self.img_pub.publish(annotated)
        self.get_logger().info(f'latency {latency_ms:.0f} ms, people: {len(result.boxes)}')


def main():
    rclpy.init()
    rclpy.spin(PoseNode())
    rclpy.shutdown()
