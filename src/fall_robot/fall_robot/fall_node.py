import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool


def main():
    rclpy.init()
    node = Node('fall_node')
    publisher = node.create_publisher(Bool, '/start_fall', 10)

    # Wait for the person node before sending the one-time command.
    try:
        while rclpy.ok() and publisher.get_subscription_count() == 0:
            rclpy.spin_once(node, timeout_sec=0.1)
        if rclpy.ok():
            publisher.publish(Bool(data=True))
            print('Sent the fall command.')
            rclpy.spin_once(node, timeout_sec=0.5)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()
