# Qué firmware usar en la CC3D: comparativa y recomendación

Fecha: 2026-12-16. Datos comprobados en los repositorios oficiales (código y
tags) ese mismo día, salvo donde se indica.

## Requisitos del dron

- CC3D (STM32F103CB: Cortex-M3 a 72 MHz, 128 KB de flash, 20 KB de RAM).
- Quad X, 4 motores en Out1-Out4, receptor PWM paralelo.
- Seguridad: medir **solo VBAT** y, con batería baja, **limitar el gas** para
  obligar a aterrizar.
- Hoy la placa tiene el bootloader de OpenPilot (OPBL). No hay adaptador
  USB-serie todavía.

## Resumen

| Opción | ¿Cumple VBAT + limitar gas? | Esfuerzo | Riesgo | Mantenimiento upstream |
|---|---|---|---|---|
| 1. LibrePilot tal cual | **No** en la CC3D | Muy bajo | Bajo | Parado desde 2019 |
| 2a. Betaflight 3.2.5, hex CC3D oficial por serie | **Sí** (`vbat_cutoff_percent`) | Bajo (adaptador de ~3 €) | Bajo | Parado (2018), pero es código muy probado |
| 2b. Seguir depurando Betaflight OPBL | Sí | Medio, sin fecha | Medio | Igual que 2a |
| 3. Firmware propio (fork) | Lo que se programe | Alto o muy alto | Alto | Todo a cargo nuestro |
| 4. Otro proyecto activo para F1 | No hay ninguno | — | — | — |

**Recomendación: opción 2a.** Betaflight 3.2.5 ya hace exactamente lo que se
pide (mide VBAT y, al llegar a voltaje crítico, baja el gas de forma gradual
hasta el porcentaje configurado), y el hex oficial para CC3D no depende del
bootloader de OpenPilot, que es justo lo que falla. Solo hace falta un
adaptador USB-serie de 3,3 V (CP2102, CH340 o FTDI; unos 3 €) o, en su lugar,
un ST-Link por SWD. Si más adelante se quiere añadir algo (por ejemplo, un
aterrizaje automático más elaborado), se parte de ese mismo código como un
fork pequeño de Betaflight 3.2.5, no de una mezcla de tres proyectos.

## 1. LibrePilot tal cual

- Última versión estable: **16.09** (diciembre de 2016). La rama `next` tiene
  su último commit el **2019-02-21**. No hay versiones posteriores.
- En la CC3D (target `coptercontrol`) **no hay módulo de batería**. El
  Makefile del firmware solo incluye Attitude, Stabilization, Actuator,
  Receiver, ManualControl, FirmwareIAP, Telemetry y opcionales (CameraStab,
  GPS, TxPID, OSD, puentes MSP/MAVLink). El ADC de la placa solo está mapeado
  a los giróscopos analógicos de la CC antigua y al sensor de temperatura.
- El módulo `Battery` (con alarmas y acciones de batería baja) solo se compila
  para placas F3/F4: Revolution, Revo Nano, Sparky2, SPRacingF3/F3EVO, CCF3D,
  PikoBLX, TinyFish, etc.
- Ventaja: arranca y levanta el USB en esta placa, y el GCS funciona.
- Para tener VBAT habría que portar el módulo `Battery` a la CC3D y añadir el
  canal de ADC, en un firmware que ya va muy justo de flash y RAM. Eso ya es,
  en la práctica, la opción 3.

**Conclusión:** sirve para volar, pero **no cumple el requisito de batería**.

## 2. Betaflight 3.2.5

Es la última versión con target CC3D oficial (desde 3.3.0 está en
`UNSUPPORTED_TARGETS`).

Lo que ya hace con la batería (comprobado en `src/main/sensors/battery.c` y
`src/main/fc/fc_rc.c` del tag v3.2.5):

- Estados WARNING (`vbat_warning_cell_voltage`, por defecto 3,5 V/celda) y
  CRITICAL (`vbat_min_cell_voltage`, por defecto 3,3 V/celda).
- Al pasar a CRITICAL, si `vbat_cutoff_percent` < 100, activa el **limitador
  de gas (LVC)**: durante 10 s baja el gas máximo de forma lineal desde el 100 %
  hasta el porcentaje configurado, y lo deja ahí. Con, por ejemplo, 70 %, el
  dron ya no puede mantener vuelo agresivo y hay que aterrizar.
- No hay aterrizaje automático: el piloto sigue mandando, solo que con el gas
  recortado. La configuración ya está en
  [configuracion-cli.md](configuracion-cli.md).

Límites de la F1 en 3.2.5: sin DShot (sí Oneshot125/42 y Multishot), sin
filtro notch dinámico, giro a 1 kHz por defecto (máximo unos 2,67 kHz).

### 2a. Hex CC3D oficial por serie (recomendada)

- Se flashea por el puerto Main (UART1) con BOOT0 puenteado, con `stm32flash`
  o el Configurator. Borra el bootloader de OpenPilot, y a partir de ahí se
  actualiza con el bootloader propio del STM32.
- Tamaño: el firmware ocupa unos 111 KB de los 126 KB disponibles sin OPBL.
  Quedan unos 15 KB libres, que dan margen para un parche pequeño si algún
  día hace falta.
- Necesita: adaptador USB-serie de **3,3 V** (CP2102, CH340 o FTDI), o un
  ST-Link V2 por los pads SWD de la placa. Alternativa sin comprar nada: usar
  una Raspberry Pi (UART en GPIO14/15) o un Arduino con el micro en reset como
  puente serie.
- Guía paso a paso: [flasheo.md](flasheo.md).

### 2b. Seguir con el hex OPBL

- El hex corregido (enlazado en 0x08003000) se escribe y se verifica bien,
  salta desde el bootloader y el LED parpadea, pero Betaflight **no
  re-enumera el USB** (ni con un pulso de 1 s o 5 s en D+ al arrancar).
- La causa no se conoce. Depurarlo bien pide ver qué hace el micro (SWD con
  ST-Link o la consola por UART), es decir, el mismo hardware extra que la
  opción 2a. Con ese hardware, 2a es directa y 2b sigue siendo una
  investigación sin fecha.
- Solo tiene sentido si es imprescindible conservar el bootloader de
  OpenPilot (por ejemplo, para volver a LibrePilot sin adaptador).

## 3. Firmware propio a partir de LibrePilot, Cleanflight y Betaflight

**Licencias.** Los tres son GPL v3 (Cleanflight y Betaflight vienen de
Baseflight/MultiWii, GPL v3; LibrePilot, de OpenPilot, GPL v3). Se pueden
combinar si el resultado se distribuye como GPL v3 con su código fuente y se
conservan los avisos de copyright.

**Arquitectura.** No son mezclables pieza a pieza de forma razonable:

- LibrePilot usa FreeRTOS, objetos UAVObject y su propio GCS.
- Cleanflight 2.x y Betaflight 3.x comparten base (bucle sin RTOS, CLI, MSP,
  parameter groups) y el mismo Configurator.

Mezclar las dos familias es reescribir una de ellas. Un "firmware propio"
realista sería un **fork de Betaflight 3.2.5** con cambios concretos.

**Esfuerzo y riesgo.**

| Alcance | Esfuerzo estimado | Riesgo |
|---|---|---|
| Fork de BF 3.2.5 con un parche pequeño (p. ej. aterrizaje con rampa de gas al llegar a voltaje crítico) | Días | Bajo-medio: cambios acotados, el resto es código probado |
| Portar `Battery` a LibrePilot CC3D | 1-3 semanas | Medio: flash y RAM al límite, GCS a tocar |
| Fusión de partes de los tres proyectos | Meses | Alto: estabilización, failsafe y mezclador hay que volver a validarlos en vuelo |

Riesgo clave: en un dron, un fallo en el failsafe o en el mezclador es un
riesgo físico. Cuanto menos código propio, mejor. La F1 además no tiene FPU,
así que el código nuevo debe evitar coma flotante en el bucle rápido.

**Conclusión:** solo merece la pena como fork pequeño de BF 3.2.5, y solo si
el limitador de gas que ya trae no basta.

## 4. ¿Alguien soporta todavía la CC3D o MCUs F1?

Ninguno activo. Lo comprobado:

| Proyecto | Último soporte CC3D/F1 | Estado hoy |
|---|---|---|
| Betaflight | 3.2.5 (feb. 2018) | Activo (versiones 2026.12.x), solo F4/F7/H7 y similares |
| Cleanflight | 2.1.0 (jul. 2017); 1.x también | Sin desarrollo |
| INAV | **1.7.3** (sep. 2017); en 1.8 el target CC3D ya está desactivado | Activo (9.x), sin F1. Además está orientado a GPS y navegación, no a carreras |
| LibrePilot | 16.09 (dic. 2016), `next` hasta 2019 | Sin desarrollo. CC3D sin batería |
| dRonin | **Nunca soportó CC3D** en su árbol actual (targets: Sparky, Revolution, Seppuku, Lux, etc.) | Última versión Release-20180729, último commit en 2021 |
| EmuFlight, KISS, ArduPilot, PX4 | No soportan F1 | Activos en F4 o superior |
| Forks de BF en GitHub (zdar, c3n, HefnySco…) | Copias antiguas sin trabajo propio relevante para F1 | Sin mantenimiento |

Proyectos activos para **otros MCUs baratos**, por si en el futuro se cambia
la placa:

- **madflight** (v2.4.3, último commit en noviembre de 2026): biblioteca
  Arduino/PlatformIO para ESP32, ESP32-S3, RP2040, RP2350 y STM32 (placa por
  defecto: Black Pill **F411**). No soporta F1.
- **ESP-FC** (v0.3.0-RC1): firmware para ESP32 y RP2040 compatible con el
  Configurator de Betaflight.
- Una controladora F405/F411 nueva cuesta unos 20-30 € y corre Betaflight o
  INAV actuales, con DShot, OSD y soporte. Es la salida si algún día la CC3D se
  queda corta.

## Siguientes pasos propuestos

1. Conseguir un adaptador USB-serie de 3,3 V (o un ST-Link V2).
2. Flashear `firmware/betaflight_3.2.5_CC3D.hex` por serie siguiendo
   [flasheo.md](flasheo.md).
3. Aplicar la CLI de [configuracion-cli.md](configuracion-cli.md) y probar
   el VBAT y el limitador con una fuente regulable antes de volar.

## Fuentes

- Betaflight v3.2.5: `src/main/sensors/battery.c`, `src/main/fc/fc_rc.c`,
  `src/main/fc/settings.c`, `src/main/target/link/stm32_flash_f103_128k*.ld`
  (https://github.com/betaflight/betaflight/tree/v3.2.5).
- LibrePilot: `flight/targets/boards/coptercontrol/firmware/Makefile` y
  `pios_board.h` en los tags 16.09 y `next`
  (https://github.com/librepilot/LibrePilot), y
  https://en.wikipedia.org/wiki/LibrePilot.
- dRonin: https://github.com/d-ronin/dRonin (tags y `flight/targets`).
- INAV: https://github.com/iNavFlight/inav (tags 1.7.3, 1.8, 1.9.x).
- madflight: https://github.com/qqqlab/madflight. ESP-FC:
  https://github.com/rtlopez/esp-fc.
