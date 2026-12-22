# Mueve el xArm 6 con el teclado.
# Lee teclas, calcula los 6 angulos objetivo y los envia al controlador activo
# (el PID o el de posicion, segun como se haya iniciado la simulacion).
import os
import select
import sys
import termios
import tty

from ament_index_python import get_package_share_directory
from control_msgs.msg import MultiDOFCommand
import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64MultiArray
import yaml

# Orden de las articulaciones (igual que en el YAML del controlador)
NOMBRES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6']

# Cuanto cambia el angulo en cada pulsacion (radianes)
PASO = 0.05

# Cada cuanto se da un paso al volver a cero (segundos de simulacion).
# PASO / PERIODO = 1 rad/s, menos que los 2 rad/s que permite el PID.
PERIODO = 0.05

# tecla: (indice de la articulacion, sentido +1 o -1)
TECLAS = {
    'q': (0, +1), 'a': (0, -1),
    'w': (1, +1), 's': (1, -1),
    'e': (2, +1), 'd': (2, -1),
    'r': (3, +1), 'f': (3, -1),
    't': (4, +1), 'g': (4, -1),
    'y': (5, +1), 'h': (5, -1),
}

AYUDA = f"""
Control del xArm 6 con el teclado (cada pulsacion mueve {PASO} rad)
  joint1: q (+)  a (-)      joint4: r (+)  f (-)
  joint2: w (+)  s (-)      joint5: t (+)  g (-)
  joint3: e (+)  d (-)      joint6: y (+)  h (-)
  0 : volver a la posicion cero (de a poco)
  Ctrl+C : salir
"""


def acercar(angulo, meta):
    # Acerca el angulo a la meta, como mucho un PASO
    return angulo + max(-PASO, min(PASO, meta - angulo))


def siguiente_angulo(angulo, sentido, bajo, alto):
    # Da un paso sin salir del rango seguro. Si el brazo ya estaba fuera
    # del rango, vuelve a el de a un PASO, nunca de un salto.
    meta = min(max(angulo + sentido * PASO, bajo), alto)
    return acercar(angulo, meta)


class TeleopArm(Node):

    def __init__(self):
        # use_sim_time: usa el reloj de la simulacion, no el del computador
        super().__init__('teleop_arm',
                         parameter_overrides=[Parameter('use_sim_time', value=True)])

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

        # Un topic por controlador. Solo uno esta activo en la simulacion;
        # el otro topic no lo escucha nadie, asi no hay que elegir el modo aqui.
        self.pub_pid = self.create_publisher(MultiDOFCommand, '/pid_controller/reference', 10)
        self.pub_posicion = self.create_publisher(
            Float64MultiArray, '/arm_controller/commands', 10)
        # Escucha donde esta el brazo, solo para partir de su posicion real
        self.create_subscription(JointState, '/joint_states', self.al_recibir_estado, 10)
        # Vuelta a cero a velocidad constante
        self.create_timer(PERIODO, self.avanzar_hacia_cero)

    def al_recibir_estado(self, msg):
        # Solo la primera vez: guarda la posicion actual como objetivo
        if self.objetivo is None:
            posiciones = dict(zip(msg.name, msg.position))
            self.objetivo = [posiciones[n] for n in NOMBRES]

    def publicar(self):
        angulos = [float(a) for a in self.objetivo]
        self.pub_pid.publish(MultiDOFCommand(dof_names=NOMBRES, values=angulos))
        self.pub_posicion.publish(Float64MultiArray(data=angulos))

    def mover(self, indice, sentido):
        self.objetivo[indice] = siguiente_angulo(
            self.objetivo[indice], sentido, self.bajo[indice], self.alto[indice])
        self.volviendo = False
        self.publicar()
        print('objetivo:', [round(a, 2) for a in self.objetivo], flush=True)

    def avanzar_hacia_cero(self):
        # La llama el temporizador: acerca un paso a 0 cada articulacion
        if not self.volviendo:
            return
        self.objetivo = [acercar(a, 0.0) for a in self.objetivo]
        self.publicar()
        if not any(self.objetivo):
            self.volviendo = False
            print('en posicion cero', flush=True)


def main():
    if not sys.stdin.isatty():
        print('Este programa necesita una terminal para leer el teclado.')
        return

    rclpy.init()
    nodo = TeleopArm()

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
                # os.read no guarda teclas en memoria: si llegan varias, no pierde ninguna
                tecla = os.read(sys.stdin.fileno(), 1).decode(errors='ignore')
                if tecla in TECLAS:
                    nodo.mover(*TECLAS[tecla])
                elif tecla == '0':
                    nodo.volviendo = True
    except KeyboardInterrupt:
        pass
    except RuntimeError:
        # Ctrl+C justo mientras llegaba un mensaje; cualquier otro error si se muestra
        if rclpy.ok():
            raise
    finally:
        # Deja la terminal como estaba
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, configuracion)
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
