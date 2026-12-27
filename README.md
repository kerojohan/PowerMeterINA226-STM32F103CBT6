# PowerMeter INA226 + STM32F103

Medidor de tensión y corriente basado en un **STM32F103C8/CBT6 (Blue Pill)** y un módulo **INA226 con shunt de 0,1 Ω**. El STM32 lee el INA226 por I²C y expone las medidas por USB CDC. El monitor web incluido funciona localmente en Linux, sin Wine ni servicios externos.

![STM32F103](https://img.shields.io/badge/MCU-STM32F103-03234B) ![INA226](https://img.shields.io/badge/sensor-INA226-006B4F) ![Linux](https://img.shields.io/badge/host-Linux-BBD447)

### Vista previa de la interfaz

![Vista previa ilustrativa del monitor INA226](docs/interfaz-monitor-ejemplo.png)

> **Imagen recreada con datos sintéticos**, no es una captura de una sesión real. Se incluye porque no había hardware conectado al preparar la documentación.

## Funciones

- Detección automática del dispositivo USB `0483:5740` (`/dev/ttyACM*`).
- Corriente y tensión en tiempo real a 20 muestras/s.
- Media móvil configurable.
- Zona cero configurable mediante límites inferior y superior.
- Tara de cero sobre 600 muestras (30 segundos).
- Gráfica de corriente con pico de escala superior retenido.
- Ventanas visibles de 10 s, 30 s, 1 min y 5 min.
- Selección de un intervalo arrastrando sobre la gráfica.
- Corriente media, duración y carga en mAh del intervalo seleccionado.
- Carga acumulada en mAh y energía en mWh durante la sesión.
- Estimación de autonomía según la capacidad de batería introducida.
- Exportación CSV.

## Hardware

- STM32F103C8T6 o STM32F103CBT6 tipo Blue Pill, cristal HSE de 8 MHz.
- Módulo INA226 con shunt integrado `R100` de 0,1 Ω.
- Cable USB de datos.
- ST-Link para grabar el firmware por SWD.
- Carga o circuito que se desea medir.

> El firmware se construye como dispositivo STM32F103 de densidad media. Aunque la placa usada pueda montar un CBT6, la imagen ocupa menos de 64 KiB y es compatible con C8T6/CBT6.

## Conexión

### Control y alimentación del INA226

| INA226 | STM32F103 Blue Pill | Función |
|---|---|---|
| `VCC` | `3.3V` | Alimentación del sensor |
| `GND` | `GND` | Masa común |
| `SCL` | `PB10` | I²C2 SCL |
| `SDA` | `PB11` | I²C2 SDA |

El bus debe tener resistencias *pull-up* a 3,3 V; el montaje validado utiliza 10 kΩ. La dirección del INA226 es `0x40` en formato de 7 bits.

### Camino de corriente

```text
Fuente +  ─── IN+  [ shunt R100 / INA226 ]  IN− ─── + Carga
Fuente −  ─────────────────────────────────────────── − Carga
                     │
                 masa común
```

En el montaje validado, la propia salida de 3,3 V de la Blue Pill se utilizó como fuente:

```text
Blue Pill 3.3V ── INA226 IN+
INA226 IN−/VBUS ── positivo de la carga
GND ─────────────── negativo de la carga
```

`VCC` alimenta la electrónica del INA226; `IN+` e `IN−` son el camino de medida. No deben confundirse.

### ST-Link, solo para programar

| ST-Link | Blue Pill |
|---|---|
| `SWDIO` | `PA13` |
| `SWCLK` | `PA14` |
| `GND` | `GND` |
| `3.3V` | `3.3V` (si se alimenta desde ST-Link) |

Después de programar, el ST-Link no es necesario. El funcionamiento normal usa el conector USB de la Blue Pill (`PA11/PA12`).

## Instalación del monitor en Linux

Requiere Python 3 y pyserial:

```bash
sudo apt install python3 python3-serial
```

Clona y ejecuta:

```bash
git clone https://github.com/kerojohan/PowerMeterINA226-STM32F103CBT6.git
cd PowerMeterINA226-STM32F103CBT6
./iniciar_monitor.sh
```

Se abrirá `http://127.0.0.1:8765`. Si no se abre automáticamente, introduce esa dirección en el navegador.

El usuario debe tener lectura y escritura sobre `/dev/ttyACM*`. En distribuciones Debian/Ubuntu suele bastar con:

```bash
sudo usermod -aG dialout "$USER"
```

Después hay que cerrar y volver a iniciar sesión. No ejecutes simultáneamente el monitor y otra aplicación que abra el mismo puerto serie.

### Uso

1. Conecta la Blue Pill por USB.
2. Inicia el monitor; localizará el VID:PID `0483:5740` sin asumir un número fijo de `ttyACM`.
3. Con la salida sin carga, espera al menos 30 segundos y pulsa **Tarar cero**.
4. Conecta la carga.
5. Ajusta la media móvil y la zona cero si es necesario.
6. Arrastra sobre la gráfica para seleccionar un intervalo representativo.
7. Introduce la capacidad nominal de la batería en mAh para estimar la autonomía.

**Limpiar** reinicia la gráfica y los acumulados de sesión. **Descargar CSV** exporta las muestras brutas corregidas por tara; la media móvil y la zona cero son solo transformaciones visuales.

## Tara y zona cero

La tara elimina el *offset medio*, pero no el ruido aleatorio. La zona cero convierte en `0,000 mA` las medias que estén dentro de un intervalo configurable. Por defecto:

```text
−0,025 mA … +0,025 mA → 0,000 mA
```

Esto mejora la lectura visual sin aumentar la precisión física. Una corriente real dentro de esa zona también se mostrará como cero.

## Estimación de batería

Para el intervalo seleccionado:

```text
carga [mAh] = integral de corriente [mA] respecto al tiempo [h]
autonomía [h] = capacidad de batería [mAh] / corriente media [mA]
```

Es una estimación. No contempla autodescarga, capacidad útil según temperatura y tasa de descarga, caída de tensión, rendimiento del regulador ni consumo dependiente de la tensión. Para perfiles con sueño y picos, selecciona un intervalo que contenga uno o varios ciclos completos.

## Precisión y límites

- Resolución del INA226 en el shunt: 2,5 µV/LSB.
- Con un shunt ideal de 0,1 Ω: 25 µA/LSB (`0,025 mA/LSB`).
- El monitor conserva el coeficiente provisional validado en este montaje: `0,02275 mA/LSB`.
- Por debajo de aproximadamente `0,2 mA`, las medidas deben considerarse orientativas; `≥1 mA` ofrece una medida más sólida.
- El sistema actual no es un instrumento fiable para caracterizar consumos de *deep sleep* de pocos microamperios.
- La precisión absoluta no está calibrada contra un instrumento trazable y depende de la tolerancia real del shunt.
- El acumulado se mantiene en memoria mientras se ejecuta el monitor y se reinicia al cerrarlo o pulsar **Limpiar**.

## Firmware

El firmware funcional está en [`pvvx_bluepill/`](pvvx_bluepill/). Conserva la implementación original pvvx basada en STM32F10x SPL y la biblioteca USB FS clásica de ST. No utiliza STM32duino ni HAL.

Características:

- CPU a 72 MHz, USB FS a 48 MHz.
- USB CDC en PA11/PA12, VID:PID `0483:5740`.
- I²C2 en PB10/PB11.
- Protocolo binario pvvx original.
- Adaptaciones GCC para estructuras empaquetadas y acceso seguro a datos del protocolo.

### Compilar

Instala el compilador ARM:

```bash
sudo apt install gcc-arm-none-eabi make
make -C pvvx_bluepill clean all
make -C pvvx_bluepill size
```

Los artefactos quedan en `pvvx_bluepill/build/`.

### Grabar mediante ST-Link/OpenOCD

Instala OpenOCD y conecta SWD:

```bash
sudo apt install openocd
openocd \
  -f interface/stlink.cfg \
  -f target/stm32f1x.cfg \
  -c "init; reset halt; stm32f1x unlock 0; reset halt; program pvvx_bluepill/build/pvvx_bluepill.bin 0x08000000 verify; reset run; shutdown"
```

Tras grabar, desconecta y vuelve a conectar el USB. Comprueba la enumeración:

```bash
lsusb | grep '0483:5740'
```

## Protocolo USB mínimo

Lectura de un registro INA226:

```text
TX: 02 10 80 XX
RX: 04 10 80 XX LO HI
```

- `10`: comando de lectura I²C.
- `80`: dirección I²C de 8 bits, equivalente a `0x40` de 7 bits.
- `XX`: registro.
- `LO HI`: valor recibido en *little-endian*.

Registros usados por el monitor:

| Registro | Función | Conversión |
|---|---|---|
| `0x01` | tensión de shunt, entero con signo | coeficiente de corriente configurado |
| `0x02` | tensión de bus | `1,25 mV/LSB` |
| `0xFE` | fabricante | debe responder `0x5449` |
| `0xFF` | modelo | debe responder `0x2260` |

## Estructura

```text
ina226_monitor.py   servidor, adquisición USB y panel web
iniciar_monitor.sh  lanzador Linux
pvvx_bluepill/      firmware STM32F103 SPL/USB clásico
HANDOFF.md          historial técnico y validaciones detalladas
```

## Origen y licencia

La adaptación del firmware parte de los proyectos de **pvvx**:

- <https://github.com/pvvx/STM32INA2xxPowerProfiler>
- <https://github.com/pvvx/SimplePowerProfiler>

El árbol de firmware contiene componentes STM32 de STMicroelectronics sujetos a **MCD-ST Liberty SW License Agreement V2**; consulta [`pvvx_bluepill/source/STM32F103/LICENSE`](pvvx_bluepill/source/STM32F103/LICENSE). Conserva los avisos de licencia de cada archivo y revisa sus condiciones antes de redistribuir productos derivados.
