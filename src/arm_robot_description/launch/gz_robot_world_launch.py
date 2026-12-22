# Inicia Gazebo con el mundo, coloca el xArm 6, carga los controladores y abre RViz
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

    # Nombres y rutas de los paquetes
    package_name = 'arm_robot_description'
    package_path = get_package_share_directory(package_name)
    controller_path = get_package_share_directory('arm_robot_controller')

    # Ruta del mundo, del XACRO del brazo y del YAML de los controladores
    world_path = os.path.join(package_path, 'worlds', 'simple_world.sdf')
    xacro_path = os.path.join(package_path, 'urdf', 'arm_robot.xacro')

    # Tipo de control: 'pid' (PID sobre velocidad) o 'posicion' (control por posicion, respaldo)
    controlador = 'pid'
    archivos_yaml = {'pid': 'arm_robot_controller_pid.yaml',
                     'posicion': 'arm_robot_controller_position.yaml'}
    nombres_controlador = {'pid': 'pid_controller', 'posicion': 'arm_controller'}
    controller_params = os.path.join(controller_path, 'config', archivos_yaml[controlador])

    # Crea el objeto que guarda todos los nodos a iniciar
    ld = LaunchDescription()

    # robot_state_publisher: lee el XACRO y publica la descripcion y el TF.
    # load_gazebo:=true agrega el plugin de ros2_control para Gazebo y
    # ros2_control_params le indica donde esta el YAML de controladores.
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{
            'robot_description': ParameterValue(
                Command(['xacro ', str(xacro_path),
                         ' load_gazebo:=true',
                         ' ros2_control_params:=', controller_params]),
                value_type=str),
            # Usar el reloj de la simulacion, no el del computador
            'use_sim_time': True,
        }],
    )

    # Gazebo con el mundo ("-r" inicia la simulacion sin pulsar play)
    gz_sim_node = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch'), '/gz_sim.launch.py']),
        launch_arguments=[('gz_args', [f'-r -v 4 {world_path}'])]
    )

    # Puente Gazebo <-> ROS, configurado con un archivo YAML
    bridge_params = os.path.join(package_path, 'config', 'gz_bridge_params.yaml')
    ros_gz_bridge_node = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '--ros-args',
            '-p',
            f'config_file:={bridge_params}',
        ]
    )

    # Coloca el brazo en Gazebo 2 segundos despues, cuando Gazebo ya esta listo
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
                ],
            )
        ]
    )

    # Carga y activa los dos controladores (espera solo a que Gazebo este listo):
    # el que publica el estado de las articulaciones y el elegido en "controlador"
    controller_spawner_node = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', nombres_controlador[controlador]],
        output='screen',
    )

    # RViz con la vista guardada
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d' + os.path.join(package_path, 'rviz', 'robot_description_config.rviz')],
        parameters=[{'use_sim_time': True}],
    )

    # Agrega los nodos a la lista
    ld.add_action(robot_state_publisher_node)
    ld.add_action(gz_sim_node)
    ld.add_action(ros_gz_bridge_node)
    ld.add_action(robot_spawner_node)
    ld.add_action(controller_spawner_node)
    ld.add_action(rviz_node)

    return ld
