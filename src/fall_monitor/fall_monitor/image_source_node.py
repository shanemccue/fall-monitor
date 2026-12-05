import sys
import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
# Publishes an image or video file as if it were a camera

class ImageSource(Node):
    def __init__(self):
        super().__init__('image_source')
        self.declare_parameter('path', '')
        self.declare_parameter('fps', 5.0)
        path = self.get_parameter('path').value
        self.bridge = CvBridge()
        self.pub = self.create_publisher(Image, '/camera/image_raw', 10)
        self.cap = cv2.VideoCapture(path)  # works for video files; images give one frame
        self.still = None
        if not self.cap.isOpened() or path.lower().endswith(('.jpg', '.jpeg', '.png')):
            self.still = cv2.imread(path)
            if self.still is None:
                self.get_logger().error(f'Could not open {path}')
        self.create_timer(1.0 / self.get_parameter('fps').value, self.tick)

    def tick(self):
        if self.still is not None:
            frame = self.still
        else:
            ok, frame = self.cap.read()
            if not ok:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # loop the video
                return
        msg = self.bridge.cv2_to_imgmsg(frame, 'bgr8')
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'camera'
        self.pub.publish(msg)


def main():
    rclpy.init()
    rclpy.spin(ImageSource())
    rclpy.shutdown()
