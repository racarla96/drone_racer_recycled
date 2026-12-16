# Guía de flasheo: de cero a Betaflight 3.2.5 configurado

Pasos para dejar una CC3D con Betaflight 3.2.5 y la configuración de este dron, desde un PC
con **Linux** (probado en Ubuntu). Al final hay notas para Windows.

**Estado (16/12/2026):**
- **Vía principal: flasheo por serie** del hex `CC3D` oficial (paso 3). Quita el bootloader de
  OpenPilot. **Pendiente de probar** en la placa.
- **Vía OPBL (paso 4): no funciona por ahora.** `opdfu_flash.py` escribe y verifica bien en
  la placa real, pero el hex `_fixed` no arranca Betaflight (solo reaparece el bootloader
  `20a0:415b`, nunca `0483:5740`). Causa sin aclarar.
- Pasos 5 a 7 sin probar.

## 0. Qué hace falta

- La CC3D, **sin batería** y sin hélices. Solo cable USB.
- Un cable micro-USB **de datos** (muchos solo cargan).
- Para la vía serie: un **adaptador USB-serie de 3,3 V** (FTDI, CP2102, CH340...), un cable
  JST-SH de 4 pines para el puerto Main y `stm32flash` (`sudo apt install stm32flash`).
- Este repo clonado. Si lo clonas desde cero: el repo usa formato SHA-256, `git clone`
  funciona normal, pero si haces `git init` a mano usa `--object-format=sha256`.
- Python 3 (sin librerías extra).

## 1. Instalar Betaflight Configurator 10.8.0

Es la última versión que conecta con Betaflight 3.2.5 (desde la 10.9.0 exige API 1.41 y no
conecta). Descarga en
https://github.com/betaflight/betaflight-configurator/releases/tag/10.8.0

- En Linux usa la versión **portable** (`betaflight-configurator_10.8.0_linux64-portable.zip`):
  descomprime y ejecuta `./betaflight-configurator`.
- El `.deb` **no se instala** en Ubuntu/Debian recientes: depende de `libgconf-2-4`, que ya
  no existe. Si lo intentaste y quedó a medio instalar:
  `sudo dpkg --remove --force-remove-reinstreq betaflight-configurator`
- Los mensajes `ERROR:sandbox_linux`, `cert_verify_proc`, `GetVSyncParameters` o `bus.cc`
  al arrancar son avisos de Chromium y no afectan.
- No hace falta ejecutarlo con `sudo`.

## 2. Permisos del puerto serie (Linux)

Betaflight aparece como `/dev/ttyACM0`, que es de `root:dialout`.

```
sudo usermod -aG dialout $USER     # luego cerrar sesión y volver a entrar
groups                             # debe salir dialout
```

Para probar sin cerrar sesión: `sudo chmod 666 /dev/ttyACM0` (se pierde al desconectar).

Si ModemManager está activo puede apropiarse del puerto: `sudo systemctl stop ModemManager`
mientras trabajas.

## 3. Flashear por serie con BOOT0 (vía principal)

**Pendiente de probar en la placa.**

Se escribe el hex `CC3D` oficial (`firmware/betaflight_3.2.5_CC3D.hex`) con el bootloader de
fábrica del STM32, que en el F103 solo funciona por la UART1 (puerto Main). Consecuencias:

- **Borra el bootloader de OpenPilot.** Volver a LibrePilot exige reinstalar su bootloader
  por serie o con un ST-Link.
- Las futuras actualizaciones también serán por serie con BOOT0 (no por USB).
- A cambio se usa el firmware oficial sin recompilar, con todo lo que el OPBL quitaba
  (passthrough BLHeli, más receptores serie).
- El hex `CC3D` ocupa unos 128 KB (128 208 bytes de datos): no cabe con el bootloader de OpenPilot, así que
  `opdfu_flash.py` lo rechaza.

### Conexión

| Adaptador USB-serie (3,3 V) | Puerto Main de la CC3D |
|---|---|
| GND | Pin 1 (negro) GND |
| RX | Pin 3 (azul) TX, PA9 |
| TX | Pin 4 (naranja) RX, PA10 |
| VCC | **No conectar** (la placa se alimenta por USB) |

### Pasos

1. Conecta el adaptador al PC y al puerto Main como en la tabla. Comprueba su puerto:
   `ls /dev/ttyUSB*` (normalmente `/dev/ttyUSB0`).
2. Puentea los pads **SBL / BOOT0** de la CC3D y, con el puente puesto, conecta el USB de la
   placa. Arranca en el bootloader de ST (el LED no parpadea como siempre).
3. Comprueba que responde:
   ```
   stm32flash /dev/ttyUSB0
   ```
   Debe identificar un STM32F10x medium-density (128 KB).
4. Si la flash está protegida contra lectura (el comando anterior o la escritura dan error de
   protección), quítala. **Esto borra toda la flash**:
   ```
   stm32flash -u /dev/ttyUSB0
   ```
   y vuelve a conectar el USB con el puente puesto.
5. Escribe, verifica y arranca:
   ```
   stm32flash -w firmware/betaflight_3.2.5_CC3D.hex -v -g 0x0 /dev/ttyUSB0
   ```
6. Quita el puente BOOT0, desconecta el adaptador y reconecta el USB. Betaflight debe aparecer
   como `/dev/ttyACM0` (`lsusb`: `0483:5740`).

También se puede hacer desde el Configurator (*Firmware Flasher* → **Load Firmware [Local]**,
puerto del adaptador, *Manual baud rate* 115200, *Full chip erase*), pero `stm32flash` da más
información si algo falla.

## 4. Vía alternativa: bootloader de OpenPilot (no funciona por ahora)

**No usar de momento.** La herramienta [tools/opdfu](../tools/opdfu/) escribe y verifica bien
el hex `firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex` en la placa real, pero Betaflight no
arranca después: solo reaparece el bootloader. La causa no está aclarada. Se documenta por si
se resuelve, porque esta vía conserva el bootloader de OpenPilot y permite flashear por USB.

Para saber si una placa tiene el bootloader de OpenPilot (solo lee, no escribe nada):

```
cd tools/opdfu
sudo python3 opdfu_flash.py --info
```

El script pide desconectar y reconectar el USB: el bootloader solo está activo **unos 6
segundos** tras enchufar. Salida con una CC3D con OPBL (probado en la placa real):

```
Detectada en /dev/hidraw1 (PID 415b).
Bootloader v4, placa tipo 0x04 rev 2, 118684 bytes para firmware, CRC actual 0x........
Estado: DFUidle
```

Flasheo (escritura probada, arranque **no**):

```
sudo python3 opdfu_flash.py ../../firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex
```

El `CC3D_OPBL.hex` oficial de la release 3.2.5 está mal enlazado y el script lo rechaza (ver
[firmware/README.md](../firmware/README.md)). Detalles en
[tools/opdfu/README.md](../tools/opdfu/README.md).

## 5. Conectar el Configurator

Abre el Configurator 10.8.0, elige `/dev/ttyACM0` (si solo sale "Manual Selection",
desconecta y reconecta la placa con el Configurator abierto, o escribe la ruta a mano) y
pulsa **Connect**. Debe mostrar Betaflight 3.2.5, API 1.36, placa CC3D.

En la pestaña **Setup**, calibra el acelerómetro con la placa plana.

## 6. Configurar por CLI

Pestaña **CLI**: primero guarda una copia con `diff`, después pega el bloque de
[configuracion-cli.md](configuracion-cli.md). Resumen de lo que hace:

```
feature -RX_PPM
feature RX_PARALLEL_PWM
resource PWM 1 B04
resource PWM 2 B05
resource PWM 3 B00
resource PWM 4 B01
resource PWM 5 A00
resource PWM 6 A01
resource MOTOR 5 NONE
resource MOTOR 6 NONE
resource ADC_BATT A02
set battery_meter = ADC
set vbat_scale = 110
set vbat_max_cell_voltage = 43
set vbat_warning_cell_voltage = 35
set vbat_min_cell_voltage = 33
set vbat_cutoff_percent = 70
save
```

Es decir: receptor PWM paralelo con CH1 en Out5 y CH2-CH6 en S2-S6, y VBAT en Out6 (PA2)
con divisor 10 kΩ / 1 kΩ. El cableado está en [cableado.md](cableado.md).

## 7. Comprobaciones (sin hélices)

- `resource` en la CLI: cada pin aparece una sola vez (ver la lista en
  [configuracion-cli.md](configuracion-cli.md)).
- **Receiver**: los 6 canales se mueven con la emisora y en su orden. Ajusta `map` si
  alabeo/cabeceo/gas/guiñada no coinciden.
- **Motors**: con la batería puesta y sin hélices, cada motor gira en su posición y sentido.
- **Power/Setup**: el voltaje coincide con un multímetro; si no, ajusta `vbat_scale`.

## Notas para Windows

- El `.zip` o el instalador de Configurator 10.8.0 para Windows funciona; el puerto sale
  como `COMx`. Si no aparece, instala el driver VCP de ST.
- La vía serie funciona igual desde el Configurator en Windows (puerto `COMx` del adaptador).
  `stm32flash` también existe para Windows.
- `opdfu_flash.py` usa `/dev/hidraw*` y **solo funciona en Linux**.
