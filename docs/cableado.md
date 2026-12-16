# Cableado del dron

Quad X con 4 motores, receptor PWM paralelo de 6 canales y medida de voltaje de batería.
Sin buzzer. Ver [pinout.md](pinout.md) para el detalle de cada conector.

> **Importante: S1 no sirve como entrada de radio.** En Betaflight 3.2.5 el target CC3D
> quitó S1 (PB6) de las entradas PWM, porque comparte timer (TIM4) con los motores 1-3 y eso
> rompe la lectura con ESC OneShot. Por eso el CH1 de la radio va a **Out5** (PB4) y el resto
> a S2-S6. Detalle en [verificacion-bf-3.2.5.md](verificacion-bf-3.2.5.md).

## Tabla resumen

| Función | Dónde se conecta | Pin STM32 | Timer / periférico | Recurso BF | Estado |
|---|---|---|---|---|---|
| Motor 1 | Out1 | PB9 | TIM4 CH4 | `MOTOR 1` (defecto) | |
| Motor 2 | Out2 | PB8 | TIM4 CH3 | `MOTOR 2` (defecto) | |
| Motor 3 | Out3 | PB7 | TIM4 CH2 | `MOTOR 3` (defecto) | |
| Motor 4 | Out4 | PA8 | TIM1 CH1 | `MOTOR 4` (defecto) | |
| Radio CH1 | Out5, pin de señal | PB4 | TIM3 CH1 | `PWM 1 B04` | Sin probar |
| Radio CH2 | Receptor S2 (azul, pin 4) | PB5 | TIM3 CH2 | `PWM 2 B05` | Sin probar |
| Radio CH3 | Receptor S3 (amarillo, pin 5) | PB0 | TIM3 CH3 | `PWM 3 B00` | Sin probar |
| Radio CH4 | Receptor S4 (verde, pin 6) | PB1 | TIM3 CH4 | `PWM 4 B01` | Sin probar |
| Radio CH5 | Receptor S5 (naranja, pin 7) | PA0 | TIM2 CH1 | `PWM 5 A00` | Sin probar |
| Radio CH6 | Receptor S6 (morado, pin 8) | PA1 | TIM2 CH2 | `PWM 6 A01` | Sin probar |
| VBAT | Out6, pin de señal, con divisor | PA2 | ADC1 canal 2 | `ADC_BATT A02` | Sin probar |
| Sin uso | Receptor S1 (blanco, pin 3) | PB6 | | | |
| Libre | Main | PA9 / PA10 | UART1 | | |
| Libre | Flexi | PB10 / PB11 | UART3 / I2C2 | | |

Timers: las entradas usan TIM2 y TIM3; los motores usan TIM4 y TIM1. No comparten ninguno.

## Si ya tienes el receptor conectado en S1-S6

Es el caso de este dron (CH1 en S1, CH2 en S2, ..., CH6 en S6). Solo hay que mover **un
cable**:

1. Desconecta del receptor el cable **blanco** (S1) que va a su CH1 y déjalo suelto o aislado.
2. Conecta el CH1 del receptor (solo la señal) al **pin interior de Out5** con un cable
   aparte. La masa ya es común con la del conector del receptor.
3. CH2-CH6 se quedan como están en S2-S6.
4. En la CLI, el bloque de [configuracion-cli.md](configuracion-cli.md) reasigna las
   entradas para que los canales salgan en orden (CH1 = `PWM 1`, etc.).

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
| Blanco (pin 3) S1 | **Sin conectar** |
| Azul (pin 4) S2 | CH2 |
| Amarillo (pin 5) S3 | CH3 |
| Verde (pin 6) S4 | CH4 |
| Naranja (pin 7) S5 | CH5 |
| Morado (pin 8) S6 | CH6 |

CH1 del receptor va al **pin de señal (interior) de Out5**, con un cable aparte.

- El VCC del conector es el raíl sin regular de la placa (normalmente los 5 V del BEC del
  ESC). Comprobar que el receptor lo admite.
- Qué canal es alabeo, cabeceo, gas o guiñada depende de la emisora. Se ajusta en Betaflight
  con `map` (por defecto `AETR1234`), no recableando.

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
- Sin buzzer, el único efecto de la batería baja en vuelo es el limitador de gas
  (`vbat_cutoff_percent`, ver [configuracion-cli.md](configuracion-cli.md)).
