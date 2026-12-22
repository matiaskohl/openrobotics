# Mueve el xArm 6 con el teclado.
# Lee teclas, calcula los 6 angulos objetivo y los publica en /arm_controller/commands.
import os
import select
import sys
import termios
import tty

import yaml
import rclpy
from rclpy.node import Node
from ament_index_python import get_package_share_directory
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray
from control_msgs.msg import MultiDOFCommand

# Orden de las articulaciones (igual que en el YAML del controlador)
NOMBRES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6']

# Cuanto cambia el angulo en cada pulsacion (radianes)
PASO = 0.05

# tecla: (indice de la articulacion, sentido +1 o -1)
TECLAS = {
    'q': (0, +1), 'a': (0, -1),
    'w': (1, +1), 's': (1, -1),
    'e': (2, +1), 'd': (2, -1),
    'r': (3, +1), 'f': (3, -1),
    't': (4, +1), 'g': (4, -1),
    'y': (5, +1), 'h': (5, -1),
}

AYUDA = """
Control del xArm 6 con el teclado (cada pulsacion mueve 0.05 rad)
  joint1: q (+)  a (-)      joint4: r (+)  f (-)
  joint2: w (+)  s (-)      joint5: t (+)  g (-)
  joint3: e (+)  d (-)      joint6: y (+)  h (-)
  0 : volver a la posicion cero (de a poco)
  Ctrl+C : salir
"""


class TeleopArm(Node):

    def __init__(self):
        super().__init__('teleop_arm')

        # Lee los limites seguros desde el YAML del paquete arm_robot_controller
        ruta = os.path.join(get_package_share_directory('arm_robot_controller'),
                            'config', 'arm_robot_safe_limits.yaml')
        with open(ruta) as archivo:
            parametros = yaml.safe_load(archivo)['/**']['ros__parameters']
        self.bajo = parametros['joint_lower']
        self.alto = parametros['joint_upper']

        # Angulos objetivo: se llenan con la primera lectura de /joint_states
        self.objetivo = None
        self.volviendo = False

        # Parametro "modo": 'pid' (por defecto) o 'posicion' (controlador de respaldo)
        self.declare_parameter('modo', 'pid')
        self.modo = self.get_parameter('modo').value
        if self.modo == 'pid':
            # El PID recibe los nombres de las articulaciones y sus angulos deseados
            self.pub = self.create_publisher(MultiDOFCommand, '/pid_controller/reference', 10)
        else:
            # El controlador de posicion recibe solo la lista de 6 angulos
            self.pub = self.create_publisher(Float64MultiArray, '/arm_controller/commands', 10)
        # Escucha donde esta el brazo, solo para partir de su posicion real
        self.create_subscription(JointState, '/joint_states', self.al_recibir_estado, 10)

    def al_recibir_estado(self, msg):
        # Solo la primera vez: guarda la posicion actual como objetivo
        if self.objetivo is None:
            posiciones = dict(zip(msg.name, msg.position))
            self.objetivo = [posiciones[n] for n in NOMBRES]

    def publicar(self):
        angulos = [float(a) for a in self.objetivo]
        if self.modo == 'pid':
            orden = MultiDOFCommand()
            orden.dof_names = NOMBRES
            orden.values = angulos
        else:
            orden = Float64MultiArray()
            orden.data = angulos
        self.pub.publish(orden)

    def mover(self, indice, sentido):
        # Suma un paso y recorta el resultado para no salir del rango seguro
        nuevo = self.objetivo[indice] + sentido * PASO
        self.objetivo[indice] = min(max(nuevo, self.bajo[indice]), self.alto[indice])
        self.volviendo = False
        self.publicar()
        print('objetivo:', [round(a, 2) for a in self.objetivo], flush=True)

    def avanzar_hacia_cero(self):
        # Cada vuelta acerca cada articulacion a 0, como mucho un paso
        if not self.volviendo:
            return
        for i in range(6):
            dif = -self.objetivo[i]
            self.objetivo[i] += max(-PASO, min(PASO, dif))
        self.publicar()
        if all(abs(a) < 1e-9 for a in self.objetivo):
            self.volviendo = False
            print('en posicion cero', flush=True)


def main():
    rclpy.init()
    nodo = TeleopArm()

    if not sys.stdin.isatty():
        print('Este programa necesita una terminal para leer el teclado.')
        rclpy.shutdown()
        return

    # Guarda la configuracion de la terminal para restaurarla al salir
    configuracion = termios.tcgetattr(sys.stdin)
    try:
        # Modo "tecla a tecla": no hace falta pulsar Enter
        tty.setcbreak(sys.stdin.fileno())
        print('Esperando /joint_states (la simulacion debe estar corriendo)...', flush=True)
        while rclpy.ok() and nodo.objetivo is None:
            rclpy.spin_once(nodo, timeout_sec=0.1)
        print(AYUDA, flush=True)

        while rclpy.ok():
            rclpy.spin_once(nodo, timeout_sec=0.05)
            # Hay una tecla esperando?
            if select.select([sys.stdin], [], [], 0)[0]:
                tecla = sys.stdin.read(1)
                if tecla in TECLAS:
                    nodo.mover(*TECLAS[tecla])
                elif tecla == '0':
                    nodo.volviendo = True
            nodo.avanzar_hacia_cero()
    except KeyboardInterrupt:
        pass
    finally:
        # Deja la terminal como estaba
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, configuracion)
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
