# Firmware Betaflight 3.2.5 para CC3D

| Fichero | Origen | Cuándo usarlo | SHA-256 |
|---|---|---|---|
| `betaflight_3.2.5_CC3D.hex` | Oficial, [release v3.2.5](https://github.com/betaflight/betaflight/releases/tag/v3.2.5) | **Vía elegida para este dron.** Se flashea por serie: adaptador USB-serie en el puerto Main y pads SBL/BOOT0 puenteados al encender. **Borra el bootloader de OpenPilot.** Pendiente de probar | `3a755e5ff582f9f7c77a243d627c5f8adc729232597ed9ac4bd5654e10ab2b99` |
| `betaflight_3.2.5_CC3D_OPBL_fixed.hex` | **Recompilado** desde el tag `v3.2.5` con un parche (ver abajo) | Para conservar el bootloader de OpenPilot, con [tools/opdfu](../tools/opdfu/). **No funciona por ahora**: se escribe bien pero Betaflight no arranca | `3ed2de6950c9bcf96db3b23bd56d87704a786b778eeb04317afd3ab81a9fdb46` |

## Por qué no está el CC3D_OPBL oficial

El `betaflight_3.2.5_CC3D_OPBL.hex` de la release oficial **no sirve con el bootloader de
OpenPilot**: está enlazado en `0x08000000` en vez de `0x08003000` (su vector de reset es
`0x08012A5D`). La causa es `make/mcu/STM32F1.mk` de la v3.2.5: la línea
`LD_SCRIPT = ..._128k.ld` está después del `ifeq ($(OPBL),yes)` y pisa el linker script
`_opbl.ld`. Comprobado en el código y en el propio hex.

El hex `_fixed` está compilado con
[`tools/opdfu/betaflight_3.2.5_opbl_linker.patch`](../tools/opdfu/betaflight_3.2.5_opbl_linker.patch),
que solo envuelve esa línea en `ifneq ($(OPBL),yes)`. Queda enlazado en `0x08003000`.
Diferencias con un build oficial: GCC 13.2 con `-fcommon` en vez de GCC 6.3.
**Problema abierto (16/12/2026):** se escribe bien en la placa real (CRC y verificación correctos), pero **Betaflight no arranca**: solo reaparece el bootloader. Se sospecha del build con GCC 13; no lo uses como firmware funcional hasta que esto se resuelva. Instrucciones de compilación en
[tools/opdfu/README.md](../tools/opdfu/README.md).

## Cómo flashear

Paso a paso en [docs/flasheo.md](../docs/flasheo.md). Resumen de la vía principal:

```
stm32flash -w firmware/betaflight_3.2.5_CC3D.hex -v -g 0x0 /dev/ttyUSB0
```

con el adaptador USB-serie en el puerto Main y BOOT0 puenteado.

Comprobar la integridad antes de flashear:

```
sha256sum betaflight_3.2.5_CC3D*.hex        # Linux
Get-FileHash betaflight_3.2.5_CC3D.hex      # Windows PowerShell
```

## Licencia

Betaflight es software libre bajo **GPL v3**. Código fuente:
https://github.com/betaflight/betaflight/tree/v3.2.5 (más el parche indicado).
