import time
import math
import neopixel
from machine import Pin

# ==========================================
# PICK YOUR SCENARIO HERE: "A", "B", "C", or "D"
SCENARIO = "C"
# ==========================================

DURATION_S = 35.0
sample_dt_s = 5.0 if SCENARIO == "B" else 1.0

# Hardware Light Controls (Matches your existing diagram.json)
np = neopixel.NeoPixel(Pin(16), 8)  # 8-LED RGB Strip
led_left = Pin(14, Pin.OUT)         # Red LED (Left)
led_right = Pin(15, Pin.OUT)        # Cyan LED (Right)
led_board = Pin(25, Pin.OUT)        # Onboard Pico LED

prev_raw_V = None

def update_lights(scenario, raw_V, voltage, current, sag_active):
    global prev_raw_V
    led_board.toggle()

    if scenario == "A":
        # Highlight ADC Quantization: Red LED = Stuck on same ADC step (dV = 0!), Cyan LED = New step
        is_stuck = (prev_raw_V is not None and raw_V == prev_raw_V)
        led_left.value(1 if is_stuck else 0)
        led_right.value(0 if is_stuck else 1)

        # Light up 1..8 pixels cycling by the lowest 3 bits of the 12-bit ADC integer
        bit_pos = raw_V % 8
        for i in range(8):
            if i == bit_pos:
                np[i] = (255, 40, 0) if is_stuck else (255, 190, 0)
            else:
                np[i] = (10, 10, 18)

    elif scenario == "B":
        # Sleep Mode: Left Red LED stays ON while sleeping; Right Cyan LED flashes on wake
        led_left.value(0)
        led_right.value(1)

        soc = max(0.0, min(1.0, (voltage - 3.00) / 1.20))
        lit_count = max(1, int(round(soc * 8)))
        color = (0, 255, 80) if lit_count > 4 else (255, 140, 0)
        for i in range(8):
            np[i] = color if i < lit_count else (10, 10, 15)

    else:
        # Scenarios C & D: Winter Sag & Regenerative Braking
        led_left.value(1 if sag_active else 0)
        led_right.value(1 if current > 0.1 else 0)

        soc = max(0.0, min(1.0, (voltage - 3.00) / 1.20))
        lit_count = max(1, int(round(soc * 8)))
        if sag_active:
            color = (255, 20, 0)
        elif current > 0.1:
            color = (0, 220, 255)
        else:
            color = (0, 255, 80)

        for i in range(8):
            np[i] = color if i < lit_count else (10, 10, 15)

    np.write()
    prev_raw_V = raw_V

start_ms = time.ticks_ms()
last_sample_ms = -int(sample_dt_s * 1000)

print("time_s,adc_12bit_V,voltage_V,current_A,sag_active,sample_dt_s")

while True:
    now_ms = time.ticks_diff(time.ticks_ms(), start_ms)
    t = now_ms / 1000.0

    if t > DURATION_S:
        led_left.value(0)
        led_right.value(0)
        print(f"[BMS_TELEMETRY] Scenario {SCENARIO} acquisition complete (N={int(DURATION_S // sample_dt_s)} samples, 12-bit ADC).")
        break

    # In Scenario B, turn off wake flash after 350ms and show Red "Sleeping" LED
    if SCENARIO == "B" and time.ticks_diff(now_ms, last_sample_ms) > 350:
        led_right.value(0)
        led_left.value(1)

    if time.ticks_diff(now_ms, last_sample_ms) >= int(sample_dt_s * 1000):
        last_sample_ms = now_ms
        sag_active = 0

        if SCENARIO == "A":
            # Slower 0.006V drop across 35s creates realistic repeated ADC steps (dV = 0)
            true_V = 3.72 - (t / DURATION_S) * 0.006
            true_I = -2.00
        elif SCENARIO == "B":
            true_V = 4.20 - 0.90 * ((t / DURATION_S) ** 1.4)
            true_I = -2.50 - 0.50 * math.sin(t / 4.0)
        elif SCENARIO == "C":
            true_V = 3.85 - (t / DURATION_S) * 0.05
            true_I = -1.50
            if (8.0 <= t <= 11.0) or (20.0 <= t <= 23.0):
                true_V -= 0.35
                true_I = -4.80
                sag_active = 1
        elif SCENARIO == "D":
            true_I = -4.0 * math.cos(2 * math.pi * t / 18.0)
            true_V = 3.75 + 0.06 * true_I - (t / DURATION_S) * 0.04

        raw_12bit_V = max(0, min(4095, int(((true_V - 3.00) / 1.20) * 4095)))
        raw_12bit_I = max(0, min(4095, int(((true_I + 5.00) / 10.00) * 4095)))

        quant_V = 3.00 + (raw_12bit_V / 4095.0) * 1.20
        quant_I = -5.00 + (raw_12bit_I / 4095.0) * 10.00

        update_lights(SCENARIO, raw_12bit_V, quant_V, quant_I, sag_active)
        print(f"{t:.2f},{raw_12bit_V},{quant_V:.4f},{quant_I:.3f},{sag_active},{int(sample_dt_s)}")

    time.sleep_ms(10)
