

# EV Battery Management System (BMS): Hardware-in-the-Loop Calculus 1 Validation

## Project Overview
This repository contains a Hardware-in-the-Loop (HIL) Battery Management System (BMS) simulation designed to evaluate numerical integration and differentiation algorithms under embedded sensor constraints. A virtual Raspberry Pi Pico (Wokwi) generates 12-bit quantized voltage and current telemetry across four operating edge cases, while a Python analysis pipeline benchmarks these hardware streams against NASA lithium-ion discharge datasets. Quantitative error bounds compare Riemann-sum charge integration ($Q = \int I(t)\,dt$) with finite-difference incremental capacity estimation ($\frac{dQ}{dV}$).

## Hardware & Circuit Architecture (`firmware/diagram.json`)
The simulated embedded testbed models a low-cost EV battery telemetry node:

* **Microcontroller:** Raspberry Pi Pico (ARM Cortex-M0+) running MicroPython.
* **12-Bit ADC Quantization (`0–4095` steps):** Simulates analog-to-digital hardware resolution limits ($\approx 0.29\text{ mV}$ per voltage step) in place of idealized floating-point numbers.
* **8-Pixel NeoPixel RGB Gauge (`GP16`):** Displays real-time State-of-Charge (SoC), ADC bit-stepping, and operating mode transitions.
* **Discrete Alert Indicators (`GP14` Red LED & `GP15` Cyan LED):** Provide hardware-level visual flags for zero-change quantization stalls ($\Delta V = 0$), processor sleep states, cold-start voltage sag, and regenerative braking current reversals.

## Firmware Execution Pipeline (`firmware/main.py`)
1. **Physical Signal Synthesis:** Generates time-varying terminal voltage $V(t)$ and bidirectional current $I(t)$ across four distinct driving edge cases.
2. **Hardware Quantization Pipeline:** Scales continuous physical values into raw 12-bit integers (`raw_12bit_V` and `raw_12bit_I`) via integer truncation, reconstructing discrete sensor measurements to match production BMS hardware.
3. **Deterministic Telemetry Logging:** Streams timestamped CSV rows (`time_s,adc_12bit_V,voltage_V,current_A,sag_active,sample_dt_s`) over UART serial at configurable sampling intervals ($\Delta t = 1\text{s}$ active vs. $\Delta t = 5\text{s}$ low-power sleep).

## Hardware Stress-Test Scenarios (`data/`)

| Scenario | Real-World EV Condition | Hardware LED Behavior | Calculus 1 Mathematical Significance |
| :--- | :--- | :--- | :--- |
| **A: ADC Quantization** | Flat lithium-ion discharge plateau with minimal voltage change. | **Red LED** illuminates when consecutive samples land on the identical integer step ($\Delta V = 0$). | Exposes denominator blow-up in secant derivatives ($\frac{\Delta Q}{\Delta V} \to \pm\infty$) caused by finite sensor resolution. |
| **B: Low-Power Sleep Mode** | Coarse telemetry sampling ($\Delta t = 5\text{s}$) to conserve microcontroller power. | **Red LED** remains lit during sleep intervals; **Cyan LED** pulses on wake. | Demonstrates Mean Value Theorem (MVT) breakdown on coarse grids, comparing Left ($L_n$), Right ($R_n$), and Trapezoidal ($T_n$) Riemann sums against secant slopes. |
| **C: Winter Cold-Start Sag** | Sudden $-0.35\text{ V}$ internal-resistance drop during high-current cold starts. | **8-LED bar** and **Red Alert LED** flash red during sag events. | Contrasts transient derivative divergence ($\frac{dQ}{dV}$ spike) against Riemann integration ($\int I(t)\,dt$), confirming net charge conservation. |
| **D: Regenerative Braking** | Rapid current reversal from $-4.0\text{ A}$ discharge to $+3.5\text{ A}$ charging. | **Cyan REGEN LED** illuminates and RGB bar shifts from green to cyan when $I(t) > 0$. | Evaluates $\frac{0}{0}$ non-differentiable corners at $I(t) = 0$ and distinguishes net displacement ($\int I(t)\,dt$) from total electrochemical throughput ($\int \lvert I(t)\rvert\,dt$). |

## Repository Structure

* `firmware/` — MicroPython source code (`main.py`) and Wokwi hardware wiring (`diagram.json`).
* `data/` — Timestamped 12-bit telemetry CSV exports for Scenarios A–D.
* `analysis/` — Google Colab Python notebook comparing numerical integration and differentiation error bounds across NASA lab data and Wokwi HIL telemetry.
