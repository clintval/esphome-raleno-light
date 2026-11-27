# esphome-raleno-light

[![Build Status](https://github.com/clintval/esphome-raleno-light/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/clintval/esphome-raleno-light/actions/workflows/ci.yml?query=branch%3Amain)
[![ESPHome](https://img.shields.io/badge/ESPHome-package-000000.svg)](https://esphome.io/components/packages.html)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Control a Raleno LED panel light from Home Assistant with an ESP32-C3 and ESPHome, while its rocker and knobs keep working.

<p align="center">
  <img src="docs/harness.png" width="100%" alt="3D render of the finished harness: an ESP32-C3 SuperMini wired to the panel's two knobs">
</p>

## Introduction

The Raleno PLV-S116 is a battery-powered, bi-color LED soft light with a power rocker, a brightness knob and a color knob.
This project puts an ESP32-C3 SuperMini between each knob and the panel's own controller, using a handful of resistors and no circuit board to design or order.
Home Assistant then gets the panel's full range: on and off, brightness, and color temperature from 3200 to 5600 K.
The knobs still work, and turning one takes over from Home Assistant.

To check your panel, open its back and look for `SL-116AI MAIN` on the main board and two knobs with three pins each, where the outer pins read about 2.8 V and 0 V with the panel on.

| Panel | Boards | Status |
| --- | --- | --- |
| Raleno PLV-S116 | `SL-116AI MAIN V02`, LED strip `SL-116A LED2 L1 V01` | Measured; harness being built |

If your panel works, please open an issue or pull request to add it.

> [!WARNING]
> This harness hasn't been installed in a panel yet. The firmware runs on a bare ESP32-C3 and the panel's voltages below were measured, but the finished build is still pending.

## Quick Start

Flash the ESP32-C3 SuperMini **before** wiring it into the panel. Open the [browser installer](https://clintval.github.io/esphome-raleno-light/) in Chrome or Edge, plug in the bare board and follow the steps.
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
> The 1N5819 diode in the ESP's power wire is what makes its USB-C safe to plug in once it's installed: without it, USB's 5 V feeds straight into the panel's battery. Keep the rocker on while USB is connected. Routine updates come over Wi-Fi.

## Entities

| Platform | Purpose |
| --- | --- |
| `light` | On and off, brightness, and color temperature from 3200 K (warm) to 5600 K (cool) |

Turning a knob updates the light in Home Assistant, and turning the rocker on always lights the panel at its last brightness and color.

## How It Works

The panel's controller reads each knob as a voltage: the outer pins carry a 2.82 V reference and ground, and the middle pin (the wiper) sweeps between them.
Near 0 V the brightness knob turns the LEDs off, and the color knob runs from warmest at 0 V to coolest at 2.82 V.

The harness lifts each knob's middle pin out of the board, so the ESP sits in between:

- The ESP reads the knob through 20 kΩ over 100 kΩ, which keeps its input under 2.45 V.
- It drives the controller's input through 1 kΩ into a 1 µF capacitor, which smooths its PWM into a steady voltage, and never asks for more than the 2.82 V reference.
- A 100 kΩ resistor also joins the knob to the controller's input. The ESP's 1 kΩ overpowers it, and the firmware corrects for the small pull that remains.

<p align="center">
  <img src="docs/wiring.svg" width="100%" alt="Wiring guide for the harness">
</p>

| What happens | Result |
| --- | --- |
| Home Assistant sets brightness or color | The controller sees that knob position, so the full range is available |
| Home Assistant turns the light off | Brightness goes to the knob's own off zone; the ESP stays online |
| A knob is turned | The light follows it, and Home Assistant updates |
| ESP booting, crashed or missing | Each knob reaches the controller through its 100 kΩ, so the panel works as stock |
| Wi-Fi or Home Assistant goes down | The light holds its state and the knobs keep working; the ESP waits rather than rebooting |
| Rocker off | The panel and the ESP both lose power, so Home Assistant can't turn it on until the rocker does |

## Hardware

### Measurements

Measured against the panel's ground (the yellow wire's pad by the rocker) with the rocker on:

| Point | Reading |
| --- | --- |
| Knob outer pins, seen from the back | 2.82 V (left) and 0 V (right) |
| Knob middle pin | 0 to 2.82 V, rising with the knob |
| Rocker's black lug | About 4.1 V, the battery after the switch |
| `+V` pad, where the LED strips connect | 6.4 to 6.7 V, boosted |

The knobs' traces run on the glued front of the main board, which is why the harness works at the knobs' pins instead of cutting traces.

### Build

<p align="center">
  <img src="docs/harness-top.png" width="49%" alt="Top view of the finished harness">
  <img src="docs/harness-knob.png" width="49%" alt="Close-up of one knob: the read wire on the clipped middle pin, and the 100 kΩ, 1 µF and drive wire on the back">
</p>

1. Flash the ESP32-C3 SuperMini with the [browser installer](https://clintval.github.io/esphome-raleno-light/) and add it to Home Assistant.
2. With the rocker off, desolder one knob's three pins and two mounting tabs with wick or a solder sucker, and lift it out.
3. Clip the knob's middle pin short. Solder a thin read wire to the stub and cover the joint in Kapton.
4. Refit the knob a few millimeters high and solder only its outer pins and mounting tabs. Run the read wire around the board's edge to the back.
5. On the back, solder a thin drive wire, a 100 kΩ resistor and a 1 µF capacitor into the empty middle hole. Splice the resistor's other lead to the read wire under heat shrink, and solder the capacitor's other lead to the knob's right (ground) pin.
6. Repeat for the other knob.
7. At the ESP, solder a 100 kΩ resistor from `GPIO0` to `GND` and another from `GPIO1` to `GND`. Join the brightness read wire to `GPIO0` and the color read wire to `GPIO1`, each through 20 kΩ. Join the brightness drive wire to `GPIO5` and the color drive wire to `GPIO6`, each through 1 kΩ. Cover the inline resistors in heat shrink.
8. Power the ESP from the rocker's black lug to `5V` through a 1N5819 diode, band toward the ESP, and the yellow wire's ground pad to `GND`. Never use the `+V` pad.
9. Wrap the ESP in Kapton and tape the wires down so no joint takes strain. Keep the ESP's antenna end away from the metal plate over the battery.
10. Turn the rocker on. The light should come on, follow Home Assistant, and follow either knob when it turns.

To undo the harness, jumper each knob's stub back into its middle hole.

### Bill of Materials

| Qty | Part | Where to order |
| --- | --- | --- |
| 1 | ESP32-C3 SuperMini | [Amazon](https://www.amazon.com/s?k=ESP32-C3+SuperMini) |
| 4 | 100 kΩ resistor, 1/4 W | Any |
| 2 | 20 kΩ resistor, 1/4 W | Any |
| 2 | 1 kΩ resistor, 1/4 W | Any |
| 2 | 1 µF ceramic capacitor (1 to 4.7 µF works) | Any |
| 1 | 1N5819 Schottky diode | Any |
| 1 | 30 AWG wire-wrap (Kynar) wire, for the four knob wires | [Amazon](https://www.amazon.com/s?k=30+AWG+kynar+wire+wrap) |
| 1 | 22 to 26 AWG stranded hookup wire, for power | Any |
| 1 | Heat shrink and Kapton tape | Any |

### Calibration

Set these in your config's `substitutions` if your panel differs:

| Setting | Default | What it does |
| --- | --- | --- |
| `off_zone` | `0.15` | The brightness knob's voltage where the LEDs first light. Measure it at the knob's middle pin; Home Assistant's 1% sits just above it |
| `reference` | `2.82` | The voltage on the knob's left outer pin |
| `knob_threshold` | `0.10` | How far a knob must move, in volts, before it takes over from Home Assistant |

## Development and Testing

See the [contributing guide](./CONTRIBUTING.md) for more information.

## License

MIT
