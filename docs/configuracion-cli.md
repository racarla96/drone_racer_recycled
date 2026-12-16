# Configuración por CLI (Betaflight 3.2.5)

Se pega en la pestaña **CLI** del Configurator 10.8.0 (o por cualquier terminal serie sobre
el USB). Hacer antes una copia con `diff` (o `dump`) y guardarla.

**Estado: sin probar en la placa.** Probar siempre sin hélices.

## Bloque completo

```
# --- Receptor PWM paralelo (6 canales en S2-S6 + Out5) ---
# RX_PPM viene activo por defecto en CC3D y tiene prioridad: hay que quitarlo
feature -RX_PPM
feature RX_PARALLEL_PWM

# --- Liberar las salidas de motor 5 y 6 (el quad solo usa 4) ---
resource MOTOR 5 NONE
resource MOTOR 6 NONE

# --- VBAT en Out6 (PA2) con divisor 10k/1k ---
resource ADC_BATT A02
set battery_meter = ADC
set vbat_scale = 110
set vbat_max_cell_voltage = 43
set vbat_warning_cell_voltage = 35
set vbat_min_cell_voltage = 33

# --- Limitador de gas con batería crítica (ver abajo) ---
set vbat_cutoff_percent = 70

# --- Buzzer en S1 (PB6) con transistor NPN ---
resource BEEPER B06
set beeper_inversion = ON
set beeper_od = OFF

save
```

La placa se reinicia con `save`.

## Qué hace cada parte

### Receptor

- Por defecto las 6 entradas PWM (`PWM 1`..`PWM 6`) ya son PB5, PB0, PB1, PA0, PA1 y PB4,
  que corresponden a S2, S3, S4, S5, S6 y Out5. No hace falta ningún `resource PWM`.
- Con `RX_PARALLEL_PWM` activo, BF 3.2.5 en F1 apaga solo `RSSI_ADC`, `SOFTSERIAL` y el
  sensor de corriente por ADC, porque usan los mismos pines.
- El orden de los canales se ajusta con `map` (por defecto `AETR1234`). Comprobarlo en la
  pestaña Receiver moviendo los sticks.

### VBAT

- `resource ADC_BATT A02` mueve la medida de batería de PA0 (que ahora es la entrada CH4) a
  PA2 (Out6).
- `battery_meter = ADC` activa la medida (por defecto viene en `NONE`).
- `vbat_scale = 110` corresponde a un divisor 10 kΩ / 1 kΩ. Calibrar con multímetro:
  si BF marca menos que el multímetro, subir el valor; si marca más, bajarlo.
- Los voltajes van en décimas de voltio por celda (35 = 3,5 V).

### Qué pasa con la batería baja

Betaflight 3.2.5 **no aterriza solo**. Lo que hace con la medida de VBAT es:

1. **Aviso** (`vbat_warning_cell_voltage`): el buzzer pita.
2. **Crítico** (`vbat_min_cell_voltage`): el buzzer pita más rápido y, si
   `vbat_cutoff_percent` es menor de 100, **empieza a limitar el gas**: en 10 segundos baja
   el gas máximo de forma gradual hasta ese porcentaje del que pida el stick y se queda ahí.
   Con 70, el dron pierde empuje y obliga a bajar, pero el piloto sigue controlando el
   descenso.

El valor 70 es un punto de partida: si el dron todavía se mantiene en el aire con un 70 %
de gas, bajarlo; si cae demasiado rápido, subirlo. Con 100 el limitador queda desactivado.

### Buzzer

- `resource BEEPER B06` mueve el buzzer de PA15 (no sale a ningún conector) a S1 (PB6).
- Por defecto BF lo maneja en **drenador abierto y activo a nivel bajo**, pensado para
  buzzers con transistor PNP o conectados a VCC. Con un NPN en el lado de masa hace falta
  lo contrario: `beeper_inversion = ON` (pita con nivel alto) y `beeper_od = OFF`
  (salida push-pull, que sí puede dar corriente a la base).
- Con un buzzer con driver integrado activo a nivel bajo, dejar los valores por defecto
  (`beeper_inversion = OFF`, `beeper_od = ON`).

## Comprobaciones después de `save`

```
resource
```

Debe mostrar, entre otros (los recursos sin índice salen con índice 1):

```
resource BEEPER 1 B06
resource MOTOR 1 B09
resource MOTOR 2 B08
resource MOTOR 3 B07
resource MOTOR 4 A08
resource MOTOR 5 NONE
resource MOTOR 6 NONE
resource PWM 1 B05
resource PWM 2 B00
resource PWM 3 B01
resource PWM 4 A00
resource PWM 5 A01
resource PWM 6 B04
resource ADC_BATT 1 A02
```

Tras reiniciar, `resource list` muestra qué está usando realmente cada pin.

```
feature
get battery_meter
get beeper
```

Y en el Configurator:

- **Receiver**: los 6 canales se mueven con la emisora.
- **Setup / Power**: el voltaje coincide con el del multímetro.
- **Motors** (sin hélices): cada motor gira en su posición.
- El buzzer pita al arrancar la placa.

Si al poner un `resource` aparece `NOTE: ... already assigned to ...`, el pin estaba usado
por otro recurso; revisar con `resource` que no haya dos funciones en el mismo pin.
