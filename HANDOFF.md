# HANDOFF — STM32F103C8T6 + INA226 + PowerProfiler026

## Estado resumido

El proyecto funcional actual utiliza el firmware original de pvvx, compilado localmente para GCC ARM en `pvvx_bluepill/`. El firmware usa la biblioteca STM32F10x Standard Peripheral Library (SPL) y el USB FS Device Library clásico de ST, no Arduino, STM32duino ni HAL.

El firmware está grabado y verificado en la Blue Pill mediante OpenOCD/ST-Link. La placa enumera correctamente por USB CDC como `0483:5740`, crea un puerto `/dev/ttyACM*` y acepta el protocolo binario original de pvvx. La comunicación USB bidireccional y la comunicación I²C con el INA226 están verificadas.

No se debe sustituir este firmware funcional por las pruebas STM32duino o HAL salvo que exista una razón concreta y se solicite explícitamente.

## Objetivo del proyecto

Construir un medidor de consumo eléctrico para ESP32, ATtiny85 y otros dispositivos. Debe medir tanto consumos durante deep sleep, del orden de pocos microamperios, como picos de transmisión de cientos de miliamperios.

Las mediciones deben registrarse por USB y visualizarse en Linux, sin pantalla física. En una fase posterior se quiere desarrollar una medición de microamperios con cambio automático de escala.

La medición de microamperios y el cambio automático de escala todavía no están implementados ni validados.

## Hardware disponible

- STM32F103C8T6 Blue Pill.
- INA226 MakerBotics con shunt integrado nominal de `0,1 Ω`.
- ST-Link para programación y depuración SWD.
- Diez resistencias POME KL-278 de `0,1 Ω`, `5 W`, `±5 %`.
- Resistencia de carga medida de `384 Ω`.
- Linux como sistema de trabajo.

### Cableado actual

Alimentación del INA226:

- INA226 `VCC` → `3.3V` de la Blue Pill.
- INA226 `GND` → `GND` de la Blue Pill.

Bus I²C2:

- INA226 `SCL` → STM32 `PB10`.
- INA226 `SDA` → STM32 `PB11`.
- Pull-ups del bus comprobadas anteriormente: `10 kΩ` a 3,3 V.
- Dirección INA226: `0x40` en formato de 7 bits; el protocolo pvvx transmite `0x80` como dirección de 8 bits.

Circuito de medición actual:

- `IN+` del INA226 → `3.3V` de la Blue Pill.
- `IN−` del INA226 → `VBUS` del módulo y al extremo superior de la carga.
- Resistencia de carga: `384 Ω` entre `IN−/VBUS` y `GND`.
- El shunt R100 integrado del módulo está nominalmente entre `IN+` e `IN−`, con valor `0,1 Ω`.
- La carga y el circuito de medición no deben confundirse con la alimentación `VCC` del propio INA226.

El ST-Link se utiliza para SWD. El firmware funcional se ha probado con USB CDC y no requiere ST-Link durante el funcionamiento normal.

## Firmware funcional

### Origen y variante

Repositorio de referencia principal:

- https://github.com/pvvx/STM32INA2xxPowerProfiler
- https://github.com/pvvx/SimplePowerProfiler

La adaptación local está en `pvvx_bluepill/`. La fuente disponible procede del repositorio `SimplePowerProfiler`; no se ha demostrado que el ELF GCC sea bit a bit idéntico al binario V010 compilado originalmente con ARMCC/Keil.

Configuración usada:

- MCU: `STM32F103C8` / STM32F103C8T6.
- Densidad media: `STM32F10X_MD`.
- Variante inicial: `USE_STLINK_CHINA`.
- Cristal HSE: `8 MHz`.
- CPU: `72 MHz`.
- USB FS: `48 MHz`.
- USB: PA11/PA12.
- I²C2: PB10=SCL y PB11=SDA.
- INA226: dirección 7-bit `0x40`.
- USB VID:PID: `0483:5740`.
- Protocolo USB: binario propietario original de pvvx.

### Correcciones GCC en `pvvx_bluepill/`

Se conservaron SPL, USB FS clásico, protocolo, endpoints y lógica de adquisición originales. Las adaptaciones fueron de construcción y compatibilidad GCC:

- Conversión efectiva de declaraciones ARMCC `__packed` a `struct __attribute__((packed))` en las estructuras binarias del protocolo y SMBus.
- Verificaciones `_Static_assert` de tamaños y offsets ABI.
- Corrección del acceso potencialmente desalineado a campos empaquetados mediante un temporal `uint16_t` y copia segura.
- Startup GCC `startup_stm32f103xb.s`.
- Linker script `source/STM32F103/pvvx_bluepill.ld` con 64 KiB Flash y 20 KiB RAM.
- Makefile GCC independiente.
- Declaraciones mínimas de sistema necesarias porque la fuente original no incluía todos los headers GCC esperados.
- La función `USB_DISCONNECT` de PA9 no se habilita; no se depende de un transistor externo inexistente en la Blue Pill.

### Compilación

Desde `pvvx_bluepill/`:

```bash
make clean && make -j2
make size
```

Artefactos:

```text
pvvx_bluepill/build/pvvx_bluepill.elf
pvvx_bluepill/build/pvvx_bluepill.bin
pvvx_bluepill/build/pvvx_bluepill.hex
```

El firmware compilado ocupa aproximadamente 9.520 bytes de Flash y 1.052 bytes de RAM estática, dentro de 64 KiB Flash y 20 KiB RAM.

### Grabación exacta por OpenOCD

No usar `pio run` para grabar este firmware: PlatformIO intenta recompilar componentes Arduino ajenos al Makefile original. Usar el HEX ya generado:

```bash
OPENOCD="$HOME/.platformio/packages/tool-openocd/bin/openocd"
"$OPENOCD" \
  -s "$HOME/.platformio/packages/tool-openocd/scripts" \
  -f interface/stlink.cfg \
  -f target/stm32f1x.cfg \
  -c "transport select swd" \
  -c "adapter speed 100" \
  -c "init" \
  -c "program $PWD/build/pvvx_bluepill.hex verify reset exit"
```

Si la ruta de OpenOCD difiere, localizarla con:

```bash
find "$HOME/.platformio" -type f -name openocd -perm -111
```

Antes de grabar, verificar que el HEX comienza en `0x08000000` y permanece por debajo de `0x08010000`. No cambiar protecciones ni usar borrados invasivos.

## Proyectos anteriores

- Proyecto principal PlatformIO/Arduino en `src/` y `platformio.ini`, inicialmente basado en STM32duino 3.0.0 y USB CDC.
- `diag_usb/`: firmware mínimo STM32duino 3.0.0 que respondía `u` → `OK\n`.
- `diag_usb_212/`: prueba mínima con STM32duino 2.12.0.
- `diag_usb_hal/`: intento independiente con STM32Cube HAL y USB Device CDC.

Se abandonaron porque STM32duino 3.0.0 y 2.12.0 enumeraban, pero las escrituras host→CDC desde pyserial terminaban en `SerialTimeoutException` incluso con el firmware mínimo. El intento HAL no consiguió enumerar de forma fiable. El firmware SPL/USB clásico de pvvx sí enumera y acepta tráfico binario. No reutilizar los diagnósticos anteriores sin una razón concreta.

## Comunicación USB y protocolo pvvx

Linux reconoce la Blue Pill como `/dev/ttyACM*`; el número cambia según las conexiones. No asumir permanentemente `/dev/ttyACM0` o `/dev/ttyACM1`: detectar el dispositivo `0483:5740` con `udevadm`/`lsusb`.

Consulta de versión:

```text
TX: 00 00
RX: 04 00 16 00 10 00
```

La respuesta validada comunica versión `0.0.1.0` según la codificación del firmware.

Lectura de registro INA226:

```text
TX: 02 10 80 XX
RX: 04 10 80 XX LO HI
```

- `0x10`: comando de lectura de registro.
- `0x80`: dirección I²C de 8 bits, equivalente a `0x40` de 7 bits.
- `XX`: registro INA226.
- Los dos bytes del registro se reciben en little-endian (`LO HI`).

Lecturas verificadas:

- Manufacturer ID `0xFE`: respuesta real `0x5449`.
- Die ID `0xFF`: respuesta real `0x2260`.
- VBUS `0x02`: resolución `1,25 mV/LSB`.
- Shunt `0x01`: entero firmado, resolución `2,5 µV/LSB`.

### Función Python de comunicación

Los scripts de prueba deben abrir el puerto con pyserial, DTR activado, RTS desactivado, sin control de flujo, y cerrar siempre el puerto:

```python
serial.Serial(
    port,
    115200,
    timeout=2,
    write_timeout=2,
    dsrdtr=False,
    rtscts=False,
    xonxoff=False,
)
```

Para leer un registro:

```python
request = bytes((2, 0x10, 0x80, register))
ser.write(request)
ser.flush()
response = ser.read(6)
raw = int.from_bytes(response[4:6], "little", signed=False)
```

Para el shunt:

```python
raw_signed = raw - 0x10000 if raw & 0x8000 else raw
vshunt_uv = raw_signed * 2.5
current_ma = vshunt_uv / 1000.0 / 0.1
```

## PowerProfiler026 y Wine

Ejecutable extraído en:

```text
PowerProfiler026/PowerProfiler026.exe
```

Wine instalado: `Wine 9.0`.

Prefix dedicado:

```text
wineprefixes/powerprofiler026
```

El ejecutable original es Windows/Delphi y utiliza el protocolo binario pvvx; no utiliza el protocolo ASCII de CurrentViewer.

### COM1 en Wine

La asignación persistente debe hacerse en el registro Wine, no depender únicamente de un enlace temporal en `dosdevices`:

```bash
WINEPREFIX="$PWD/wineprefixes/powerprofiler026" \
  wine reg add 'HKLM\Software\Wine\Ports' /v COM1 /t REG_SZ /d /dev/ttyACM1 /f
```

El valor actual comprobado en el prefix es:

```text
HKLM\Software\Wine\Ports\COM1 = /dev/ttyACM1
```

Actualizar `/dev/ttyACM1` por el puerto que corresponda al dispositivo `0483:5740` en cada sesión. También debe existir y tener permisos el enlace DOS:

```bash
ln -sfn /dev/ttyACM1 \
  wineprefixes/powerprofiler026/dosdevices/com1
```

Comprobar:

```bash
grep -n 'COM1' wineprefixes/powerprofiler026/system.reg
readlink -f wineprefixes/powerprofiler026/dosdevices/com1
test -r /dev/ttyACM1 && test -w /dev/ttyACM1
```

Ejecutar la GUI:

```bash
WINEPREFIX="$PWD/wineprefixes/powerprofiler026" \
  wine "$PWD/PowerProfiler026/PowerProfiler026.exe"
```

La GUI enumera nombres `COM...` mediante `QueryDosDevice`. Seleccionar `COM1` y abrir el puerto. No ejecutar PowerProfiler026 y scripts Python simultáneamente sobre el mismo puerto.

El baudrate usado por la aplicación Delphi es `921600`, aunque USB CDC no depende físicamente del baudrate. No usar CurrentViewer: utiliza un protocolo distinto.

## Configuración PowerProfiler

La configuración actual de `PowerProfiler.ini` contiene:

- INA226 modo Shunt and Bus Continuous.
- Tiempos de conversión: `1,1 ms`.
- Averaging: `1`.
- SMBUS CLK: `800 kHz`, mínimo aceptado por la GUI en la configuración actual.
- U coef: `0.00125000`.
- I coef provisional: `0.02275000 mA/LSB`.
- No guardar todavía mediante `Store CFG`.

La configuración persistida actual puede verse en `PowerProfiler.ini`, pero debe distinguirse de los registros realmente aplicados en el INA226. `Start`/`Start CMM` puede enviar la configuración al STM32 y comenzar la adquisición. `Store CFG` además guarda la configuración en la Flash del STM32. No pulsar `Store CFG` hasta validar la calibración.

El `I coef` se aplica en la GUI como:

```text
CurI [mA] = raw_shunt × Ik [mA/LSB] + I_zero [mA]
```

Para un shunt ideal de `0,1 Ω`, la conversión física directa sería `0,02500000 mA/LSB`, porque `2,5 µV / 0,1 Ω = 25 µA = 0,025 mA`. Sin embargo, el valor de trabajo documentado actualmente es `0.02275000 mA/LSB`, obtenido provisionalmente de la prueba del circuito y pendiente de validación independiente. No sobrescribirlo ni guardar la configuración sin una nueva decisión.

## Pruebas verificadas

- USB CDC bidireccional operativo con firmware pvvx.
- Consulta de versión validada: `00 00` → `04 00 16 00 10 00`.
- Lectura correcta de Manufacturer ID `0x5449` y Die ID `0x2260`.
- Lecturas VBUS próximas a `3,15 V`; una serie dio media aproximada `3,1515 V`.
- Lectura de shunt alrededor de `0,902 mV`.
- Carga de referencia medida fuera del circuito: `384 Ω`.
- Con el circuito de prueba, corriente observada y calibrada provisionalmente aproximadamente `8,20 mA`.
- Corriente teórica para `384 Ω` y `~3,15 V`: aproximadamente `8,21 mA`.
- Frecuencia de captura de PowerProfiler: aproximadamente `909 muestras/s`.
- Exportación CSV realizada correctamente; existe un `data.csv` en el directorio del proyecto.
- La calibración provisional se basa en una sola carga y todavía no está validada independientemente.

## Problemas y limitaciones

- Con un shunt nominal de `0,1 Ω`, el INA226 tiene una resolución nominal de `25 µA/LSB`.
- Todavía no se pueden medir de forma fiable consumos de deep sleep de `5–10 µA` con esta configuración y resolución.
- No está implementado el cambio automático de escala.
- El multímetro disponible no proporciona mediciones de corriente fiables; no basar la calibración en él.
- La precisión absoluta del conjunto no está validada.
- El shunt integrado tiene tolerancia y el valor efectivo puede diferir del nominal; las resistencias externas de `0,1 Ω ±5 %` tampoco son una referencia absoluta sin medición independiente.
- No usar `Store CFG` mientras la calibración sea provisional.
- No asumir que el número `/dev/ttyACM*` permanece fijo.

## Próximos pasos recomendados

1. Detectar automáticamente el puerto `0483:5740`.
2. Mantener una copia de la configuración actual antes de probar cambios en PowerProfiler.
3. Validar el valor efectivo del shunt y de la carga con un método de referencia adecuado.
4. Probar varios valores de carga y polaridad para separar error de shunt, carga y cableado.
5. Solo después fijar `I coef` y usar `Store CFG` si se decide conservarlo en Flash.
6. Diseñar la etapa de microamperios y cambio automático de escala separada de esta ruta de medición.
