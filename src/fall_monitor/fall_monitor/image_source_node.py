import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class ImageSource(Node):
    def __init__(self):
        super().__init__('image_source')
        self.declare_parameter('path', '')
        self.declare_parameter('fps', 5.0)          # how fast frames are published
        self.declare_parameter('video_fps', 0.0)    # timeline rate; 0 = read from the file
        path = self.get_parameter('path').value

        self.bridge = CvBridge()
        self.pub = self.create_publisher(Image, '/camera/image_raw', 10)
        self.cap = cv2.VideoCapture(path)
        self.still = None
        if path.lower().endswith(('.jpg', '.jpeg', '.png')) or not self.cap.isOpened():
            self.still = cv2.imread(path)
            if self.still is None:
                self.get_logger().error(f'Could not open {path}')

        vfps = self.get_parameter('video_fps').value
        if vfps <= 0:
            vfps = (self.cap.get(cv2.CAP_PROP_FPS) if self.still is None else 0) or 30.0
        self.video_fps = vfps
        self.idx = 0
        self.get_logger().info(f'timeline: {self.video_fps:.1f} fps, publishing at '
                               f'{self.get_parameter("fps").value:.1f} Hz')
        self.create_timer(1.0 / self.get_parameter('fps').value, self.tick)

    def tick(self):
        if self.still is not None:
            frame = self.still
        else:
            ok, frame = self.cap.read()
            if not ok:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)   # loop the video
                self.idx = 0
                return
        t = self.idx / self.video_fps                       # video time in seconds
        self.idx += 1
        msg = self.bridge.cv2_to_imgmsg(frame, 'bgr8')
        msg.header.stamp.sec = int(t)
        msg.header.stamp.nanosec = int((t - int(t)) * 1e9)
        msg.header.frame_id = 'camera'
        self.pub.publish(msg)


def main():
    rclpy.init()
    rclpy.spin(ImageSource())
    rclpy.shutdown()
