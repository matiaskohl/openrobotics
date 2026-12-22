# Pruebas del teclado: comprueban los calculos, sin abrir Gazebo
from pathlib import Path

from arm_robot_controller.teleop_arm import acercar, NOMBRES, PASO, PERIODO, siguiente_angulo
import pytest
import yaml

CONFIG = Path(__file__).parent.parent / 'config'


def test_una_tecla_mueve_un_paso():
    assert siguiente_angulo(0.0, +1, -1.0, 1.0) == pytest.approx(PASO)
    assert siguiente_angulo(0.0, -1, -1.0, 1.0) == pytest.approx(-PASO)


def test_no_sale_del_rango_seguro():
    assert siguiente_angulo(1.0, +1, -1.0, 1.0) == pytest.approx(1.0)
    assert siguiente_angulo(-1.0, -1, -1.0, 1.0) == pytest.approx(-1.0)


@pytest.mark.parametrize('sentido', [+1, -1])
def test_fuera_del_rango_vuelve_sin_saltar(sentido):
    assert siguiente_angulo(2.0, sentido, -0.4, 0.4) == pytest.approx(2.0 - PASO)


def test_vuelve_exactamente_a_cero():
    angulo = 0.12
    for _ in range(3):
        angulo = acercar(angulo, 0.0)
    assert angulo == 0.0


def test_vuelta_a_cero_mas_lenta_que_el_limite_del_pid():
    texto = (CONFIG / 'arm_robot_controller_pid.yaml').read_text()
    ganancias = yaml.safe_load(texto)['pid_controller']['ros__parameters']['gains']
    for nombre in NOMBRES:
        assert PASO / PERIODO < ganancias[nombre]['u_clamp_max']
