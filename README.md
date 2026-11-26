# esphome-raleno-light

[![Build Status](https://github.com/clintval/esphome-raleno-light/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/clintval/esphome-raleno-light/actions/workflows/ci.yml?query=branch%3Amain)
[![ESPHome](https://img.shields.io/badge/ESPHome-package-000000.svg)](https://esphome.io/components/packages.html)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Control a Raleno LED panel light from Home Assistant with an ESP32-C3 and ESPHome, while its rocker and knobs keep working.

<p align="center">
  <img src="docs/harness.png" width="100%" alt="3D render of the finished harness: an ESP32-C3 SuperMini wired to two transistors in heat shrink">
</p>

## Introduction

The Raleno PLV-S116 is a battery-powered, bi-color LED soft light with a power rocker, a brightness knob and a color knob.
This project adds a small harness inside it: an ESP32-C3 SuperMini and one transistor in each LED color's wire, with no circuit board to design or order.
Home Assistant then turns the panel on and off, dims it and sets its color temperature from 3200 to 5600 K.

To check your panel, open its back and look for `SL-116AI MAIN` on the main board, `SL-116A` on the LED strips, and three wire pads labeled `+V`, `-A` and `-B` where the strips connect.

| Panel | Boards | Status |
| --- | --- | --- |
| Raleno PLV-S116 | `SL-116AI MAIN V02`, LED strip `SL-116A LED2 L1 V01` | Measured; harness being built |

If your panel works, please open an issue or pull request to add it.

> [!WARNING]
> This harness hasn't been installed in a panel yet. The firmware runs on a bare ESP32-C3 and the panel's voltages below were measured, but the finished build is still pending.

## Quick Start

Flash the ESP32-C3 SuperMini **before** wiring it into the panel. Open the [browser installer](https://clintval.github.io/esphome-raleno-light/) in Chrome or Edge, plug in the bare board and follow the steps. It goes live with the first release.
The prebuilt firmware holds no secrets: Wi-Fi is set over USB, Home Assistant sets the encryption key within 15 minutes of power-up, and updates only come over HTTPS from this repository's releases.

To build your own firmware instead, pull in the panel package:

```yaml
substitutions:
  name: raleno-light
  friendly_name: Desk Light

esphome:
  name: ${name}
  friendly_name: ${friendly_name}

packages:
  light: github://clintval/esphome-raleno-light/example/light.yaml@main

api:
  encryption:
    key: !secret api_encryption_key

ota:
  - platform: esphome

wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
```

A complete config is in [`example/raleno-light.yaml`](example/raleno-light.yaml), and the package itself is [`example/light.yaml`](example/light.yaml).
For two or more panels, give each its own `name` and `friendly_name`.

> [!CAUTION]
> Once the ESP is wired into the panel, never plug USB into it. The USB 5 V would feed straight into the panel's battery line. Update it over Wi-Fi instead.

## Entities

| Platform | Purpose |
| --- | --- |
| `light` | On and off, brightness, and color temperature from 3200 K (warm) to 5600 K (cool) |

Turning the rocker on always lights the panel, at its last brightness and color, so the rocker works like an ordinary light switch even without Wi-Fi.

## How It Works

The panel's own controller reads the two knobs, boosts the battery to about 6.7 V on the `+V` pad, and sets the current through each LED color by how hard it pulls that color's return wire to ground at `-A` (warm) or `-B` (cool).
The harness puts an AO3400A transistor in each return wire. The ESP switches them rapidly (PWM, 1 kHz by default) to dim each color, and switches them off to turn the light off.

<p align="center">
  <img src="docs/wiring.svg" width="100%" alt="Wiring guide for the harness">
</p>

| What happens | Result |
| --- | --- |
| Rocker off | The panel and the ESP both lose power, as they did before |
| Rocker on, ESP booting, crashed or missing | 10 kΩ pull-ups hold both transistors on, so the panel works as stock |
| Home Assistant sets brightness or color | The ESP dims each color below what the knobs allow |
| Home Assistant turns the light off | Both transistors switch off; the panel stays powered and the ESP stays online |
| Wi-Fi or Home Assistant goes down | The light holds its state and the knobs keep working; the ESP waits rather than rebooting, so the LEDs never flash. Turn the rocker off and on to get light back if it was off |

### What Home Assistant can and can't do

A transistor in series can only take light away, so the knobs still set the ceiling:

| Control | Behavior with the harness |
| --- | --- |
| Rocker | Unchanged. Off cuts the ESP too, so Home Assistant can't turn the panel on from a switched-off rocker, and the light reads as unavailable |
| Brightness knob | Sets the maximum. Home Assistant's 100% means "as bright as the knob allows" |
| Color knob | Sets each color's maximum. With the knob fully warm, the cool LEDs are already off, so Home Assistant can't make the light cooler |
| Home Assistant | Can't make the panel brighter than the knobs, and doesn't know where the knobs are |

For the widest range from Home Assistant, leave the brightness knob at full and the color knob in the middle.
Pure warm or pure cool from Home Assistant is then dimmer than the knob turned fully to that end, because each color only runs at its middle-setting current.

## Hardware

### Measurements

Measured against the panel's ground (the yellow wire's pad by the rocker) with the rocker on:

| Knobs | `-A` | `-B` | `+V` |
| --- | --- | --- | --- |
| Full brightness, full warm | 0.39 V | 1.87 V | 6.69 V |
| Full brightness, full cool | 1.53 V | 0.45 V | 6.42 V |
| Half brightness, middle color | 0.97 V | 0.66 V | |

A lit channel sits at about 0.4 V, so the ESP's 3.3 V gives each transistor about 2.9 V of gate drive.
The rocker's black lug reads about 4.1 V (the battery, after the switch), and the brightness knob's wiper sweeps 0 to 2.82 V.
The knobs' own wiring runs on the glued front of the main board, which is why the harness works on the LED wires instead.

### Build

<p align="center">
  <img src="docs/harness-top.png" width="80%" alt="Top view of the finished harness">
</p>

1. Flash the ESP32-C3 SuperMini with the [browser installer](https://clintval.github.io/esphome-raleno-light/) and add it to Home Assistant.
2. At the ESP, solder a 10 kΩ resistor from `3V3` to `GPIO5` and another from `3V3` to `GPIO6`. Add a 100 Ω resistor in series on a thin gate wire from each GPIO, under heat shrink.
3. Solder each AO3400A to a SOT-23 adapter board, where pad 1 is the gate, pad 2 the source and pad 3 the drain.
4. With the rocker off, desolder the white wire from `-A` and the black wire from `-B`.
5. Wire transistor A: drain to the white wire, source to `-A`, gate to the `GPIO5` wire. Wire transistor B the same way with the black wire, `-B` and `GPIO6`. Use 26 AWG or thicker for the drain and source wires; they carry up to about 1.5 A.
6. Power the ESP from the rocker's black lug to `5V`, and the yellow wire's ground pad to `GND`. Never use the `+V` pad.
7. Cover each transistor in heat shrink, wrap the ESP in Kapton tape, and tape the wires down so no joint takes strain. Keep the ESP's antenna end away from the metal plate over the battery.
8. Turn the rocker on. The light should come on, then follow Home Assistant.

### Bill of Materials

| Qty | Part | Where to order |
| --- | --- | --- |
| 1 | ESP32-C3 SuperMini | [Amazon](https://www.amazon.com/s?k=ESP32-C3+SuperMini) |
| 2 | AO3400A N-channel MOSFET, SOT-23 (marked `A09T`) | [Amazon](https://www.amazon.com/s?k=AO3400A+SOT-23) |
| 2 | SOT-23 to SIP3 adapter board (optional, easier than soldering to the bare legs) | [Amazon](https://www.amazon.com/s?k=SOT23-3+to+DIP+SIP3+adapter) |
| 2 | 10 kΩ resistor, 1/4 W | Any |
| 2 | 100 Ω resistor, 1/4 W | Any |
| 1 | 30 AWG wire-wrap (Kynar) wire, for the gate wires | [Amazon](https://www.amazon.com/s?k=30+AWG+kynar+wire+wrap) |
| 1 | 22 to 26 AWG stranded hookup wire, for power and the LED wires | Any |
| 1 | Heat shrink and Kapton tape | Any |

### Calibration

The two LED colors aren't matched exactly. If a middle color looks tinted, lower `warm_max_power` or `cool_max_power` in your config:

```yaml
substitutions:
  cool_max_power: "85%"
```

If dimming flickers or bands on a phone camera, the ESP's PWM is beating against the panel's own regulation; try another `pwm_frequency`, such as `500Hz` or `4000Hz`.

## Development and Testing

See the [contributing guide](./CONTRIBUTING.md) for more information.

## License

MIT
