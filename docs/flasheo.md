# Guía de flasheo: de cero a Betaflight 3.2.5 configurado

Pasos para dejar una CC3D con Betaflight 3.2.5 y la configuración de este dron, desde un PC
con **Linux** (probado en Ubuntu). Al final hay notas para Windows.

**Estado (16/12/2026):** los pasos 1 a 3 y la **escritura** del paso 4A están probados en la
placa real (CRC y verificación byte a byte correctos). **Problema abierto:** después del
flasheo Betaflight no parece arrancar: solo vuelve a aparecer el bootloader (USB `20a0:415b`)
y nunca el puerto de Betaflight (`0483:5740`). Se sospecha del hex `_fixed` (compilado con
GCC 13) y se está investigando. Los pasos 5 a 7 y el 4B no se han probado.

## 0. Qué hace falta

- La CC3D, **sin batería** y sin hélices. Solo cable USB.
- Un cable micro-USB **de datos** (muchos solo cargan).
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

## 3. Saber qué bootloader tiene la placa

Las CC3D de fábrica, o las que han usado OpenPilot/LibrePilot, tienen el **bootloader de
OpenPilot (OPBL)**. Con él, **Betaflight Configurator no puede flashear la placa**: ese
bootloader habla un protocolo propio por USB HID que solo entienden LibrePilot GCS y
[tools/opdfu](../tools/opdfu/).

Comprobación (solo lee, no escribe nada):

```
cd tools/opdfu
sudo python3 opdfu_flash.py --info
```

El script pide desconectar el USB y volver a conectarlo: el bootloader solo está activo
**unos 6 segundos** después de enchufar, y el script le habla en cuanto aparece. No hace
falta indicar puerto; lo busca solo por el ID USB de OpenPilot (`20a0`).

Salida esperada con una CC3D con OPBL:

```
Hay una placa OpenPilot conectada (/dev/hidraw1), pero está ejecutando su firmware, no el bootloader.
Desconecta el USB...
Esperando al bootloader... conecta ahora la CC3D por USB (60 s).
Detectada en /dev/hidraw1 (PID 415b).
Bootloader v4, placa tipo 0x04 rev 2, 118684 bytes para firmware, CRC actual 0x........
Estado: DFUidle
```

- **Sale eso** → la placa tiene OPBL: sigue en el paso 4A.
- **No detecta nada en 60 s** → la placa no tiene OPBL (o el cable no es de datos): paso 4B.

Para no usar `sudo`, crea `/etc/udev/rules.d/45-openpilot.rules` con
`SUBSYSTEM=="hidraw", ATTRS{idVendor}=="20a0", MODE="0666"` y reconecta la placa.

## 4A. Flashear con el bootloader de OpenPilot (recomendado)

Usa el hex **corregido** `firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex`. El
`CC3D_OPBL.hex` oficial de la release 3.2.5 está mal enlazado y no arranca con este
bootloader (ver [firmware/README.md](../firmware/README.md)); el script lo rechaza.

```
cd tools/opdfu
python3 opdfu_flash.py --dry-run ../../firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex   # revisa el archivo
sudo python3 opdfu_flash.py ../../firmware/betaflight_3.2.5_CC3D_OPBL_fixed.hex
```

Conecta la placa cuando lo pida (si sigue en el bootloader tras `--info`, no hace falta).
El script borra, escribe con una barra "Escribiendo", el bootloader comprueba el CRC, relee
con una barra "Verificando" y arranca el firmware. Debe terminar con:

```
Escritura correcta (CRC 0x9E9EC58B comprobado por el bootloader).
Verificación correcta: la flash coincide byte a byte.
Firmware arrancado. Ya puedes abrir Betaflight Configurator (puerto /dev/ttyACM*).
```

El bootloader de OpenPilot **no se toca**: si algo falla, se repite el flasheo con el mismo
script o se vuelve a LibrePilot GCS.

Más opciones y detalles: [tools/opdfu/README.md](../tools/opdfu/README.md).

## 4B. Alternativa: flashear por serie con BOOT0 (sin OPBL)

Para placas sin bootloader de OpenPilot, o si se quiere el hex `CC3D` normal (sin las
limitaciones del OPBL). **Esto borra el bootloader de OpenPilot**: después ya no se podrá
volver a LibrePilot sin reprogramarlo por serie o SWD.

El STM32F1 no tiene DFU por USB; su bootloader de fábrica solo funciona por serie (UART1):

1. Adaptador USB-serie de 3,3 V conectado al puerto **Main**: TX del adaptador → RX (pin 4,
   naranja), RX del adaptador → TX (pin 3, azul), GND → GND (pin 1). La placa alimentada por
   USB.
2. Puentea los pads **BOOT0** de la placa (o a 3,3 V) y enciende la placa: arranca en el
   bootloader de ST.
3. En el Configurator, *Firmware Flasher*: **Load Firmware [Local]** con
   `firmware/betaflight_3.2.5_CC3D.hex`, elige el puerto del adaptador
   (`/dev/ttyUSB0`), activa *Manual baud rate* (115200), marca *Full chip erase* y
   *Flash Firmware*.
4. Quita el puente BOOT0 y reconecta por USB: Betaflight aparece como `/dev/ttyACM0`.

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
- `opdfu_flash.py` usa `/dev/hidraw*` y **solo funciona en Linux**. LibrePilot GCS espera
  ficheros `.opfw`, no `.hex`, así que no sirve directamente con el hex corregido. En Windows
  lo más sencillo es flashear desde un Linux (otra máquina o un live USB) y volver a Windows
  para el Configurator.
