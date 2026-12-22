from glob import glob
import os

from setuptools import find_packages, setup

package_name = 'arm_robot_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Copia los YAML de controladores a "install" al compilar
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='matias-kohl',
    maintainer_email='matias-kohl@todo.todo',
    description='Controladores (PID y posicion) y teclado del xArm 6',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'teleop_arm = arm_robot_controller.teleop_arm:main',
        ],
    },
)
