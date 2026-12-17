import math

import cv2
from cv_bridge import CvBridge
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Point
from sensor_msgs.msg import Image


class PerceptionNode(Node):
    def __init__(self):
        super().__init__('perception_node')
        self.bridge = CvBridge()
        self.create_subscription(Image, '/camera/image_raw', self.check_image,
                                 qos_profile_sensor_data)
        self.person_pub = self.create_publisher(Point, '/fallen_person', 10)
        self.image_pub = self.create_publisher(Image, '/camera/processed', 10)
        self.frames_down = 0
        self.detected = False

    def check_image(self, msg):
        image = self.bridge.imgmsg_to_cv2(msg, 'bgr8').copy()
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, (100, 100, 60), (135, 255, 255))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        down = False
        if contours:
            shirt = max(contours, key=cv2.contourArea)
            if cv2.contourArea(shirt) > 300:
                x, y, w, h = cv2.boundingRect(shirt)
                moments = cv2.moments(shirt)
                cx = int(moments['m10'] / moments['m00'])
                cy = int(moments['m01'] / moments['m00'])
                down = w > 1.4 * h and cy > 0.6 * msg.height
                cv2.rectangle(image, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.circle(image, (cx, cy), 4, (0, 0, 255), -1)

        if down:
            self.frames_down += 1
        else:
            self.frames_down = 0

        output = self.bridge.cv2_to_imgmsg(image, 'bgr8')
        output.header = msg.header
        self.image_pub.publish(output)

        # A brief tilt should not make the robot move.
        if self.frames_down >= 5 and not self.detected:
            if self.person_pub.get_subscription_count() > 0:
                self.person_pub.publish(self.get_position(cx, cy, msg.width, msg.height))
                self.detected = True
                print('Fall detected.', flush=True)

    def get_position(self, cx, cy, width, height):
        # The camera is level, 1.02 m high and 0.14 m ahead of the robot center.
        # The center of the shirt is 0.25 m high after the person falls.
        focal = width / (2 * math.tan(1.35 / 2))
        depth = (1.02 - 0.25) * focal / (cy - height / 2)
        person = Point()
        person.x = depth + 0.14
        person.y = (width / 2 - cx) * depth / focal
        return person


def main():
    rclpy.init()
    node = PerceptionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()
