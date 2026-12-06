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
// A6 and A7 are analog-only pins on Nano
#define EDGE_LEFT     A6
#define EDGE_RIGHT    A7

// --- CONTROL ---
#define START_BTN     2   // Push button (with INPUT_PULLUP)
#define STATUS_LED    13  // Built-in LED


// ============================================================================
// TUNING CONSTANTS - CALIBRATE THESE!
// ============================================================================

const unsigned int ATTACK_DISTANCE_CM   = 40;
const unsigned int MAX_PING_DISTANCE_CM = 80;

const int  EDGE_THRESHOLD     = 500;
const bool EDGE_WHITE_IS_HIGH = true;

const int SPEED_ATTACK  = 255;
const int SPEED_NORMAL  = 200;
const int SPEED_PIVOT   = 180;
const int SPEED_SEARCH  = 130;
const int SPEED_REVERSE = 220;

const int EDGE_REVERSE_TIME = 250;
const int EDGE_TURN_TIME    = 350;
const int EDGE_180_TIME     = 700;

const bool SEARCH_CLOCKWISE = true;

const unsigned long START_DELAY_MS = 5000;


// ============================================================================
// ULTRASONIC SENSOR OBJECTS (NewPing)
// ============================================================================

NewPing sonarLeft  (US_LEFT_TRIG,   US_LEFT_ECHO,   MAX_PING_DISTANCE_CM);
NewPing sonarCenter(US_CENTER_TRIG, US_CENTER_ECHO, MAX_PING_DISTANCE_CM);
NewPing sonarRight (US_RIGHT_TRIG,  US_RIGHT_ECHO,  MAX_PING_DISTANCE_CM);

unsigned int distLeft   = 0;
unsigned int distCenter = 0;
unsigned int distRight  = 0;


// ============================================================================
// MOTOR CONTROL FUNCTIONS
// ============================================================================

void leftMotor(int speed) {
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

void driveForward(int speed) { leftMotor(speed);  rightMotor(speed); }
void driveReverse(int speed) { leftMotor(-speed); rightMotor(-speed); }
void spinLeft(int speed)     { leftMotor(-speed); rightMotor(speed); }
void spinRight(int speed)    { leftMotor(speed);  rightMotor(-speed); }
void stopMotors()            { leftMotor(0);      rightMotor(0); }
void driveTurn(int l, int r) { leftMotor(l);      rightMotor(r); }


// ============================================================================
// SENSOR HELPERS
// ============================================================================

bool isEdge(int pin) {
  int value = analogRead(pin);
  if (EDGE_WHITE_IS_HIGH) return value > EDGE_THRESHOLD;
  return value < EDGE_THRESHOLD;
}

unsigned int distanceOrInf(unsigned int d) {
  return (d == 0) ? 9999 : d;
}


// ============================================================================
// SETUP
// ============================================================================

void setup() {
  pinMode(M_LEFT_AIN1,  OUTPUT);
  pinMode(M_LEFT_AIN2,  OUTPUT);
  pinMode(M_LEFT_PWM,   OUTPUT);
  pinMode(M_RIGHT_AIN1, OUTPUT);
  pinMode(M_RIGHT_AIN2, OUTPUT);
  pinMode(M_RIGHT_PWM,  OUTPUT);
  pinMode(STBY_PIN,     OUTPUT);

  digitalWrite(STBY_PIN, HIGH);  // enable both drivers

  pinMode(EDGE_LEFT,  INPUT);
  pinMode(EDGE_RIGHT, INPUT);

  pinMode(START_BTN, INPUT_PULLUP);
  pinMode(STATUS_LED, OUTPUT);

  stopMotors();

  Serial.begin(9600);

  // Wait for start button
  while (digitalRead(START_BTN) == HIGH) {
    digitalWrite(STATUS_LED, (millis() / 500) % 2);
  }

  // 5-second mandatory delay (rulebook §7)
  unsigned long startTime = millis();
  while (millis() - startTime < START_DELAY_MS) {
    digitalWrite(STATUS_LED, (millis() / 100) % 2);
    stopMotors();
  }

  digitalWrite(STATUS_LED, HIGH);
}


// ============================================================================
// MAIN LOOP
// ============================================================================

uint8_t pingTurn = 0;

void loop() {
  // ----- PRIORITY 1: EDGE AVOIDANCE -----
  bool edgeL = isEdge(EDGE_LEFT);
  bool edgeR = isEdge(EDGE_RIGHT);

  if (edgeL && edgeR) {
    driveReverse(SPEED_REVERSE);
    delay(EDGE_REVERSE_TIME);
    spinRight(SPEED_NORMAL);
    delay(EDGE_180_TIME);
    return;
  }

  if (edgeL) {
    driveReverse(SPEED_REVERSE);
    delay(EDGE_REVERSE_TIME);
    spinRight(SPEED_NORMAL);
    delay(EDGE_TURN_TIME);
    return;
  }

  if (edgeR) {
    driveReverse(SPEED_REVERSE);
    delay(EDGE_REVERSE_TIME);
    spinLeft(SPEED_NORMAL);
    delay(EDGE_TURN_TIME);
    return;
  }

  // ----- ULTRASONIC: ping ONE sensor per loop (avoids cross-interference) -----
  switch (pingTurn) {
    case 0: distLeft   = sonarLeft.ping_cm();   break;
    case 1: distCenter = sonarCenter.ping_cm(); break;
    case 2: distRight  = sonarRight.ping_cm();  break;
  }
  pingTurn = (pingTurn + 1) % 3;

  // ----- PRIORITY 2: ATTACK -----
  unsigned int dL = distanceOrInf(distLeft);
  unsigned int dC = distanceOrInf(distCenter);
  unsigned int dR = distanceOrInf(distRight);

  bool oppL = (dL <= ATTACK_DISTANCE_CM);
  bool oppC = (dC <= ATTACK_DISTANCE_CM);
  bool oppR = (dR <= ATTACK_DISTANCE_CM);

  if (oppL || oppC || oppR) {
    if (dC <= dL && dC <= dR && oppC) {
      driveForward(SPEED_ATTACK);
    } else if (dL <= dR && oppL) {
      driveTurn(SPEED_PIVOT / 3, SPEED_PIVOT);
    } else if (oppR) {
      driveTurn(SPEED_PIVOT, SPEED_PIVOT / 3);
    }
    return;
  }

  // ----- PRIORITY 3: SEARCH -----
  if (SEARCH_CLOCKWISE) {
    spinRight(SPEED_SEARCH);
  } else {
    spinLeft(SPEED_SEARCH);
  }
}


/* ============================================================================
 *  CALIBRATION MODE — replace loop() above temporarily with this:
 * ============================================================================

void loop() {
  Serial.print("EDGE_L=");  Serial.print(analogRead(EDGE_LEFT));
  Serial.print(" EDGE_R="); Serial.print(analogRead(EDGE_RIGHT));

  unsigned int dL = sonarLeft.ping_cm();   delay(35);
  unsigned int dC = sonarCenter.ping_cm(); delay(35);
  unsigned int dR = sonarRight.ping_cm();  delay(35);

  Serial.print(" | US_L=");  Serial.print(dL);
  Serial.print(" US_C=");    Serial.print(dC);
  Serial.print(" US_R=");    Serial.println(dR);
  delay(100);
}

 * ============================================================================ */
