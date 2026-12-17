import math

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Float64


class PersonNode(Node):
    def __init__(self):
        super().__init__('person_node')
        self.position_pub = self.create_publisher(Float64, '/person/position', 10)
        self.lean_pub = self.create_publisher(Float64, '/person/lean', 10)
        self.create_subscription(Bool, '/start_fall', self.start_fall, 10)

        self.falling = False
        self.position = 0.0
        self.step = 0.025
        self.lean = 0.0
        self.create_timer(0.05, self.move)

    def start_fall(self, msg):
        if msg.data and not self.falling:
            self.falling = True
            print('The person is falling.', flush=True)

    def move(self):
        if self.falling:
            # Rotate 90 degrees in 20 timer ticks.
            self.lean = min(self.lean + math.pi / 40, math.pi / 2)
        else:
            self.position += self.step
            if self.position >= 0.75 or self.position <= -0.75:
                self.step = -self.step

        self.position_pub.publish(Float64(data=self.position))
        self.lean_pub.publish(Float64(data=self.lean))


def main():
    rclpy.init()
    node = PersonNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()
