# Pinout de la CC3D

Datos de la placa sacados del manual de OpenPilot
([opwiki](https://opwiki.readthedocs.io/en/latest/user_manual/cc3d/cc3d.html)) y de los
ficheros del target CC3D de Betaflight 3.2.5
([target.c](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/target/CC3D/target.c),
[target.h](https://github.com/betaflight/betaflight/blob/v3.2.5/src/main/target/CC3D/target.h)).

## Alimentación

- Entrada admitida: **4,8 V a 15 V**, por USB, por los conectores de salida (BEC de un ESC)
  o por el conector del receptor. Consumo unos 70 mA.
- Los pines VCC de todos los conectores son el **mismo raíl sin regular**: lo que entra
  por un ESC sale tal cual por el conector del receptor, Main y Flexi.
- Con solo USB, los periféricos (receptor, ESC, etc.) no reciben alimentación.

## Conector del receptor (ReceiverPort, JST-SH 8 pines)

Colores del cable que trae la placa.

| Pin | Color | Señal | Pin STM32 | Timer | ADC | Uso por defecto en BF 3.2.5 |
|---|---|---|---|---|---|---|
| 1 | Negro | GND | | | | |
| 2 | Rojo | VCC (sin regular) | | | | |
| 3 | Blanco | S1 | PB6 | TIM4 CH1 | No | Motor 5 (**no** es entrada PWM) |
| 4 | Azul | S2 | PB5 | TIM3 CH2 | No | Entrada PWM 1 / SoftSerial1 TX |
| 5 | Amarillo | S3 | PB0 | TIM3 CH3 | Sí | Entrada PWM 2 / RSSI ADC / SoftSerial1 RX |
| 6 | Verde | S4 | PB1 | TIM3 CH4 | Sí | Entrada PWM 3 / sensor de corriente |
| 7 | Naranja | S5 | PA0 | TIM2 CH1 | Sí | Entrada PWM 4 / VBAT |
| 8 | Morado | S6 | PA1 | TIM2 CH2 | Sí | Entrada PWM 5 / PPM |

## Salidas (Servo Output 1-6, tira de 3 pines)

Disposición de cada salida: **exterior = GND, centro = VCC, interior = señal**.

| Salida | Pin STM32 | Timer | ADC | Uso por defecto en BF 3.2.5 |
|---|---|---|---|---|
| Out1 | PB9 | TIM4 CH4 | No | Motor 1 |
| Out2 | PB8 | TIM4 CH3 | No | Motor 2 |
| Out3 | PB7 | TIM4 CH2 | No | Motor 3 |
| Out4 | PA8 | TIM1 CH1 | No | Motor 4 |
| Out5 | PB4 | TIM3 CH1 | No | **Entrada PWM 6** |
| Out6 | PA2 | TIM2 CH3 | Sí | Motor 6 (única salida con ADC) |

## Puertos serie (JST-SH 4 pines)

| Pin | Color | Función |
|---|---|---|
| 1 | Negro | GND |
| 2 | Rojo | VCC (sin regular) |
| 3 | Azul | TX (Flexi: también SCL) |
| 4 | Naranja | RX, 3,3 V tolerante a 5 V (Flexi: también SDA) |

| Puerto | Pines | Periférico | ADC |
|---|---|---|---|
| Main | PA9 (TX) / PA10 (RX) | UART1 (con inversor por PB2 para SBUS) | No |
| Flexi | PB10 (TX) / PB11 (RX) | UART3 o I2C2 | No |

## Otros pines internos

| Función | Pin |
|---|---|
| LED de estado | PB3 |
| Buzzer por defecto de BF (no sale a ningún conector) | PA15 |
| MPU6000 (SPI1, CS) | PA4, interrupción PA3 |
| Flash M25P16 (SPI2, CS) | PB12 |

## Pines con ADC disponibles en conectores

Solo PB0, PB1, PA0, PA1 (conector del receptor) y PA2 (Out6). Main y Flexi no tienen ADC.
