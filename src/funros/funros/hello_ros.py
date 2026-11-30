

# hello_ros.py
import rclpy 
from rclpy.node import Node 

class SimpleNode(Node):

    def __init__(self):
        super().__init__('mi_primer_nodo') #nombre del nodo
        self.get_logger().info("Hello ROS")

def main(args=None):
    rclpy.init(args=args)

    simple_node = SimpleNode()

    rclpy.spin(simple_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    simple_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
