# Muestra el xArm 6 en RViz y permite moverlo con controles deslizantes (sin Gazebo)
import os

from ament_index_python import get_package_share_directory
from launch import LaunchDescription
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.descriptions import ParameterValue


def generate_launch_description():

    # Nombre del paquete y ruta donde esta instalado
    package_name = 'arm_robot_description'
    package_path = get_package_share_directory(package_name)

    # Ruta del archivo XACRO del brazo
    xacro_path = os.path.join(package_path, 'urdf', 'arm_robot.xacro')

    # Crea el objeto que guarda todos los nodos a iniciar
    ld = LaunchDescription()

    # robot_state_publisher: lee el XACRO (con el comando xacro) y publica
    # la descripcion del robot y las posiciones de sus partes (TF)
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{
            'robot_description': ParameterValue(
                Command(['xacro ', str(xacro_path)]), value_type=str)
        }],
    )

    # joint_state_publisher_gui: ventana con un control deslizante por articulacion
    joint_state_publisher_gui_node = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui',
        name='joint_state_publisher_gui',
        output='screen',
    )

    # RViz con la vista guardada en la carpeta rviz
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d' + os.path.join(package_path, 'rviz', 'robot_description_config.rviz')],
    )

    # Agrega los nodos a la lista
    ld.add_action(robot_state_publisher_node)
    ld.add_action(joint_state_publisher_gui_node)
    ld.add_action(rviz_node)

    return ld
