# Firmware Betaflight 3.2.5 para CC3D

| Fichero | Origen | Cuándo usarlo | SHA-256 |
|---|---|---|---|
| `betaflight_3.2.5_CC3D_OPBL_fixed.hex` | **Recompilado** desde el tag `v3.2.5` con un parche (ver abajo) | La placa conserva el bootloader de OpenPilot/LibrePilot (caso de este dron). Se flashea con [tools/opdfu](../tools/opdfu/) | `3ed2de6950c9bcf96db3b23bd56d87704a786b778eeb04317afd3ab81a9fdb46` |
| `betaflight_3.2.5_CC3D.hex` | Oficial, [release v3.2.5](https://github.com/betaflight/betaflight/releases/tag/v3.2.5) | Placa sin bootloader de OpenPilot. En F1 solo se flashea por serie: adaptador USB-serie en el puerto Main y pads BOOT0 puenteados al encender. **Borra el bootloader de OpenPilot** | `3a755e5ff582f9f7c77a243d627c5f8adc729232597ed9ac4bd5654e10ab2b99` |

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

- **Con bootloader de OpenPilot (OPBL):** Betaflight Configurator no puede flashear la placa.
  Se usa `tools/opdfu/opdfu_flash.py`, que hace lo mismo que la pestaña Firmware de
  LibrePilot GCS. El bootloader de OpenPilot no se toca, así que si algo sale mal se vuelve a
  flashear con el script o con LibrePilot.
- **Sin bootloader de OpenPilot:** Configurator 10.8.0, *Firmware Flasher*,
  **Load Firmware [Local]** con `betaflight_3.2.5_CC3D.hex`, por serie como se indica arriba.

Comprobar la integridad antes de flashear:

```
sha256sum betaflight_3.2.5_CC3D*.hex        # Linux
Get-FileHash betaflight_3.2.5_CC3D.hex      # Windows PowerShell
```

## Licencia

Betaflight es software libre bajo **GPL v3**. Código fuente:
https://github.com/betaflight/betaflight/tree/v3.2.5 (más el parche indicado).
