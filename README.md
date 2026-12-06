# Nucleo-Ethernet

STM32CubeIDE project for the **NUCLEO-F767ZI** (STM32F767ZITx) that brings up Ethernet with DHCP, runs an **HTTPS** server, and exposes a simple web UI for the onboard LEDs and USER button.

## Features

- Ethernet (RMII + LAN8742A) with **DHCP**
- FreeRTOS application task polling LwIP (`MX_LWIP_Process`)
- Status LEDs:
  - **Red (LD3)** flashes while waiting for a DHCP lease
  - **Green (LD1)** turns on when an IP address is obtained (status only)
  - **Blue (LD2)** and **Red (LD3)** are controllable from the web UI after DHCP succeeds
- **HTTPS** server on **port 443** (LwIP httpd + ALTCP TLS + mbedTLS)
  - Self-signed certificate/key from `SSL/selfsigned.crt` and `SSL/selfsigned.key`
  - LED control via CGI (`/led.cgi`)
  - Live USER button state via SSI + short-interval polling (`/btn.json`)
- Assigned IP address printed on **USART3** (ST-Link VCP, 115200 baud)

## Hardware

| Item | Details |
|------|---------|
| Board | NUCLEO-F767ZI |
| MCU | STM32F767ZITx |
| Green LED (LD1) | PB0 |
| Blue LED (LD2) | PB7 |
| Red LED (LD3) | PB14 |
| USER button (B1) | PC13 (pressed = high) |
| Ethernet | Nucleo RJ45 / RMII |

## Requirements

- STM32CubeIDE (or GNU Arm Embedded toolchain + make after a Debug makefile has been generated)
- ST-Link USB connection to the Nucleo board
- Network cable to a DHCP-capable LAN
- `STM32_Programmer_CLI` available on your `PATH` (installed with STM32CubeIDE / STM32CubeProgrammer)

## Build

### Option A — STM32CubeIDE (GUI)

1. Import or open this project in your STM32CubeIDE workspace.
2. Select the **Debug** configuration.
3. **Project → Build Project** (or hammer icon).

The firmware image is produced at:

```text
Debug/Nucleo-Ethernet.elf
```

### Option B — Headless CubeIDE build

From a shell, with `stm32cubeidec` on your `PATH` and the parent folder of this project used as the Eclipse workspace:

```bash
stm32cubeidec -nosplash \
  -application org.eclipse.cdt.managedbuilder.core.headlessbuild \
  -data .. \
  -build Nucleo-Ethernet/Debug
```

Clean rebuild:

```bash
stm32cubeidec -nosplash \
  -application org.eclipse.cdt.managedbuilder.core.headlessbuild \
  -data .. \
  -cleanBuild Nucleo-Ethernet/Debug
```

> `-data ..` assumes the workspace is the parent directory of this project folder (typical CubeIDE layout). Adjust if your workspace root differs.

### Option C — Make (after first CubeIDE Debug build)

Once `Debug/makefile` exists:

```bash
cd Debug
make all
```

## Download / flash

Connect the Nucleo ST-Link USB port, then flash the ELF over SWD:

```bash
STM32_Programmer_CLI -c port=SWD -w Debug/Nucleo-Ethernet.elf -v -rst
```

Or from the `Debug` directory:

```bash
STM32_Programmer_CLI -c port=SWD -w Nucleo-Ethernet.elf -v -rst
```

Flags:

- `-w` write the image
- `-v` verify
- `-rst` reset and run

You can also flash from CubeIDE with **Run → Debug** using the project's ST-Link launch configuration.

## Using the web UI

1. Connect Ethernet and power/USB.
2. Wait for the red LED to stop flashing and the green LED to turn on.
3. Read the DHCP address from the serial console (USART3 @ 115200 8N1), or from your router’s DHCP client list.
4. Open `https://<board-ip>/` in a browser (port 443).
5. Accept the browser warning for the self-signed certificate.
6. Toggle **Blue** / **Red** LEDs; watch the **USER Button** badge update when you press B1.

## Project layout (high level)

```text
Core/Src/main.c              App logic: DHCP LEDs, CGI, SSI, HTTPS init
Core/Src/server_certs.c      Embedded PEM cert/key used by mbedTLS
Core/Src/hardware_rng.c      STM32 RNG entropy for mbedTLS
Core/Inc/mbedtls_config.h    mbedTLS feature configuration
SSL/selfsigned.crt|.key      Source PEM files (embedded into firmware)
LWIP/App/lwip.c              LwIP init + DHCP start
LWIP/Target/lwipopts.h       LwIP options (DHCP, HTTPD, HTTPS/ALTCP, CGI, SSI)
Middlewares/.../mbedTLS      mbedTLS library
Middlewares/.../altcp_tls    LwIP TLS port to mbedTLS
Middlewares/.../fsdata_custom.c   Embedded web content (generated)
tools/gen_fsdata.py          Regenerates fsdata_custom.c from HTML
Nucleo-Ethernet.ioc          CubeMX configuration
```

To refresh the embedded web files after editing the HTML in the generator:

```bash
python tools/gen_fsdata.py
```

If you replace the certificate or key under `SSL/`, regenerate the C arrays (or update `Core/Src/server_certs.c`) and rebuild.

## Notes

- Green LED is reserved for DHCP/link status and is not web-controllable.
- Button status uses HTTPS polling (~750 ms) with HTTP/1.1 keep-alive and TLS session cache. A full RSA handshake on Cortex-M is still relatively expensive; the first page load is the slowest.
- Browsers will warn about the self-signed certificate; that is expected for local development.
- If you regenerate code from the `.ioc`, preserve the `USER CODE` sections in `main.c` and confirm DHCP / HTTPD / HTTPS options in `lwipopts.h`.
- For much faster handshakes later, consider replacing the RSA cert with an ECDSA P-256 certificate.
