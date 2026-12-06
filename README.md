<h1 align="center">🥋 Autonomous Sumo Bot</h1>

<p align="center">
  <b>A fully autonomous mini-sumo robot that finds and pushes its opponent — while never leaving the ring.</b><br/>
  Built for <b>Cybernauts 2026</b> (NSU CEC rules).
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Arduino%20Nano-00878F?style=for-the-badge&logo=arduino&logoColor=white" />
  <img src="https://img.shields.io/badge/C++-00599C?style=for-the-badge&logo=cplusplus&logoColor=white" />
  <img src="https://img.shields.io/badge/Python-Simulator-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Autonomous-100%25-2EA44F?style=for-the-badge" />
</p>

<p align="center">
  <img src="images/sumobot.jpg" width="70%" alt="Autonomous Sumo Bot" />
</p>

---

## 📖 About

Two robots are placed in a circular ring and each tries to push the other out across the white border. Once the match starts, this bot receives **no remote control at all** — it senses the ring and the opponent and makes every decision on its own.

**Build philosophy:** win with *traction and torque*, not speed. Edge avoidance overrides everything else.

## ✨ Features

- 🧠 **Priority-based logic** — edge avoidance → attack → search, so survival always beats aggression
- 📡 **3× HC-SR04 ultrasonic sensors** (left, centre, right) for opponent detection
- ⚪ **2× TCRT5000 IR sensors** detect the white ring border
- ⚙️ **2× TB6612FNG motor drivers** with high-torque N20 metal-gear motors
- 🔋 **3S LiPo (11.1 V)** with an LM2596 buck converter for the logic
- ⏱️ Rule-compliant **5-second start delay** and kill switch
- 🖥️ **Python simulator** to test and tune the strategy before touching the real robot

## 🧩 Decision logic

```mermaid
flowchart TD
    S([Every loop]) --> E{Edge detected?}
    E -- Both sides --> B1[Reverse + spin ~180°]
    E -- Left only --> B2[Reverse + turn right]
    E -- Right only --> B3[Reverse + turn left]
    E -- No --> O{Opponent within<br/>attack distance?}
    O -- Centre --> A1[Full-speed charge]
    O -- Left / Right --> A2[Pivot toward it, then charge]
    O -- No --> SR[Search pattern: slow spin]
    B1 & B2 & B3 & A1 & A2 & SR --> S
```

The first rule that matches wins that cycle, so the bot will abandon a charge mid-attack if continuing would carry it off the ring.

## 🔌 Pin map (Arduino Nano)

| Function | Pin(s) |
|---|---|
| Left motor AIN1 / AIN2 / PWM | D4 / D7 / D5 |
| Right motor AIN1 / AIN2 / PWM | D8 / D11 / D6 |
| Driver standby (STBY) | D12 |
| Ultrasonic left TRIG / ECHO | A0 / A1 |
| Ultrasonic centre TRIG / ECHO | A2 / A3 |
| Ultrasonic right TRIG / ECHO | D9 / D10 |
| Edge sensor left / right | A6 / A7 |
| Start button | D2 (INPUT_PULLUP) |
| Status LED | D13 |

## 🔧 Parts list

| Component | Qty |
|---|:-:|
| Arduino Nano (ATmega328P) | 1 |
| TB6612FNG motor driver | 2 |
| N20 metal-gear DC motor (150–300 RPM) | 2 |
| HC-SR04 ultrasonic sensor | 3 |
| TCRT5000 IR reflectance module | 2 |
| 3S LiPo 11.1 V (850–1500 mAh) | 1 |
| LM2596 buck converter (→ 5 V) | 1 |
| Kill switch + start button | 1 + 1 |
| High-grip rubber wheels, steel/aluminium front wedge | — |

Full details, wiring and calibration steps are in **[docs/BUILD_GUIDE.md](docs/BUILD_GUIDE.md)**.

## 📁 Project structure

```
autonomous-sumo-bot/
├── firmware/sumo_bot/sumo_bot.ino   # Arduino firmware
├── simulator/                       # Pygame simulator (Python port of the firmware loop)
│   ├── main.py  arena.py  bot.py  controller.py
│   ├── opponent.py  physics.py  renderer.py  sensors.py
│   └── requirements.txt
└── docs/
    ├── BUILD_GUIDE.md               # Complete build guide
    └── LOGIC.md                     # Strategy explained in plain words
```

## 🚀 Getting started

### Flash the robot
1. Install the **NewPing** library in the Arduino IDE.
2. Open `firmware/sumo_bot/sumo_bot.ino`, select **Arduino Nano**, and upload.
3. Calibrate the edge sensors and attack distance (see the build guide).

### Run the simulator
```bash
cd simulator
pip install -r requirements.txt
python main.py --opponent stationary
python main.py --opponent chaser --seed 7
python main.py --opponent stationary --headless   # no window, just the result
```
Tune the constants in `controller.py`, run the simulator, then copy the winning values back to the `.ino`.

## 🛣️ Future improvements

- [ ] Non-blocking timers instead of `delay()`
- [ ] Rear edge sensors
- [ ] Strategy selection switch
- [ ] Median filtering on ultrasonic readings
- [ ] Acceleration ramping

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/K-Mahabub"><b>Mahabub Alam</b></a> ·
  <a href="https://mdmahabub.com">Portfolio</a> ·
  <a href="https://www.linkedin.com/in/mdmahabub-alam">LinkedIn</a>
</p>
