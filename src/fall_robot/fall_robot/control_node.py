import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Point, Twist
from nav_msgs.msg import Odometry


class ControlNode(Node):
    def __init__(self):
        super().__init__('control_node')
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(Point, '/fallen_person', self.plan, 10)
        self.create_subscription(Odometry, '/odom', self.drive, qos_profile_sensor_data)
        self.goal = None

    def plan(self, person):
        # The robot waits at (0, 0) facing +x. Stop one meter before the person.
        angle = math.atan2(person.y, person.x)
        distance = max(0.0, math.hypot(person.x, person.y) - 1.0)
        self.goal = Point()
        self.goal.x = distance * math.cos(angle)
        self.goal.y = distance * math.sin(angle)
        print('Driving to the person.', flush=True)

    def drive(self, msg):
        if self.goal is None:
            return

        pose = msg.pose.pose
        dx = self.goal.x - pose.position.x
        dy = self.goal.y - pose.position.y
        distance = math.hypot(dx, dy)
        yaw = 2 * math.atan2(pose.orientation.z, pose.orientation.w)
        error = math.atan2(dy, dx) - yaw
        error = math.atan2(math.sin(error), math.cos(error))

        cmd = Twist()
        if distance < 0.05:
            self.goal = None
            print('Robot stopped.', flush=True)
        else:
            # Turn first, then drive while correcting the heading.
            cmd.angular.z = max(-1.0, min(1.0, 2.0 * error))
            if abs(error) < 0.15:
                cmd.linear.x = min(0.4, 0.8 * distance)
        self.cmd_pub.publish(cmd)


def main():
    rclpy.init()
    node = ControlNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()
