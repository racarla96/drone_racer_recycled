# drone_racer_recycled

Documentación de un quad de carreras reciclado con una controladora **CC3D**
(OpenPilot CopterControl 3D, STM32F103, 128 KB de flash) y **Betaflight 3.2.5**.

## Resumen

| Elemento | Valor |
|---|---|
| Controladora | CC3D (STM32F103CB, MPU6000 por SPI, flash M25P16) |
| Firmware | Betaflight **3.2.5** (última con target CC3D; API MSP 1.36). Hex oficial `firmware/betaflight_3.2.5_CC3D.hex`, flasheado por serie (sin el bootloader de OpenPilot) |
| Configurator | **10.8.0** recomendado (10.5.1 y 10.2.0 también valen). Desde 10.9.0 exige API 1.41 (BF 4.0) y **no conecta** |
| Bastidor | Quad X, 4 motores |
| Radio | Receptor PWM paralelo de 6 canales |
| Batería | Solo se mide el voltaje (VBAT); sin sensor de corriente |
| Buzzer | No |

## Documentos

- [docs/opciones-firmware.md](docs/opciones-firmware.md): comparativa de firmwares para la CC3D (LibrePilot, Betaflight, fork propio, otros proyectos) y recomendación.
- [docs/flasheo.md](docs/flasheo.md): **guía paso a paso** para instalar el Configurator, flashear Betaflight 3.2.5 (con el bootloader de OpenPilot o por serie) y configurar el dron.
- [docs/pinout.md](docs/pinout.md): conectores de la CC3D, pines del micro, timers y ADC.
- [docs/cableado.md](docs/cableado.md): cómo cablear motores, receptor, divisor de VBAT en este dron, y qué cambiar si el receptor ya está conectado en S1-S6.
- [docs/configuracion-cli.md](docs/configuracion-cli.md): comandos CLI de Betaflight 3.2.5 para esta configuración.
- [docs/verificacion-bf-3.2.5.md](docs/verificacion-bf-3.2.5.md): lo comprobado en el código fuente de Betaflight 3.2.5 y por qué el cableado es así.
- [firmware/](firmware/): hex de Betaflight 3.2.5 (CC3D oficial y CC3D_OPBL corregido), con origen y SHA-256.
- [tools/opdfu/](tools/opdfu/): flasheador en Python por el bootloader de OpenPilot (como LibrePilot GCS).
- [tools/msp/](tools/msp/): cliente MSP v1 mínimo en Python para leer datos de la placa por USB.

## Estado

| Parte | Estado |
|---|---|
| Motores M1-M4 en Out1-Out4 | Configuración por defecto de BF |
| Receptor PWM: CH1 en Out5, CH2-CH6 en S2-S6 | Remapeo con `resource PWM`, **sin probar en la placa** |
| VBAT en Out6 (PA2) | **Sin probar en la placa** |
| Script MSP | **Sin probar en la placa** |
| Flasheo por serie del hex CC3D oficial | **Pendiente de probar** |
| Flasheador opdfu | **Probado en la placa** (escritura y verificación correctas) |
| Hex OPBL corregido | **No arranca** en la placa: se escribe bien pero Betaflight no inicia. En investigación |

## Fuentes

- Manual de la CC3D (OpenPilot wiki): https://opwiki.readthedocs.io/en/latest/user_manual/cc3d/cc3d.html
- Código de Betaflight 3.2.5: https://github.com/betaflight/betaflight/tree/v3.2.5
  (en especial `src/main/target/CC3D/target.c` y `target.h`).
