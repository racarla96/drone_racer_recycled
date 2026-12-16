# opdfu_flash: flashear Betaflight en la CC3D sin quitar el bootloader de OpenPilot

`opdfu_flash.py` hace lo mismo que la pestaña Firmware de LibrePilot GCS: habla con el
bootloader de OpenPilot por USB HID (protocolo "OP DFU") y escribe el firmware a partir de
`0x08003000`. Solo usa Python 3 y `/dev/hidraw*` (Linux), sin dependencias.

## Uso

```bash
# 1. Comprobar el archivo (no toca la placa)
python3 opdfu_flash.py --dry-run ../../firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex

# 2. Flashear: lanza el script con la placa DESCONECTADA y conéctala cuando lo pida
sudo python3 opdfu_flash.py ../../firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex
```

El bootloader solo espera unos 6 s al conectar el USB antes de saltar al firmware; el script
le habla en cuanto lo detecta. Si la placa ya estaba conectada con su firmware, el script te
pide desconectarla y volver a conectarla.

Hace: entrar en DFU → leer capacidades (comprueba que es una CC3D, tipo 0x04) → borrar →
escribir en paquetes de 56 bytes → el bootloader comprueba el CRC → releer y comparar byte
a byte → arrancar el firmware. Opciones: `--info`, `--no-verify`, `--no-boot`.

Sin `sudo`, crea `/etc/udev/rules.d/45-openpilot.rules` con
`SUBSYSTEM=="hidraw", ATTRS{idVendor}=="20a0", MODE="0666"` y reconecta la placa.

## Por qué hay un hex "fixed"

El `betaflight_3.2.5_CC3D_OPBL.hex` **oficial no sirve con el bootloader de OpenPilot**: está
enlazado en `0x08000000` (vector de reset `0x08012A5D`, punteros a cadenas con base `0x08000000`).
Causa: en `make/mcu/STM32F1.mk` de la v3.2.5, la línea `LD_SCRIPT = ..._128k.ld` va después
del `ifeq ($(OPBL),yes)` y pisa el linker script `_opbl.ld`. El script rechaza ese hex.

`betaflight_3.2.5_CC3D_OPBL_fixed.hex` está compilado desde el tag `v3.2.5` con
`betaflight_3.2.5_opbl_linker.patch`:

```bash
git clone --depth 1 --branch v3.2.5 https://github.com/betaflight/betaflight.git
cd betaflight && git apply betaflight_3.2.5_opbl_linker.patch
make CC3D_OPBL ARM_SDK_PREFIX=arm-none-eabi- GCC_REQUIRED_VERSION=13.2.1 EXTRA_FLAGS="-fcommon"
```

Resultado: enlazado en `0x08003000`, 114 289 bytes, config en `0x0801F800`.

## Limitaciones (léelas)

- **Probado en una CC3D real** (bootloader v4, tipo 0x04 rev 2) el 16/12/2026: `--info`,
  borrado, escritura, CRC y verificación byte a byte correctos. **Pero el hex `_fixed` no
  arranca**: tras flashear solo reaparece el bootloader (`20a0:415b`), nunca Betaflight
  (`0483:5740`). Se sospecha del build con GCC 13; en investigación. Antes
  se probó contra un simulador del bootloader escrito a partir de `op_dfu.c` de LibrePilot.
  Solo se ha probado en Linux.
- El hex está compilado con GCC 13.2 (`-fcommon`), no con el GCC 6.3 que usaba Betaflight 3.2.5.
- El riesgo es bajo: el bootloader de OpenPilot no se toca. Si el firmware no arranca, se
  vuelve a flashear con el mismo script (o se vuelve a LibrePilot).
- El target CC3D_OPBL quita respecto a CC3D: passthrough BLHeli, barómetro, sonar, CRSF,
  SUMD/SUMH/XBUS y softserial en las entradas 2/3.
- Betaflight Configurator no puede flashear esta placa mientras tenga el bootloader de
  OpenPilot: las actualizaciones se hacen con este script.

Protocolo: LibrePilot `flight/libraries/op_dfu.c` (bootloader) y OpenPilot
`ground/openpilotgcs/src/plugins/uploader/op_dfu.cpp` (GCS). GPLv3.

## Archivos en este repo

- `opdfu_flash.py`: la herramienta.
- `test_sim_bootloader.py`: prueba contra un bootloader simulado, sin placa:
  `python3 test_sim_bootloader.py ../../firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex`
- `betaflight_3.2.5_opbl_linker.patch`: el parche para compilar el hex.
- El hex está en [firmware/](../../firmware/).
