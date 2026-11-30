
import os
from ament_index_python import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # Package name
    package_name = 'funros'
    
    # Package path
    package_path = get_package_share_directory(package_name)
    
    world_path = os.path.join(package_path, 'worlds', 'primermundo.sdf')

    # Create launch description object
    ld = LaunchDescription()
    
    # Gazebo node
    gz_sim = IncludeLaunchDescription(
                PythonLaunchDescriptionSource([os.path.join(
                    get_package_share_directory("ros_gz_sim"), "launch"), "/gz_sim.launch.py"]),
                launch_arguments=[
                    ("gz_args", [f" -v 4 {world_path}", ] 
                    )
                ]
             )
    
    # Gazebo/ROS parameters bridge
    bridge_params = os.path.join(get_package_share_directory(package_name), 'config', 'gz_bridge_params.yaml')
    ros_gz_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            '--ros-args',
            '-p',
            f'config_file:={bridge_params}',
        ]
    )
    
    # Add nodes to launch description
    ld.add_action(gz_sim)
    ld.add_action(ros_gz_bridge)
    
    return ld
