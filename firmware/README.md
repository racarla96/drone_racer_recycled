# Firmware Betaflight 3.2.5 para CC3D

Copia de los ficheros oficiales de la release
[Betaflight v3.2.5](https://github.com/betaflight/betaflight/releases/tag/v3.2.5),
descargados el 16/12/2026 de:

- https://github.com/betaflight/betaflight/releases/download/v3.2.5/betaflight_3.2.5_CC3D.hex
- https://github.com/betaflight/betaflight/releases/download/v3.2.5/betaflight_3.2.5_CC3D_OPBL.hex

| Fichero | Cuándo usarlo | SHA-256 |
|---|---|---|
| `betaflight_3.2.5_CC3D.hex` | Sin bootloader de OpenPilot: usa el bootloader de ST del micro, que en F1 solo funciona por serie (adaptador USB-serie en el puerto Main y pads BOOT0 puenteados al encender) | `3a755e5ff582f9f7c77a243d627c5f8adc729232597ed9ac4bd5654e10ab2b99` |
| `betaflight_3.2.5_CC3D_OPBL.hex` | La placa conserva el bootloader de OpenPilot/LibrePilot (OPBL); se flashea por USB sin puentear nada | `1be2af075ea11fe9c73ad258af797790e4525205c6ff770ab45471eaada89dea` |

Si la placa venía con OpenPilot o LibrePilot y no sabes cuál tiene, empieza por la versión
**OPBL**. La versión OPBL quita algunas funciones para caber (ayuda de la CLI, 4way BLHeli,
algunos protocolos serie), pero nada de lo que usa este dron.

## Cómo flashear

Con el **Configurator 10.8.0**, pestaña *Firmware Flasher*: **Load Firmware [Local]**,
elegir el `.hex`, marcar *Full chip erase* y pulsar *Flash Firmware*. Así no depende de que
el Configurator encuentre la versión en Internet.

Comprobar la integridad antes de flashear:

```
sha256sum betaflight_3.2.5_CC3D*.hex        # Linux
Get-FileHash betaflight_3.2.5_CC3D.hex      # Windows PowerShell
```

## Licencia

Betaflight es software libre bajo **GPL v3**. El código fuente de esta versión está en
https://github.com/betaflight/betaflight/tree/v3.2.5.
