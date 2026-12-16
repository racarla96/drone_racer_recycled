# Verificación en el código de Betaflight 3.2.5

Comprobado leyendo el código de la etiqueta
[`v3.2.5`](https://github.com/betaflight/betaflight/tree/v3.2.5) (diciembre de 2026).
No sustituye a probarlo en la placa.

## 1. Las entradas PWM del receptor no son S1-S6

[`target/CC3D/target.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/target/CC3D/target.c)
define esta tabla de timers (en este orden):

| # | Pin | Timer | Uso |
|---|---|---|---|
| 1 | PB5 | TIM3 CH2 | `TIM_USE_PWM` (S2) |
| 2 | PB0 | TIM3 CH3 | `TIM_USE_PWM` (S3) |
| 3 | PB1 | TIM3 CH4 | `TIM_USE_PWM` (S4) |
| 4 | PA0 | TIM2 CH1 | `TIM_USE_PWM` (S5) |
| 5 | PA1 | TIM2 CH2 | `TIM_USE_PWM`, `TIM_USE_PPM` (S6) |
| 6 | PB4 | TIM3 CH1 | `TIM_USE_PWM` (Out5) |
| 7 | PB9 | TIM4 CH4 | `TIM_USE_MOTOR` (Out1) |
| 8 | PB8 | TIM4 CH3 | `TIM_USE_MOTOR` (Out2) |
| 9 | PB7 | TIM4 CH2 | `TIM_USE_MOTOR` (Out3) |
| 10 | PA8 | TIM1 CH1 | `TIM_USE_MOTOR` (Out4) |
| 11 | PB6 | TIM4 CH1 | `TIM_USE_MOTOR` (S1) |
| 12 | PA2 | TIM2 CH3 | `TIM_USE_MOTOR` (Out6) |

La línea de PB6 como entrada está comentada con la nota *"Moved to allow Parallel PWM with
proper ESC"*, y PB4 pasó de motor a entrada.

`pgResetFn_pwmConfig` en
[`fc/config.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/fc/config.c)
asigna `PWM 1..6` a las entradas con `TIM_USE_PWM` en el orden de la tabla, y
`pgResetFn_motorConfig` en
[`flight/mixer.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/flight/mixer.c)
hace lo mismo con los motores. Resultado por defecto:

- Entradas PWM 1-6: **S2, S3, S4, S5, S6, Out5**.
- Motores 1-6: Out1, Out2, Out3, Out4, S1, Out6.

## 2. Por qué no se puede usar S1 como entrada

`pwmRxInit` ([`drivers/rx_pwm.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/drivers/rx_pwm.c))
configura el timer de cada entrada a 1 MHz con periodo 0x10000 para medir pulsos. Los
motores 1-3 están en TIM4 y lo configuran con otra frecuencia y periodo (OneShot125 por
defecto). Un mismo timer no puede tener las dos configuraciones, así que una entrada en PB6
(TIM4 CH1) daría lecturas erróneas. `resource PWM 1 B06` es posible en la CLI, pero no
funcionaría bien.

Con el cableado elegido, las entradas usan solo **TIM2 y TIM3** y los motores **TIM4 y TIM1**:
no hay choque.

## 3. VBAT se puede mover a PA2

- La CLI tiene el recurso `ADC_BATT` (tabla `resourceTable` en
  [`fc/cli.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/fc/cli.c)),
  que acepta cualquier pin.
- [`drivers/adc_stm32f10x.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/drivers/adc_stm32f10x.c)
  tiene PA2 como `ADC_Channel_2`.
- En `fc_init.c` el ADC de batería solo se activa si `battery_meter = ADC`
  (por defecto `NONE`), y `adcInit` pone el pin en modo analógico.
- El pin por defecto de VBAT es PA0, que en este montaje es la entrada CH4: **hay que
  moverlo** o el ADC estropearía esa entrada.
- PA2 es el motor 6 por defecto, pero con un quad solo se inicializan 4 motores
  (`motorCount`), así que no se toca. Aun así se libera con `resource MOTOR 6 NONE`.
- `validateAndFixConfig` con `RX_PARALLEL_PWM` en F1 fuerza el sensor de corriente por ADC
  a `NONE` y quita `RSSI_ADC` y `SOFTSERIAL`, pero **no** toca la medida de voltaje.

## 4. El buzzer se puede mover a cualquier pin

- La CLI tiene el recurso `BEEPER` (pin por defecto PA15, que en la CC3D no sale a ningún
  conector).
- `beeperInit` ([`drivers/sound_beeper.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/drivers/sound_beeper.c))
  lo usa como GPIO normal, sin timer, así que no choca con nada.
- Por defecto es drenador abierto y activo a nivel bajo
  ([`io/beeper.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/io/beeper.c)).
  Los ajustes `beeper_inversion` y `beeper_od` lo cambian.
- PB4 (Out5) no sirve para el buzzer porque es la entrada PWM 6. Se usa PB6 (S1), libre
  después de `resource MOTOR 5 NONE`.

## 5. Comportamiento con batería baja

[`sensors/battery.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/sensors/battery.c)
pasa por los estados OK, WARNING y CRITICAL según `vbat_warning_cell_voltage` y
`vbat_min_cell_voltage`. En CRITICAL, si `vbat_cutoff_percent` < 100, activa el limitador
(LVC) que baja el gas en 10 segundos hasta ese porcentaje; se aplica en
[`fc/fc_rc.c`](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/fc/fc_rc.c).
No hay aterrizaje automático.

## 6. Otras notas

- `feature RX_PPM` viene activo por defecto en CC3D (`DEFAULT_RX_FEATURE`) y
  `validateAndFixConfig` le da prioridad sobre `RX_PARALLEL_PWM`: hay que quitarlo.
- El arranque de F1 desactiva JTAG (deja SWD), así que PB4 y PA15 quedan como pines normales.
- La CLI avisa con `NOTE: ... already assigned to ...` si un pin ya tiene otro recurso, pero
  no lo impide.
- MSP en 3.2.5 es solo v1 y `USE_RX_MSP` solo se compila con más de 128 KB de flash: en
  CC3D no se puede controlar el dron por MSP (ver [tools/msp](../tools/msp/)).
