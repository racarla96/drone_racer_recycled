# Cliente MSP para la CC3D

`msp_cc3d.py` es un cliente MSP v1 mínimo para leer datos de la CC3D con Betaflight 3.2.5 por
el USB (puerto VCP). **Sin probar en la placa.**

## Uso

```
pip install pyserial
python msp_cc3d.py /dev/ttyACM0     # Linux
python msp_cc3d.py COM5             # Windows
```

Cierra el Configurator antes: solo un programa puede abrir el puerto.

Muestra versión de API, variante, versión, placa, nombre, estado (ciclo, carga de CPU,
sensores, `armingDisableFlags`) y luego 20 lecturas de actitud, giroscopio, canales de radio
y voltaje de batería.

## Límites de Betaflight 3.2.5 en CC3D

- Solo **MSP v1** (`$M<`, `$M>`, `$M!`). MSP v2 llegó después.
- `MSP_SET_RAW_RC` no hace nada: el receptor MSP (`USE_RX_MSP`) solo se compila en placas
  con más de 128 KB de flash. No se puede armar ni volar por MSP sin una compilación propia.
- El voltaje (`MSP_ANALOG`) sale a 0 hasta que se configura VBAT
  (ver [configuracion-cli.md](../../docs/configuracion-cli.md)).
