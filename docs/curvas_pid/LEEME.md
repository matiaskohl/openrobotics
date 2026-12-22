# Curvas de respuesta del PID (xArm 6 en Gazebo, sin ventanas)

Archivos de este directorio:
- `fig_pid_efecto_P.png`: respuesta de joint2 para P = 2, 10, 20, 50 y 100.
- `fig_pid_efecto_I_D.png`: efecto de agregar I o D con P = 10.
- `fig_pid_limite_estabilidad.png`: joint2 manteniendo su posicion con P = 10, 100, 200 y 400.
- `fig_pid_final_6_articulaciones.png`: respuesta final (P=10, I=0, D=0) de las 6 articulaciones.
- `fig_pid_reposo_con_carga.png`: brazo sostenido 10 s en pose plegada.
- `datos/metricas_*.json`: tiempo de subida (10-90 %), sobreimpulso, asentamiento, error final y oscilaciones.

Como se midio: escalones de angulo dentro del rango seguro, publicados en
`/pid_controller/reference`; los angulos se leyeron de `/joint_states` con la hora de la simulacion.
Los barridos de P, I y D usan joint2 y joint3; la prueba "final" usa las 6 articulaciones.
Los datos se obtuvieron con una simulacion ideal de Gazebo (sin ruido ni retardo del motor real).
