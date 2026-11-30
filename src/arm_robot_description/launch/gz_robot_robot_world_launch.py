import os

from ament_index_python import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.actions import TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.descriptions import ParameterValue
from launch_ros.actions import Node


def generate_launch_description():

    # Package name
    package_name = 'arm_robot_description'
    package_path = get_package_share_directory(package_name)

    # World path
    world_path = os.path.join(package_path, 'worlds', 'simple_world.sdf')


    # Get urdf description
    xacro_path = os.path.join(package_path, 'urdf', 'arm_robot.xacro')

    # Create launch description object
    ld = LaunchDescription()

    # Create robot_state_publisher node with xacro file
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{
            'robot_description': ParameterValue(Command(['xacro ', str(xacro_path)]), value_type=str)
        }],
    )

    # Gazebo node
    gz_sim_node = IncludeLaunchDescription(
                PythonLaunchDescriptionSource([os.path.join(
                    get_package_share_directory("ros_gz_sim"), "launch"), "/gz_sim.launch.py"]),
                launch_arguments=[
                    ("gz_args", [f"-r -v 4 {world_path}"] 
                    )
                ]
             )

    # Gazebo/ROS parameters bridge
    bridge_params = os.path.join(package_path, 'config', 'gz_bridge_params.yaml')
    ros_gz_bridge_node = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            '--ros-args',
            '-p',
            f'config_file:={bridge_params}',
        ]
    )

    camera_bridge_node = Node(
        package="ros_gz_image",
        executable="image_bridge",
        arguments=["camera/image_raw"],
    )

    # Robot spawner node
    robot_spawner_node = TimerAction(
        period=2.0,
        actions=[
            Node(
                package='ros_gz_sim',
                executable='create',
                emulate_tty=True,
                output='screen',
                arguments=[
                    '-name', 'arm_robot',
                    '-topic', 'robot_description',
                    '-x', '0.0',
                    '-y', '0.0',
                    '-z', '0.0',
                    '-R', '0.0',
                    '-P', '0.0',
                    '-Y', '0.0',
                ],
            )
        ]
    )

    # Create joint_state_publisher node
    #joint_state_publisher_node = Node(
    #    package='joint_state_publisher',
    #    executable='joint_state_publisher',
    #    name='joint_state_publisher',
    #    output='screen'
    #)

    # Create rviz node with custom config file
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d' + os.path.join(get_package_share_directory(package_name), 'rviz', 'robot_description_config.rviz')],
    )

    # Add nodes to launch description
    ld.add_action(robot_state_publisher_node)
    ld.add_action(rviz_node)
    ld.add_action(robot_spawner_node)
    ld.add_action(ros_gz_bridge_node)
    #ld.add_action(joint_state_publisher_node)
    ld.add_action(gz_sim_node)
    ld.add_action(camera_bridge_node)

    return ld

