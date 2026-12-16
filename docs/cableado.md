# Cableado del dron

Quad X con 4 motores, receptor PWM paralelo de 6 canales, medida de voltaje de batería y
buzzer. Ver [pinout.md](pinout.md) para el detalle de cada conector.

> **Importante: el receptor no va en S1-S6.** En Betaflight 3.2.5 el target CC3D quitó S1
> (PB6) de las entradas PWM, porque comparte timer (TIM4) con los motores 1-3 y eso rompe la
> lectura con ESC OneShot. Las 6 entradas PWM por defecto son **S2, S3, S4, S5, S6 y Out5**.
> Detalle en [verificacion-bf-3.2.5.md](verificacion-bf-3.2.5.md).

## Tabla resumen

| Función | Dónde se conecta | Pin STM32 | Timer / periférico | Recurso BF | Estado |
|---|---|---|---|---|---|
| Motor 1 | Out1 | PB9 | TIM4 CH4 | `MOTOR 1` (defecto) | |
| Motor 2 | Out2 | PB8 | TIM4 CH3 | `MOTOR 2` (defecto) | |
| Motor 3 | Out3 | PB7 | TIM4 CH2 | `MOTOR 3` (defecto) | |
| Motor 4 | Out4 | PA8 | TIM1 CH1 | `MOTOR 4` (defecto) | |
| Radio CH1 | Receptor S2 (azul, pin 4) | PB5 | TIM3 CH2 | `PWM 1` (defecto) | Sin probar |
| Radio CH2 | Receptor S3 (amarillo, pin 5) | PB0 | TIM3 CH3 | `PWM 2` (defecto) | Sin probar |
| Radio CH3 | Receptor S4 (verde, pin 6) | PB1 | TIM3 CH4 | `PWM 3` (defecto) | Sin probar |
| Radio CH4 | Receptor S5 (naranja, pin 7) | PA0 | TIM2 CH1 | `PWM 4` (defecto) | Sin probar |
| Radio CH5 | Receptor S6 (morado, pin 8) | PA1 | TIM2 CH2 | `PWM 5` (defecto) | Sin probar |
| Radio CH6 | Out5, pin de señal | PB4 | TIM3 CH1 | `PWM 6` (defecto) | Sin probar |
| VBAT | Out6, pin de señal, con divisor | PA2 | ADC1 canal 2 | `ADC_BATT A02` | Sin probar |
| Buzzer | Receptor S1 (blanco, pin 3), con transistor | PB6 | GPIO | `BEEPER B06` | Sin probar |
| Libre | Main | PA9 / PA10 | UART1 | | |
| Libre | Flexi | PB10 / PB11 | UART3 / I2C2 | | |

Timers: las entradas usan TIM2 y TIM3; los motores usan TIM4 y TIM1. No comparten ninguno.

## Motores

ESC a Out1-Out4 respetando la disposición de la tira: exterior GND, centro VCC, interior
señal. El orden y el sentido de giro son los del quad X de Betaflight (ver la pestaña
Motors del Configurator).

- Basta con que **un** ESC alimente la placa por el pin central (su BEC). Si hay problemas
  con varios BEC en paralelo, se saca el cable rojo de los demás conectores y se aísla.
- BF 3.2.5 usa **OneShot125** por defecto en F1. Si los ESC no lo soportan:
  `set motor_pwm_protocol = OFF` (en 3.2.5 "OFF" significa PWM estándar).

## Receptor

Con el cable de 8 pines de la placa:

| Cable CC3D | Receptor |
|---|---|
| Negro (pin 1) GND | GND |
| Rojo (pin 2) VCC | + (alimentación del receptor) |
| Blanco (pin 3) S1 | **No va al receptor**: se usa para el buzzer |
| Azul (pin 4) S2 | CH1 |
| Amarillo (pin 5) S3 | CH2 |
| Verde (pin 6) S4 | CH3 |
| Naranja (pin 7) S5 | CH4 |
| Morado (pin 8) S6 | CH5 |

CH6 del receptor va al **pin de señal (interior) de Out5**, con un cable aparte.
La masa ya es común con la del conector del receptor.

- El VCC del conector es el raíl sin regular de la placa (normalmente los 5 V del BEC del
  ESC). Comprobar que el receptor lo admite.
- El orden de los canales (qué canal es alabeo, cabeceo, gas, guiñada) depende de la emisora.
  Se ajusta en Betaflight con `map` (por defecto `AETR1234`), no recableando.

## Medida de batería (VBAT)

La CC3D **no tiene divisor de tensión** en ninguna entrada. El ADC del STM32 mide como
máximo 3,3 V, así que la batería **siempre** debe pasar por un divisor.

```
 Batería + ──[ R1 = 10 kΩ ]──┬──> Out6 señal (PA2, pin interior)
                             │
                        [ R2 = 1 kΩ ]
                             │
 Batería − ──────────────────┴──> Out6 GND (pin exterior)
```

- Con 10 kΩ / 1 kΩ (relación 11:1) el valor por defecto `vbat_scale = 110` ya es el
  correcto. Una 4S llena (16,8 V) da 1,53 V en el pin; el límite teórico serían 36 V.
- Un condensador de 100 nF entre PA2 y GND filtra el ruido de los motores (opcional).
- **No** conectar nada al pin central (VCC) de Out6: es el raíl de alimentación de la placa.
- Después de configurar, comparar con un multímetro y ajustar `vbat_scale` si hace falta.

## Buzzer

El pin del micro da 3,3 V y pocos mA, así que el buzzer va con un transistor NPN
(BC547, 2N2222, S8050...) o se usa un buzzer con driver integrado.

```
 VCC (rojo, pin 2 del conector receptor) ──> Buzzer +
                                             Buzzer − ──> Colector NPN
 S1 (blanco, pin 3, PB6) ──[ 1 kΩ ]──> Base NPN
 GND (negro, pin 1) ──────────────────> Emisor NPN
```

- Usar un buzzer **activo** (pita con tensión continua) del voltaje del raíl (5 V normalmente).
- Si es un buzzer magnético, poner un diodo (1N4148) en antiparalelo con el buzzer.
- Con este montaje el pin tiene que estar a nivel alto para pitar, así que en Betaflight hay
  que poner `beeper_inversion = ON` y `beeper_od = OFF` (ver
  [configuracion-cli.md](configuracion-cli.md)).

### Por qué el buzzer va en S1 y no en Out5

Out5 (PB4) es la sexta entrada PWM por defecto de BF 3.2.5 y la necesita el CH6 del receptor.
S1 (PB6) no se puede usar como entrada de radio con los motores en TIM4, pero sí como salida
digital normal, que es lo que necesita el buzzer. Alternativa si se prefiere: el Flexi
(PB10 o PB11) con `resource BEEPER B10`.
