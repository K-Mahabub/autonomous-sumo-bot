# Robo-Sumo Bot — Complete Build Guide
## Cybernauts 2026 (NSU CEC) — Revised Edition

> Updated for: **3× HC-SR04 ultrasonic sensors** (opponent detection) + **2× TB6612FNG motor drivers** (one per motor) + N20 motors + TCRT5000 edge sensors + Arduino Nano.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Rulebook Compliance Summary](#2-rulebook-compliance-summary)
3. [Final Parts List](#3-final-parts-list)
4. [Why This Setup Works (and Its Trade-offs)](#4-why-this-setup-works-and-its-trade-offs)
5. [Mechanical Design](#5-mechanical-design)
6. [Wiring & Pin Assignment](#6-wiring--pin-assignment)
7. [Strategy & Algorithm](#7-strategy--algorithm)
8. [Full Arduino Code](#8-full-arduino-code)
9. [Calibration Guide](#9-calibration-guide)
10. [Pre-Competition Checklist](#10-pre-competition-checklist)
11. [Beginner Safety Warnings](#11-beginner-safety-warnings)
12. [Future Improvements](#12-future-improvements)

---

## 1. Overview

This guide builds an **autonomous mini-sumo robot** that competes in a 70–80 cm circular ring. Two robots face off; first one pushed out (touches the white border) loses the round. Match is won in best-of-three rounds.

**Build philosophy:** Win with traction and torque, not speed. Edge avoidance overrides everything else.

---

## 2. Rulebook Compliance Summary

| Rule | Limit | Our Build |
|------|-------|-----------|
| Max mass | 850 g | ~500–700 g target |
| Footprint | 15 × 20 cm | Within limits |
| Height | No limit | Low profile preferred |
| Max voltage | 12.6 V (3-cell) | 11.1 V 3S LiPo |
| Suction/magnets/adhesive wheels | Forbidden | High-grip rubber only |
| Kill switch | Required | Toggle switch in battery line |
| Starting mechanism | Required | Push button + 5s code delay |
| 5-second startup delay | Required | Hardcoded in `setup()` |
| Autonomous only | Required | No radio modules |
| Safety (no flames/fluids/debris/etc.) | Required | Clean mechanical design |

---

## 3. Final Parts List

### Core Electronics

| Component | Quantity | Notes |
|-----------|----------|-------|
| Arduino Nano | 1 | ATmega328P, USB-programmable |
| TB6612FNG motor driver (1A) | **2** | One per motor — channel A used, channel B unused |
| N20 metal-gear DC motor (150–300 RPM, 6 V) | 2 | High torque, metal gears |
| HC-SR04 ultrasonic sensor | **3** | Opponent detection — front-L, center, front-R |
| TCRT5000 IR reflectance module | 2 | Edge detection — front-left and front-right corners |
| 3S LiPo battery (11.1 V, 850–1500 mAh) | 1 | Use higher mAh as ballast |
| LM2596 buck converter | 1 | Steps 11.1 V down to 5 V for Nano & sensors |
| SPST toggle switch (kill switch) | 1 | Rated 5 A+ |
| Push button (momentary) | 1 | Start button |

### Mechanical

| Component | Quantity | Notes |
|-----------|----------|-------|
| High-grip rubber wheels (40–50 mm) | 2 | Match N20 shaft |
| N20 motor brackets | 2 | Aluminum or 3D-printed |
| Caster ball or low-friction skid | 1–2 | Front/rear support |
| Chassis material | — | 3D-printed PLA, laser-cut acrylic, or aluminum |
| Steel/aluminum front wedge | 1 | Your scoop weapon — angled 30–45° |
| Screws, standoffs, nuts | — | M3 typically |

### Wiring & Misc

| Component | Quantity | Notes |
|-----------|----------|-------|
| Jumper wires | — | Solid-core preferred for chassis |
| Heat shrink tubing | — | For motor leads |
| Velcro / battery strap | 1 | Battery must stay put under hits |
| LiPo balance charger | 1 | Proper one (IMAX B6, etc.) |
| Spare 3S LiPo | 1 | Recommended for competition day |

---

## 4. Why This Setup Works (and Its Trade-offs)

### 3× HC-SR04 ultrasonic sensors — what to know

**Strengths:**
- Cheap and widely available
- Good range (2–400 cm — way more than needed)
- Works in any lighting (sound doesn't care about IR interference)

**Limitations you must design around:**
- **~3 cm dead zone** — when the opponent is touching your wedge, ultrasonic can't see them. Your **edge sensors and momentum** carry you through close combat.
- **15° beam cone** — multiple sensors interfere if pinged simultaneously. **Solution: ping them one at a time** with ~30 ms between pings, using the NewPing library.
- **Slower update rate** — pinging 3 sensors sequentially takes ~90–100 ms vs. ~38 ms for analog reading three sensors at once.

### 2× TB6612FNG (one per motor)

**Why this is actually fine for your build:**
- Each TB6612FNG channel handles **1.2 A continuous, 3.2 A peak**
- N20 motors at 150–300 RPM draw ~150–300 mA normally, ~800 mA–1 A under stall
- One full chip per motor gives you headroom — you're using ~half the chip's capacity per motor
- **Channel B on each chip is unused** — you can wire it up later if you ever want a 4-motor (4WD) sumo bot
- Cleaner wiring than splitting a single chip across both motors

**Heads up:** TB6612FNG modules from different sellers have slightly different breakout pin orders. The wiring table below uses the most common pinout — **verify against the silkscreen on your actual module**.

### What you're giving up vs. Sharp IR + DRV8833

- Slightly slower opponent detection (~100 ms vs ~40 ms full sweep)
- Slightly less torque headroom under sustained pushing (TB6612 at 1 A vs DRV8833 at 1.2 A — small difference)
- These are real trade-offs, but **the bot will still be competitive** — many winning sumo bots have used ultrasonics.

---

## 5. Mechanical Design

```
       FRONT (attack side)
   ┌─────────────────────┐
   │  ╲ steel wedge ╱    │  ← angled blade scoops opponent
   │   EDGE-L  EDGE-R    │  ← TCRT5000 facing down, near front edge
   │  US-L  US-C  US-R   │  ← 3× HC-SR04, fan pattern (front, ±25°)
   │                     │
   │  [Nano] [Driver A]  │
   │         [Driver B]  │
   │                     │
   │   ⊙ M-L   M-R ⊙     │  ← N20 motors with rubber wheels
   │                     │
   │   ┌─────────────┐   │
   │   │  3S LiPo    │   │  ← battery low and centered for stability
   │   └─────────────┘   │
   │   [Kill Switch]     │
   │   [Start Button]    │
   └─────────────────────┘
        REAR
```

### Key Design Tips

- **Stay under 850 g**, 15 × 20 cm footprint, no height limit.
- **Front wedge angle**: 30–45° from horizontal, blade edge as close to the floor as possible (~1–2 mm gap).
- **Weight distribution**: 60–70% of weight over the drive wheels for traction. Battery low and centered.
- **Wheelbase**: As wide as possible (close to 15 cm) for stability — harder to flip.
- **Edge sensors**: Mount near the front corners, **3–5 mm off the ground**, pointing straight down.
- **Ultrasonic fan**: Center HC-SR04 straight ahead, left/right angled outward by ~25–30°. Keep them at the **same height** above the floor (~3–5 cm) so they don't pick up the wedge or the ground.
- **Mount HC-SR04 modules away from the motors** — motor vibration can corrupt ultrasonic readings. Use foam pads or rubber grommets if possible.
- **Kill switch**: Top-mounted toggle, easy to reach.

---

## 6. Wiring & Pin Assignment

### Arduino Nano Pin Map

We have 3× HC-SR04 (6 digital pins) + 2 edge sensors (2 analog) + 2 motor drivers (8 pins for full setup, but we'll be efficient) + start button + LED = need to be careful about pin usage.

**Standby trick:** Both TB6612FNG STBY pins tie together to one Arduino pin — this saves a pin.

| Component | Nano Pin | Type | Notes |
|-----------|----------|------|-------|
| **Driver A (LEFT motor) — TB6612FNG #1** | | | Using channel A of chip #1 |
| AIN1 | D4 | Digital out | Left motor direction A |
| AIN2 | D7 | Digital out | Left motor direction B |
| PWMA | D5 | PWM out | Left motor speed |
| **Driver B (RIGHT motor) — TB6612FNG #2** | | | Using channel A of chip #2 |
| AIN1 | D8 | Digital out | Right motor direction A |
| AIN2 | D11 | Digital out | Right motor direction B |
| PWMA | D6 | PWM out | Right motor speed |
| **Shared driver pins** | | | |
| STBY (both chips tied together) | D12 | Digital out | HIGH to enable both drivers |
| **HC-SR04 Ultrasonics** | | | |
| US-LEFT Trig | A0 | Digital out | Used as digital pin |
| US-LEFT Echo | A1 | Digital in | Used as digital pin |
| US-CENTER Trig | A2 | Digital out | Used as digital pin |
| US-CENTER Echo | A3 | Digital in | Used as digital pin |
| US-RIGHT Trig | D9 | Digital out | |
| US-RIGHT Echo | D10 | Digital in | |
| **TCRT5000 Edge Sensors** | | | |
| EDGE-LEFT | A6 | Analog in | A6/A7 are analog-only on Nano |
| EDGE-RIGHT | A7 | Analog in | A6/A7 are analog-only on Nano |
| **Control** | | | |
| Start button | D2 | Digital in (pullup) | Button to GND |
| Status LED | D13 | Digital out | Built-in LED |

### Wiring diagram per TB6612FNG module

Each chip has these terminals:
```
                ┌──────────────────────┐
                │     TB6612FNG        │
   VM ─ batt+ ──┤ VM              VCC  ├── 5V
   GND ────────┤ GND             AO1   ├── Motor terminal 1
   STBY ◄── D12┤ STBY            AO2   ├── Motor terminal 2
   AIN1 ◄── D4 ┤ AIN1            BO1   ├── (unused)
   AIN2 ◄── D7 ┤ AIN2            BO2   ├── (unused)
   PWMA ◄── D5 ┤ PWMA            PWMB  ├── (unused, tie to GND)
                │                BIN1  ├── (unused, tie to GND)
                │                BIN2  ├── (unused, tie to GND)
                │                GND   ├── GND (common)
                └──────────────────────┘
```

**Note:** Unused inputs (BIN1, BIN2, PWMB) should be tied to GND, not left floating. The same wiring repeats for the second chip (substituting D8/D11/D6 for AIN1/AIN2/PWMA).

### Power Wiring

```
3S LiPo (11.1V) ──► Kill Switch ──┬──► Driver #1 VM
                                  ├──► Driver #2 VM
                                  │
                                  └──► LM2596 Buck ──► 5V Rail
                                                         │
                                                         ├──► Arduino Nano VIN
                                                         ├──► Driver #1 VCC (logic)
                                                         ├──► Driver #2 VCC (logic)
                                                         ├──► HC-SR04 sensors (×3)
                                                         └──► TCRT5000 modules (×2)
                                  
All grounds tied together (motors, drivers, Nano, sensors, battery)
```

### Critical Wiring Notes

- **Don't power the Nano from USB and battery at the same time** during testing.
- **Common ground is essential** — all components share one ground rail.
- **Twist motor wires** to reduce electrical noise that can confuse sensors.
- **Place 100 µF capacitor across each motor's terminals** if you see sensor glitches — ultrasonics are sensitive to motor noise.
- **HC-SR04 needs 5 V** — not 3.3 V. Power it from the 5 V rail.
- **Mount ultrasonics on rubber grommets or foam** to isolate motor vibration.

---

## 7. Strategy & Algorithm

### Priority Hierarchy (highest to lowest)

```
        ┌─────────┐
        │  IDLE   │ ← waiting for start button
        └────┬────┘
             │ button pressed
             ↓
        ┌─────────┐
        │ DELAY   │ ← wait 5 seconds (rulebook §7)
        └────┬────┘
             │ 5s elapsed
             ↓
   ┌─────────────────────────────┐
   │     MAIN LOOP (forever)     │
   │                             │
   │  Read edge sensors  ────────┼──→ if edge: AVOID
   │  Ping ultrasonics ──────────┼──→ if seen: ATTACK
   │  else ──────────────────────┼──→ SEARCH
   └─────────────────────────────┘
```

### How we handle 3 ultrasonics

We **ping them sequentially**, one per loop iteration, in a rotating order: Left → Center → Right → Left → ... Each ping takes about 20–30 ms (timeout-limited), so we cycle through all three in roughly 60–90 ms.

This is fast enough for sumo — opponents at 60 cm moving at maximum sumo speed (~0.3 m/s) cover only ~2–3 cm during a full sweep. We don't need every sensor every loop; we just need to keep them updated.

**Critical:** Edge sensor checks happen on **every** loop iteration, not just after an ultrasonic ping. Edge avoidance must never wait for a sensor sweep.

### Behavior Rules

**Priority 1 — EDGE AVOIDANCE** (overrides everything):
- Left edge sensor sees white → reverse briefly, spin RIGHT ~90°
- Right edge sensor sees white → reverse briefly, spin LEFT ~90°
- Both trigger → reverse longer, spin 180°

**Priority 2 — ATTACK**:
- Center US sees opponent (closest of the three) → both motors FULL FORWARD (ram!)
- Left US has the closest reading → pivot-forward left
- Right US has the closest reading → pivot-forward right

**Priority 3 — SEARCH**:
- Nothing seen within ATTACK_DISTANCE → spin slowly in place to scan the ring

### Why Edge Avoidance Comes First

The most common way sumo bots lose is by chasing the opponent right off the ring. Edge sensors must interrupt attack behavior immediately — no exceptions.

---

## 8. Full Arduino Code

Save the code below as `sumo_bot.ino` and upload to your Arduino Nano. **You must install the `NewPing` library first** via Arduino IDE → Tools → Manage Libraries → search "NewPing" by Tim Eckel.

```cpp
/* ============================================================================
 *  ROBO-SUMO BOT - Cybernauts 2026
 *  ----------------------------------------------------------------------------
 *  Hardware:
 *    - Arduino Nano
 *    - 2x TB6612FNG motor drivers (one per motor, channel A used)
 *    - 2x N20 metal-gear motors (150-300 RPM, 6V)
 *    - 3x HC-SR04 ultrasonic sensors (front-L, front-C, front-R)
 *    - 2x TCRT5000 IR reflectance sensors (edge detection, front corners)
 *    - 3S LiPo battery (11.1V nominal) with kill switch
 *    - Start button
 *
 *  REQUIRED LIBRARY: NewPing by Tim Eckel
 *    Install via Arduino IDE -> Tools -> Manage Libraries -> "NewPing"
 *
 *  Rulebook compliance (Cybernauts 2026):
 *    - 5-second mandatory delay after activation         (§7)
 *    - Kill switch present                                (§4.7)
 *    - Fully autonomous - no remote signals               (§3)
 *    - Lose if any part crosses the white border          (§7)
 *
 *  Strategy priority (highest to lowest):
 *    1. EDGE AVOIDANCE  - never drive off the ring
 *    2. ATTACK          - charge any opponent we see
 *    3. SEARCH          - rotate to find opponent
 * ============================================================================ */

#include <NewPing.h>


// ============================================================================
// PIN DEFINITIONS
// ============================================================================

// --- LEFT MOTOR DRIVER (TB6612FNG #1, channel A) ---
#define M_LEFT_AIN1   4   // Direction pin 1 (digital)
#define M_LEFT_AIN2   7   // Direction pin 2 (digital)
#define M_LEFT_PWM    5   // Speed (PWM)

// --- RIGHT MOTOR DRIVER (TB6612FNG #2, channel A) ---
#define M_RIGHT_AIN1  8   // Direction pin 1 (digital)
#define M_RIGHT_AIN2  11  // Direction pin 2 (digital)
#define M_RIGHT_PWM   6   // Speed (PWM)

// --- SHARED STANDBY (both chips' STBY pins tied to this pin) ---
#define STBY_PIN      12  // HIGH = drivers enabled

// --- HC-SR04 ULTRASONIC SENSORS ---
// A0-A3 used as digital pins (perfectly legal on Arduino Nano)
#define US_LEFT_TRIG    A0
#define US_LEFT_ECHO    A1
#define US_CENTER_TRIG  A2
#define US_CENTER_ECHO  A3
#define US_RIGHT_TRIG   9
#define US_RIGHT_ECHO   10

// --- TCRT5000 EDGE SENSORS (analog) ---
// A6 and A7 are analog-only pins on Nano — can't be used as digital, perfect for sensors
#define EDGE_LEFT     A6
#define EDGE_RIGHT    A7

// --- CONTROL ---
#define START_BTN     2   // Push button (with INPUT_PULLUP)
#define STATUS_LED    13  // Built-in LED


// ============================================================================
// TUNING CONSTANTS - CALIBRATE THESE!
// ============================================================================

// --- OPPONENT DETECTION ---
// Ultrasonic returns distance in cm. Opponent must be within this range
// to count as "seen". Arena is 70-80 cm diameter, so 40-50 cm is plenty.
const unsigned int ATTACK_DISTANCE_CM = 40;

// Max ping distance — anything farther reads as zero. Saves time.
const unsigned int MAX_PING_DISTANCE_CM = 80;

// --- EDGE DETECTION ---
// Black ring surface = LOW analog value, white border = HIGH analog value
// (Behavior may invert depending on your TCRT5000 module - calibrate!)
const int EDGE_THRESHOLD = 500;

// If your TCRT5000 modules read HIGHER on white (most common), keep this true.
const bool EDGE_WHITE_IS_HIGH = true;

// --- SPEEDS (PWM values, 0-255) ---
const int SPEED_ATTACK    = 255;  // Full power when ramming
const int SPEED_NORMAL    = 200;  // Normal forward speed
const int SPEED_PIVOT     = 180;  // Speed when turning to face opponent
const int SPEED_SEARCH    = 130;  // Slower rotation while searching
const int SPEED_REVERSE   = 220;  // Backing away from the edge

// --- TIMING (milliseconds) ---
const int EDGE_REVERSE_TIME = 250;   // How long to back up after seeing edge
const int EDGE_TURN_TIME    = 350;   // How long to spin away from edge (~90°)
const int EDGE_180_TIME     = 700;   // How long to spin 180° (both edges)

// --- BEHAVIOR ---
const bool SEARCH_CLOCKWISE = true;

// 5-second mandatory delay after start button (rulebook §7)
const unsigned long START_DELAY_MS = 5000;


// ============================================================================
// ULTRASONIC SENSOR OBJECTS (NewPing)
// ============================================================================

NewPing sonarLeft  (US_LEFT_TRIG,   US_LEFT_ECHO,   MAX_PING_DISTANCE_CM);
NewPing sonarCenter(US_CENTER_TRIG, US_CENTER_ECHO, MAX_PING_DISTANCE_CM);
NewPing sonarRight (US_RIGHT_TRIG,  US_RIGHT_ECHO,  MAX_PING_DISTANCE_CM);

// Last-known distances (in cm). 0 means "no echo / out of range".
unsigned int distLeft   = 0;
unsigned int distCenter = 0;
unsigned int distRight  = 0;


// ============================================================================
// MOTOR CONTROL FUNCTIONS
// ----------------------------------------------------------------------------
// TB6612FNG channel A logic:
//   AIN1=HIGH, AIN2=LOW, PWMA=speed  -> forward at speed
//   AIN1=LOW,  AIN2=HIGH, PWMA=speed -> reverse at speed
//   AIN1=LOW,  AIN2=LOW              -> coast (free spin)
//   AIN1=HIGH, AIN2=HIGH             -> short brake (stops instantly)
// STBY must be HIGH for the driver to do anything.
// ============================================================================

void leftMotor(int speed) {
  // speed: positive = forward, negative = reverse, 0 = brake
  speed = constrain(speed, -255, 255);
  if (speed > 0) {
    digitalWrite(M_LEFT_AIN1, HIGH);
    digitalWrite(M_LEFT_AIN2, LOW);
    analogWrite(M_LEFT_PWM, speed);
  } else if (speed < 0) {
    digitalWrite(M_LEFT_AIN1, LOW);
    digitalWrite(M_LEFT_AIN2, HIGH);
    analogWrite(M_LEFT_PWM, -speed);
  } else {
    digitalWrite(M_LEFT_AIN1, LOW);
    digitalWrite(M_LEFT_AIN2, LOW);
    analogWrite(M_LEFT_PWM, 0);
  }
}

void rightMotor(int speed) {
  speed = constrain(speed, -255, 255);
  if (speed > 0) {
    digitalWrite(M_RIGHT_AIN1, HIGH);
    digitalWrite(M_RIGHT_AIN2, LOW);
    analogWrite(M_RIGHT_PWM, speed);
  } else if (speed < 0) {
    digitalWrite(M_RIGHT_AIN1, LOW);
    digitalWrite(M_RIGHT_AIN2, HIGH);
    analogWrite(M_RIGHT_PWM, -speed);
  } else {
    digitalWrite(M_RIGHT_AIN1, LOW);
    digitalWrite(M_RIGHT_AIN2, LOW);
    analogWrite(M_RIGHT_PWM, 0);
  }
}

// High-level movement helpers
void driveForward(int speed)    { leftMotor(speed);  rightMotor(speed); }
void driveReverse(int speed)    { leftMotor(-speed); rightMotor(-speed); }
void spinLeft(int speed)        { leftMotor(-speed); rightMotor(speed); }  // CCW
void spinRight(int speed)       { leftMotor(speed);  rightMotor(-speed); } // CW
void stopMotors()               { leftMotor(0);      rightMotor(0); }

// Asymmetric forward — drives forward while curving toward one side
void driveTurn(int leftSpd, int rightSpd) {
  leftMotor(leftSpd);
  rightMotor(rightSpd);
}


// ============================================================================
// SENSOR HELPER FUNCTIONS
// ============================================================================

bool isEdge(int pin) {
  int value = analogRead(pin);
  if (EDGE_WHITE_IS_HIGH) {
    return value > EDGE_THRESHOLD;
  } else {
    return value < EDGE_THRESHOLD;
  }
}

// Treats 0 (no echo / out of range) as "infinity" so it never wins comparisons
unsigned int distanceOrInf(unsigned int d) {
  return (d == 0) ? 9999 : d;
}


// ============================================================================
// SETUP
// ============================================================================

void setup() {
  // Motor driver pins
  pinMode(M_LEFT_AIN1,  OUTPUT);
  pinMode(M_LEFT_AIN2,  OUTPUT);
  pinMode(M_LEFT_PWM,   OUTPUT);
  pinMode(M_RIGHT_AIN1, OUTPUT);
  pinMode(M_RIGHT_AIN2, OUTPUT);
  pinMode(M_RIGHT_PWM,  OUTPUT);
  pinMode(STBY_PIN,     OUTPUT);

  // Enable both drivers
  digitalWrite(STBY_PIN, HIGH);

  // Edge sensors (analog — no pinMode needed but harmless)
  pinMode(EDGE_LEFT,  INPUT);
  pinMode(EDGE_RIGHT, INPUT);

  // Start button uses internal pull-up
  pinMode(START_BTN, INPUT_PULLUP);

  pinMode(STATUS_LED, OUTPUT);

  // Make sure motors are stopped at boot
  stopMotors();

  // Optional serial for debugging
  Serial.begin(9600);

  // -----------------------------------------------------------------------
  // WAIT FOR START BUTTON
  // LED blinks slowly while waiting — confirms bot is alive.
  // -----------------------------------------------------------------------
  while (digitalRead(START_BTN) == HIGH) {
    digitalWrite(STATUS_LED, (millis() / 500) % 2);
  }

  // -----------------------------------------------------------------------
  // 5-SECOND MANDATORY DELAY (Rulebook §7)
  // LED blinks fast during countdown. Bot MUST NOT move.
  // -----------------------------------------------------------------------
  unsigned long startTime = millis();
  while (millis() - startTime < START_DELAY_MS) {
    digitalWrite(STATUS_LED, (millis() / 100) % 2);
    stopMotors();
  }

  // Match begins — LED on solid
  digitalWrite(STATUS_LED, HIGH);
}


// ============================================================================
// MAIN LOOP
// ----------------------------------------------------------------------------
// We rotate through ultrasonic sensors (one per loop iteration) instead of
// pinging all three at once. This avoids cross-talk between sensors.
// Edge sensors are checked EVERY iteration regardless.
// ============================================================================

uint8_t pingTurn = 0;  // 0 = left, 1 = center, 2 = right

void loop() {
  // ----------------------------------------------------------------------
  // PRIORITY 1: EDGE AVOIDANCE — check EVERY loop, before anything else
  // ----------------------------------------------------------------------
  bool edgeL = isEdge(EDGE_LEFT);
  bool edgeR = isEdge(EDGE_RIGHT);

  if (edgeL && edgeR) {
    // Both edges on white — heading off front-first
    driveReverse(SPEED_REVERSE);
    delay(EDGE_REVERSE_TIME);
    spinRight(SPEED_NORMAL);
    delay(EDGE_180_TIME);
    return;
  }

  if (edgeL) {
    // Left edge sees white — back up and turn right
    driveReverse(SPEED_REVERSE);
    delay(EDGE_REVERSE_TIME);
    spinRight(SPEED_NORMAL);
    delay(EDGE_TURN_TIME);
    return;
  }

  if (edgeR) {
    // Right edge sees white — back up and turn left
    driveReverse(SPEED_REVERSE);
    delay(EDGE_REVERSE_TIME);
    spinLeft(SPEED_NORMAL);
    delay(EDGE_TURN_TIME);
    return;
  }

  // ----------------------------------------------------------------------
  // SENSOR UPDATE: ping ONE ultrasonic per loop iteration (round robin).
  // This avoids cross-interference between sensors.
  // ----------------------------------------------------------------------
  switch (pingTurn) {
    case 0: distLeft   = sonarLeft.ping_cm();   break;
    case 1: distCenter = sonarCenter.ping_cm(); break;
    case 2: distRight  = sonarRight.ping_cm();  break;
  }
  pingTurn = (pingTurn + 1) % 3;

  // ----------------------------------------------------------------------
  // PRIORITY 2: ATTACK
  // Find the sensor with the closest opponent and attack accordingly.
  // ----------------------------------------------------------------------
  unsigned int dL = distanceOrInf(distLeft);
  unsigned int dC = distanceOrInf(distCenter);
  unsigned int dR = distanceOrInf(distRight);

  bool oppL = (dL <= ATTACK_DISTANCE_CM);
  bool oppC = (dC <= ATTACK_DISTANCE_CM);
  bool oppR = (dR <= ATTACK_DISTANCE_CM);

  if (oppL || oppC || oppR) {
    // Pick the sensor with the closest reading
    if (dC <= dL && dC <= dR && oppC) {
      // Center is closest — RAM!
      driveForward(SPEED_ATTACK);
    }
    else if (dL <= dR && oppL) {
      // Left sees the opponent closer — pivot left while moving forward
      driveTurn(SPEED_PIVOT / 3, SPEED_PIVOT);
    }
    else if (oppR) {
      // Right sees the opponent closer — pivot right while moving forward
      driveTurn(SPEED_PIVOT, SPEED_PIVOT / 3);
    }
    return;
  }

  // ----------------------------------------------------------------------
  // PRIORITY 3: SEARCH — nothing detected, rotate slowly to scan
  // ----------------------------------------------------------------------
  if (SEARCH_CLOCKWISE) {
    spinRight(SPEED_SEARCH);
  } else {
    spinLeft(SPEED_SEARCH);
  }
}


/* ============================================================================
 *  CALIBRATION MODE
 *  ----------------------------------------------------------------------------
 *  To find the right threshold values, replace the loop() above with this
 *  block temporarily. Upload, open Serial Monitor at 9600 baud, and:
 *
 *  EDGE: place bot on black, then over white tape. Note values.
 *        Set EDGE_THRESHOLD halfway between.
 *
 *  ULTRASONIC: hold an object at various distances. Verify the readings
 *              match a ruler. Set ATTACK_DISTANCE_CM to your preferred trigger.
 *
 *  After calibration, restore the real loop() and upload again.
 * ============================================================================

void loop() {
  Serial.print("EDGE_L=");  Serial.print(analogRead(EDGE_LEFT));
  Serial.print(" EDGE_R="); Serial.print(analogRead(EDGE_RIGHT));

  unsigned int dL = sonarLeft.ping_cm();
  delay(35);  // wait between pings to avoid crosstalk
  unsigned int dC = sonarCenter.ping_cm();
  delay(35);
  unsigned int dR = sonarRight.ping_cm();
  delay(35);

  Serial.print(" | US_L=");  Serial.print(dL);
  Serial.print(" US_C=");    Serial.print(dC);
  Serial.print(" US_R=");    Serial.println(dR);
  delay(100);
}

 * ============================================================================ */
```

---

## 9. Calibration Guide

Threshold values are **starting estimates** — you MUST calibrate for your build, surface, and ambient lighting.

### Step 1: Build a practice ring
Get black foam board or cardboard, roughly 70–80 cm diameter. Tape white masking tape or paper along the outer edge, ~2.5 cm wide.

### Step 2: Enable calibration mode
At the bottom of the code, swap to the calibration loop. Upload and open Serial Monitor at 9600 baud.

### Step 3: Calibrate edge sensors
- Place the bot fully on black — note EDGE_L and EDGE_R values
- Slide bot so edge sensors are over white tape — note values
- Set `EDGE_THRESHOLD` halfway between
- If white gives LOWER values than black, set `EDGE_WHITE_IS_HIGH = false`

### Step 4: Verify ultrasonic readings
- Hold a flat object (box, book) at 10 cm, 20 cm, 30 cm, 50 cm in front of each sensor
- Readings should roughly match your ruler (±1 cm is normal)
- If a sensor reads 0 constantly, check wiring (Trig vs Echo not swapped)
- If readings are noisy/jumping, the sensor may be picking up vibration or echoes from the chassis — adjust mounting

### Step 5: Set attack distance
- Default `ATTACK_DISTANCE_CM = 40` works for most arenas
- Lower it to ~30 cm if your bot triggers on the arena walls or false positives
- Don't go higher than 50 cm — most of the ring is closer than that

### Step 6: Tune motion timing
- Too short `EDGE_TURN_TIME` → bot doesn't recover fully
- Too long → bot wastes time spinning past the opponent
- Target: bot ends up facing roughly perpendicular to the edge after avoidance

### Step 7: Re-enable main loop
Switch back to the real loop and upload. Test full behavior on your practice ring.

---

## 10. Pre-Competition Checklist

### Hardware
- [ ] Weight under 850 g (weigh at home, weigh again at venue)
- [ ] Footprint under 15 × 20 cm
- [ ] Kill switch present and easily accessible
- [ ] Start button functional
- [ ] Wheels are NOT suction/magnetic/adhesive (paper-lift test per rulebook §4.6)
- [ ] No exposed wires that could snag opponent
- [ ] Battery secured (won't shift during impact)
- [ ] LiPo balance-charged the night before
- [ ] Spare LiPo charged and ready
- [ ] Ultrasonics mounted with vibration isolation
- [ ] Both TB6612FNG modules' STBY pins tied together to D12

### Software
- [ ] NewPing library installed
- [ ] Code uploaded and verified
- [ ] 5-second startup delay measured with stopwatch — must be ≥ 5s
- [ ] Bot DOES NOT move during the 5s delay (any motion = false start)
- [ ] Edge avoidance triggers cleanly on every test run
- [ ] All 3 ultrasonics return sensible readings (not just 0)
- [ ] Bot survives 10 consecutive practice rounds without falling off

### Documents
- [ ] Student ID card on hand (Rulebook §1.2.2, Disclaimer §3)
- [ ] Registration confirmation
- [ ] Payment receipt

### Tools to Bring
- [ ] Screwdriver set
- [ ] Spare wires + tape
- [ ] LiPo charger + power supply
- [ ] Multimeter (optional but useful)
- [ ] Laptop with Arduino IDE for last-minute tweaks
- [ ] USB cable for Nano

---

## 11. Beginner Safety Warnings

### LiPo batteries
- **Never short the leads** — even briefly. They'll burst into flames.
- **Never charge unattended** — use a fireproof LiPo bag.
- **Get a proper balance charger** (IMAX B6, ISDT, etc.).
- **If a cell puffs up or gets hot, retire it** — submerge in salt water for a day, then dispose properly.
- **Don't over-discharge** — stop running when cells hit ~3.3 V each (9.9 V total for 3S).

### General electronics
- **Don't connect USB and battery to the Nano simultaneously**.
- **Double-check polarity** before powering on. Reversed power kills components instantly.
- **Test with wheels off the ground first**. Always.
- **The kill switch is there for a reason** — practice reaching it quickly.

### Ultrasonic-specific
- **HC-SR04 is 5V only** — don't power from 3.3V.
- **Don't short Echo to anything** — it's an output from the sensor.
- **Echoes from walls or your own chassis can give false readings** — test in the actual arena if you can.

### About `delay()` in the code
The current code uses `delay()` during edge recovery. This means the bot can't react during those ~250–700 ms windows. For your first build this is fine; refactor to `millis()`-based timers as a v2 improvement.

---

## 12. Future Improvements

Once your basic bot works reliably:

### Non-blocking timers
Replace `delay()` with `millis()`-based state tracking so the bot keeps sensing during recovery moves.

### Strategy switch
Add a DIP switch or button to pick between strategies (aggressive vs cautious, CW vs CCW search) between matches.

### Rear edge sensors
Add 2 more TCRT5000s at the rear corners. Protects you when reversing.

### Status LEDs / buzzer
Different blink patterns for ATTACK / SEARCH / EDGE states make debugging easier on the competition floor.

### Smarter search patterns
Try a spiral pattern (forward + gentle curve) instead of pure spin. Covers more ground.

### Acceleration ramping
Instead of jumping from 0 to 255 PWM, ramp up over ~50 ms. Easier on the motor driver and reduces wheel slip.

### Use the unused channels
Each TB6612FNG has channel B unused — you could later upgrade to 4WD with two more N20 motors for double the pushing force, all within your existing wiring.

### Median filtering on ultrasonics
Use `sonar.ping_median(3)` instead of `ping_cm()` to filter out spurious readings (averages 3 pings, ignores outliers). Slightly slower but more reliable.

---

## Good luck at Cybernauts 2026!

Build it, calibrate carefully, test relentlessly. Edge detection is more important than raw speed — a bot that never falls off beats a faster bot that does.

If you get stuck during the build, come back with specific questions: wiring problems, sensor calibration issues, code behavior, or strategy refinements.
