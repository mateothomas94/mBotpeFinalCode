// 4-wheel motor controller + stepper kicker, serial commands, per-command PWM.
//
// The kicker stepper is driven by a Timer3 interrupt, so KICK runs in the
// background: drive commands and collision avoidance keep working mid-kick.
//
// Collision avoidance: if something is within STOP_DISTANCE of the BACK, LEFT or RIGHT
// sensor, the robot moves away from it for 200 ms and ignores the Pi's DRIVE commands
// meanwhile (kicker commands are always obeyed). The FRONT sensor does not dodge
// (EVADE_FRONT = false): up close, what it sees is usually the ball, so the Pi decides
// what to do there (ball = kick, wall = stop) from the distances reported below.
// Every dodge is reported to the Pi as "E,BACK" / "E,LEFT" / "E,RIGHT" (the sensor that was too
// close). The Pi can switch the dodging off with EVADE,0 (e.g. to work a ball off a wall); it
// comes back on by itself EVADE_OFF_MAX_MS after the last EVADE,0, or at once with EVADE,1.
//
// Command format (newline terminated, comma or space separated):
//   <ACTION>                     -> run at current default speed
//   <ACTION>,<speed>             -> all wheels at speed (0-255)
//   <ACTION>,<FL>,<FR>,<RL>,<RR> -> per-wheel speed (0-255 each)
//   SPEED,<speed>                -> set default speed (does not move motors)
//   STOP                         -> stop all motors
//   SENSE                        -> send a sensor report right now
//   TEAM                         -> send the team switch report right now
//   POWER                        -> send the motor power report right now
//   SWITCHES                     -> send the play / defend switch reports right now
//   EVADE,0 / EVADE,1            -> collision dodging off (for EVADE_OFF_MAX_MS, resend to keep it off) / on
//
// Kicker commands:
//   KICK  (or LAUNCH)            -> release servo, reload forward, latch, pull back.
//                                   Returns immediately; prints "KICK DONE" when finished.
//                                   Prints "ERR busy" if a kick is already running.
//   HOME                         -> re-home the kicker on the limit switch (blocking).
//                                   Replies "HOME DONE", or "HOME FAIL nopower" (12V is off:
//                                   doesn't try) / "HOME FAIL timeout" (switch not reached
//                                   within HOME_TIMEOUT_MS)
//   STEPS,<n>                    -> set stroke length in steps (1-20000), then re-home
//   PULL,<us>                    -> pullback step period, under load (300-4000, lower = faster)
//   RELOAD,<us>                  -> reload step period, no load (300-4000, lower = faster)
//   KSET                         -> print current kicker settings
//   EN,<0|1>                     -> manually release (0) / energize (1) the kicker stepper
//
// Sensor report (sent back to the Pi / Serial Monitor):
//   Every REPORT_INTERVAL_MS (100 ms) the Arduino sends one line:
//       D,<front>,<back>,<left>,<right>
//   Distances are whole inches, 0-255 (255 = nothing in range / no echo).
//   Example: "D,12,255,8,30". Other replies ("OK", "KICK DONE", "ERR ...",
//   "Ready...") never start with "D,", so the Pi can tell them apart.
//   Set REPORT_BINARY = true for a 6-byte frame instead:
//       0xAA, front, back, left, right, checksum (sum of the four distances & 0xFF)
//
// Team switch (sent back to the Pi):
//   "T,BLUE" or "T,YELLOW". Sent at startup, the moment the switch is flipped (after a
//   short debounce), every TEAM_REPORT_MS as a reminder, and when the Pi sends "TEAM".
//   Wiring: one side of the switch to TEAM_PIN, the other to GND (the internal pull-up
//   does the rest). Flip BLUE_WHEN_CLOSED if the robot reports the wrong color.
//
// Play and defend switches (sent back to the Pi):
//   "S,PLAY,ON" / "S,PLAY,OFF" and "S,DEFEND,ON" / "S,DEFEND,OFF". Sent at startup, the
//   moment a switch is flipped (after a short debounce), every SWITCH_REPORT_MS as a
//   reminder, and when the Pi sends "SWITCHES". The Arduino itself does nothing else with
//   them: the Pi decides (PLAY ON = play by itself, DEFEND ON = penalty defense).
//   Wiring, same as the team switch: one side to the pin, the other to GND (internal
//   pull-up). Flip ON_WHEN_CLOSED if a switch reads backwards.
//     PLAY_PIN   = 42
//     DEFEND_PIN = 44
//
// Motor power (12V) sense (sent back to the Pi):
//   "P,ON,<volts>" or "P,OFF,<volts>", e.g. "P,ON,12.1" (just "P,ON" / "P,OFF" with the
//   digital sense). Sent at startup, the moment the 12V switch is flipped, every
//   POWER_REPORT_MS as a reminder, and when the Pi sends "POWER".
//   Two ways to wire it (the grounds of the 12V side and the Arduino must be connected):
//     POWER_SENSE_DIGITAL = true:  the motor driver's 5V output to POWER_DIGITAL_PIN (53):
//         driver 5V -- 1k -- pin 53 -- 10k -- GND
//       (the 10k makes it read off when the driver is off; the 1k protects the pin)
//     POWER_SENSE_DIGITAL = false: a voltage divider from the 12V to POWER_PIN (A0):
//         12V -- 10k -- A0 -- 4.7k -- GND    (about 3.8 V at A0 with 12 V, safe up to ~14.5 V)
//   While the 12V is off: the motors are told to stop, a running kick is cancelled (the Pi
//   re-homes when power comes back), no dodging, and HOME is refused.
//
// Examples: "FORWARD", "FORWARD,180", "TURNCW,120", "KICK", "STEPS 1200", "PULL,1500"
//
// Actions: FORWARD BACK STRAFEL STRAFER DIAGR DIAGL DIAGRB DIAGLB
//          FRIGHT FLEFT TURNCW TURNCCW REARR REARL STOP
//
// Timer note (Mega): Timer3 is used for kicker stepping via its OVERFLOW
// interrupt (TIMER3_OVF_vect). The Servo library already owns the Timer3
// COMPA vector, so don't switch this to COMPA -- it won't link.
// This disables analogWrite() on pins 2, 3, 5 -- fine here, they're only
// digital IN pins. With one servo, Servo only actually runs Timer5.

#include <string.h>
#include <stdlib.h>
#include <ctype.h>
#include <Servo.h>

// ======================================================================
// ALL VARIABLES, CONSTANTS AND TYPES LIVE HERE
// ======================================================================

// -- Drive motor pins ---
// Motor index order everywhere: 0=FL, 1=FR, 2=RL, 3=RR
const uint8_t IN1[4] = {5, 3, 6, 8};
const uint8_t IN2[4] = {4, 2, 7, 9};
const uint8_t PWM_PIN[4] = {11, 10, 13, 12};

// -- Ultrasonic Sensor Pins (Mega) ---
const int trigFront = 30; const int echoFront = 31;
const int trigBack = 32;  const int echoBack = 33;
const int trigLeft = 34;  const int echoLeft = 35;
const int trigRight = 36; const int echoRight = 37;

const float STOP_DISTANCE = 3.0;   // inches

// Dodge by itself when something is within STOP_DISTANCE in FRONT?
// false: the front sensor only reports. Up close it's usually looking at the ball, and
// backing away from the ball is what stopped the robot from kicking. The Pi handles the
// front instead: something close + the camera sees red = KICK, close + no red = stop.
// (Back, left and right still dodge.)
const bool EVADE_FRONT = false;

// Latest ultrasonic readings in inches, updated every time the sensors are read
float distFront = 999.0, distBack = 999.0, distLeft = 999.0, distRight = 999.0;

// -- Team switch (blue / yellow) ---
const int  TEAM_PIN = 40;                 // free pin on the Mega; switch between it and GND
const bool BLUE_WHEN_CLOSED = true;       // switch closed (pin pulled LOW) = BLUE team
const unsigned long TEAM_DEBOUNCE_MS = 50;   // must hold a new position this long to count
const unsigned long TEAM_REPORT_MS = 1000;   // reminder report this often
bool teamBlue = true;                     // debounced switch position
bool teamRaw = true;                      // last raw reading
unsigned long teamRawSinceMs = 0;         // when the raw reading last changed
unsigned long lastTeamReportMs = 0;

// -- Play / defend switches ---
const int  PLAY_PIN = 42;                 // free pin on the Mega; switch between it and GND
const int  DEFEND_PIN = 44;               // free pin on the Mega; switch between it and GND
const bool ON_WHEN_CLOSED = true;         // switch closed (pin pulled LOW) = ON
const unsigned long SWITCH_DEBOUNCE_MS = 50;
const unsigned long SWITCH_REPORT_MS = 1000;
struct Toggle {
  int pin;
  const char *name;
  bool on;                                // debounced position
  bool raw;                               // last raw reading
  unsigned long rawSinceMs;               // when the raw reading last changed
};
Toggle toggles[2] = {{PLAY_PIN, "PLAY", false, false, 0}, {DEFEND_PIN, "DEFEND", false, false, 0}};
unsigned long lastSwitchReportMs = 0;

// -- Motor power (12V) sense ---
const bool  POWER_SENSE_DIGITAL = true;   // true: driver's 5V on pin 53. false: 12V divider on A0
const int   POWER_DIGITAL_PIN = 53;
const int   POWER_PIN = A0;
const float DIVIDER_RATIO = (10.0 + 4.7) / 4.7;   // (top + bottom resistor) / bottom resistor.
                                                  // If the reported volts don't match a meter,
                                                  // scale this by (meter / reported).
const float POWER_ON_VOLTS = 9.0;         // above this: power is on...
const float POWER_OFF_VOLTS = 7.0;        // ...below this: off (the gap stops flickering)
const unsigned long POWER_DEBOUNCE_MS = 100;  // must stay past the line this long to count
const unsigned long POWER_REPORT_MS = 1000;   // reminder report this often
bool powerOn = false;                     // debounced state
float powerVolts = 0.0;                   // latest (smoothed) reading
unsigned long powerChangeSinceMs = 0;     // when the reading first crossed the line
unsigned long lastPowerReportMs = 0;

// -- Kicker homing ---
const unsigned long HOME_TIMEOUT_MS = 8000;   // give up if the limit switch isn't reached by then

// -- Sensor reporting to the Pi ---
const unsigned long REPORT_INTERVAL_MS = 100;  // send a report this often (the Pi uses the
                                                // front distance as a kick trigger, so keep it fast)
const bool          REPORT_BINARY = false;      // false = text line (readable in Serial Monitor)
                                                // true  = 6 bytes: 0xAA, F, B, L, R, checksum
unsigned long lastReportMs = 0;

// -- Kicker Pins (Mega) ---
// Kept on 22-29 so they don't collide with the wheel motor pins (2-13).
Servo myServo;
const int servoPin = 28;
const int stepPin = 24;
const int dirPin = 22;
const int enablePin = 26;
const int limitSwitchPin = 29;

// -- Stepper enable polarity ---
// true  = driver is ENABLED when the pin is LOW (A4988, DRV8825, TMC2208/2209,
//         TB6600/DM542 wired ENA- to GND and ENA+ to the pin)
// false = driver is ENABLED when the pin is HIGH (TB6600/DM542 wired ENA+ to 5V
//         and ENA- to the pin)
// If the shaft is still stiff/whining when idle, flip this.
const bool ENABLE_ACTIVE_LOW = true;

// -- Kicker directions ---
const int RELOAD_DIR = LOW;   // Forward toward limit switch, no load
const int PULL_DIR   = HIGH;  // Pullback, under load

// -- Kicker servo angles ---
const int SERVO_RELEASE_ANGLE = 110;
const int SERVO_LATCH_ANGLE   = 90;

// -- Kicker travel ---
int travelSteps = 1000;  // Pulses per stroke. Change live with "STEPS,n"

// -- Kicker speed settings (step period in us, lower = faster) ---
unsigned int pullPeriodUs   = 2000;  // Pullback top speed (under load). "PULL,us"
unsigned int reloadPeriodUs = 1000;  // Reload top speed (no load). "RELOAD,us"
const unsigned int START_PERIOD_US = 2000;  // Speed at start/end of each move
const int          RAMP_STEPS      = 500;   // Steps spent accelerating/decelerating
const unsigned int PULSE_US        = 10;    // Step pulse high time
const unsigned int HOMING_HALF_US  = 1000;  // Homing speed (kept slow for accuracy)

// -- Kicker stepper state ---
bool stepperHold = false;  // set by "EN,1" for testing; otherwise the stepper is off at idle

// Current move, shared with the Timer3 ISR
volatile bool mvActive = false;  // true while the ISR is stepping
volatile int  mvIndex  = 0;      // steps taken so far
int           mvTotal  = 0;      // steps requested
unsigned int  mvTop    = 0;      // top-speed period (us)
unsigned int  mvStart  = 0;      // start/end period (us)
bool          mvStopAtSwitch = false;

// -- Kicker sequence state machine ---
enum KickState { K_IDLE, K_RELOAD, K_PULL };
KickState kickState = K_IDLE;

// -- Drive actions ---
// Direction per wheel: +1 forward, -1 backward, 0 off
struct Action {
  const char* name;
  int8_t dir[4];  // FL, FR, RL, RR
};

//             FL, FR, RL, RR
const Action ACTIONS[] = {
  {"FORWARD", { 1,  1,  1,  1}},
  {"BACK",    {-1, -1, -1, -1}},
  {"STRAFEL", {-1,  1,  1, -1}},
  {"STRAFER", { 1, -1, -1,  1}},
  {"DIAGR",   { 1,  0,  0,  1}},
  {"DIAGL",   { 0,  1,  1,  0}},
  {"DIAGRB",  {-1,  0,  0, -1}},
  {"DIAGLB",  { 0, -1, -1,  0}},
  {"FRIGHT",  { 1,  0,  1,  0}},
  {"FLEFT",   { 0,  1,  0,  1}},
  {"TURNCW",  { 1, -1,  1, -1}},
  {"TURNCCW", {-1,  1, -1,  1}},
  {"REARR",   { 1, -1,  0,  0}},
  {"REARL",   {-1,  1,  0,  0}},
  {"STOP",    { 0,  0,  0,  0}},
};
const uint8_t NUM_ACTIONS = sizeof(ACTIONS) / sizeof(ACTIONS[0]);

uint8_t defaultSpeed = 255;

// -- Serial command buffer ---
const uint8_t BUF_SIZE = 48;
char buf[BUF_SIZE];
uint8_t bufLen = 0;

// -- Collision avoidance ---
unsigned long evadeEndTime = 0;
bool evadeEnabled = true;                 // EVADE,0 turns it off (the Pi has to keep resending)
unsigned long evadeOffSinceMs = 0;
const unsigned long EVADE_OFF_MAX_MS = 3000;   // EVADE,0 lasts this long unless sent again
bool evading = false;   // true for the 200 ms of a dodge

// ======================================================================
// FUNCTIONS
// ======================================================================

// ---------------- Sensor reporting to the Pi ----------------

// Inches -> one byte (0-255). 255 means no echo / out of range.
uint8_t distToByte(float d) {
  if (d >= 255.0) return 255;
  if (d < 0.0) return 0;
  return (uint8_t)(d + 0.5);
}

void sendSensorReport() {
  uint8_t f = distToByte(distFront);
  uint8_t b = distToByte(distBack);
  uint8_t l = distToByte(distLeft);
  uint8_t r = distToByte(distRight);

  if (REPORT_BINARY) {
    uint8_t frame[6] = {0xAA, f, b, l, r, (uint8_t)(f + b + l + r)};  // checksum = sum & 0xFF
    Serial.write(frame, sizeof(frame));
  } else {
    Serial.print(F("D,"));
    Serial.print(f); Serial.print(',');
    Serial.print(b); Serial.print(',');
    Serial.print(l); Serial.print(',');
    Serial.println(r);
  }
}

// ---------------- Motor power (12V) sense ----------------

float readPowerVolts() {
  return analogRead(POWER_PIN) * (5.0 / 1023.0) * DIVIDER_RATIO;
}

void sendPowerReport() {
  if (POWER_SENSE_DIGITAL) {
    Serial.println(powerOn ? F("P,ON") : F("P,OFF"));      // no voltage to report
  } else {
    Serial.print(powerOn ? F("P,ON,") : F("P,OFF,"));
    Serial.println(powerVolts, 1);
  }
  lastPowerReportMs = millis();
}

void abortKick();   // below
void stopMotors();  // below

// Call every loop(): smooth and debounce the reading, react to a change, report.
void updatePower() {
  bool past;                      // reading is on the other side from the current state?
  if (POWER_SENSE_DIGITAL) {
    past = (digitalRead(POWER_DIGITAL_PIN) == HIGH) != powerOn;
  } else {
    powerVolts = 0.8 * powerVolts + 0.2 * readPowerVolts();   // smooth out noise
    past = powerOn ? (powerVolts < POWER_OFF_VOLTS) : (powerVolts > POWER_ON_VOLTS);
  }
  if (!past) {
    powerChangeSinceMs = millis();
  } else if (millis() - powerChangeSinceMs >= POWER_DEBOUNCE_MS) {
    powerOn = !powerOn;
    if (!powerOn) {
      stopMotors();               // so nothing lurches when the power comes back
      abortKick();                // the kicker can't finish without power; the Pi re-homes
    }
    sendPowerReport();            // changed: tell the Pi now
    return;
  }
  if (millis() - lastPowerReportMs >= POWER_REPORT_MS) sendPowerReport();
}

// ---------------- Team switch ----------------

bool readTeamBlue() {
  bool closed = (digitalRead(TEAM_PIN) == LOW);
  return BLUE_WHEN_CLOSED ? closed : !closed;
}

void sendTeamReport() {
  Serial.println(teamBlue ? F("T,BLUE") : F("T,YELLOW"));
  lastTeamReportMs = millis();
}

// Call every loop(): debounce the switch, report a change right away, and remind
// the Pi every TEAM_REPORT_MS.
void updateTeamSwitch() {
  bool raw = readTeamBlue();
  if (raw != teamRaw) {           // moved (or bouncing): start timing again
    teamRaw = raw;
    teamRawSinceMs = millis();
  }
  if (teamRaw != teamBlue && millis() - teamRawSinceMs >= TEAM_DEBOUNCE_MS) {
    teamBlue = teamRaw;
    sendTeamReport();             // changed: tell the Pi now
  } else if (millis() - lastTeamReportMs >= TEAM_REPORT_MS) {
    sendTeamReport();
  }
}

// ---------------- Play / defend switches ----------------

bool readToggle(const Toggle &t) {
  bool closed = (digitalRead(t.pin) == LOW);
  return ON_WHEN_CLOSED ? closed : !closed;
}

void sendToggleReport(const Toggle &t) {
  Serial.print(F("S,"));
  Serial.print(t.name);
  Serial.println(t.on ? F(",ON") : F(",OFF"));
}

void sendSwitchReports() {
  for (uint8_t i = 0; i < 2; i++) sendToggleReport(toggles[i]);
  lastSwitchReportMs = millis();
}

// Call every loop(): debounce both switches, report a change right away, and remind the
// Pi of both every SWITCH_REPORT_MS.
void updateToggles() {
  for (uint8_t i = 0; i < 2; i++) {
    Toggle &t = toggles[i];
    bool raw = readToggle(t);
    if (raw != t.raw) {
      t.raw = raw;
      t.rawSinceMs = millis();
    }
    if (t.raw != t.on && millis() - t.rawSinceMs >= SWITCH_DEBOUNCE_MS) {
      t.on = t.raw;
      sendToggleReport(t);        // changed: tell the Pi now
    }
  }
  if (millis() - lastSwitchReportMs >= SWITCH_REPORT_MS) sendSwitchReports();
}

// ---------------- Drive motors ----------------

void setMotor(uint8_t i, int8_t dir, uint8_t pwm) {
  digitalWrite(IN1[i], dir > 0 ? HIGH : LOW);
  digitalWrite(IN2[i], dir < 0 ? HIGH : LOW);
  analogWrite(PWM_PIN[i], dir == 0 ? 0 : pwm);
}

void stopMotors() {
  for (uint8_t i = 0; i < 4; i++) setMotor(i, 0, 0);
}

uint8_t clampSpeed(long v) {
  return (uint8_t)constrain(v, 0, 255);
}

// ---------------- Kicker stepper (interrupt driven) ----------------

void stepperEnable()  { digitalWrite(enablePin, ENABLE_ACTIVE_LOW ? LOW : HIGH); }
void stepperDisable() { digitalWrite(enablePin, ENABLE_ACTIVE_LOW ? HIGH : LOW); }

// Same accel/decel ramp as before: slow at both ends, topPeriod in the middle
static inline unsigned int rampPeriod(int i) {
  int fromEdge = min(i, mvTotal - 1 - i);
  if (fromEdge >= RAMP_STEPS) return mvTop;
  return mvStart - (long)(mvStart - mvTop) * fromEdge / RAMP_STEPS;
}

// Timer3 in Fast PWM mode 14 (TOP = ICR3), prescaler 8 -> 0.5 us per tick.
// Overflow fires once per period. 4000 us = 8000 ticks, fits in 16 bits.
static inline void setTimerPeriodUs(unsigned int us) {
  ICR3 = (us << 1) - 1;
}

static inline void endMove() {
  TIMSK3 &= ~_BV(TOIE3);   // stop interrupts
  TCCR3B = 0;              // stop timer
  stepperDisable();        // cut coil current at the end of every move
  mvActive = false;
}

// Fires once per step period
ISR(TIMER3_OVF_vect) {
  if (mvStopAtSwitch && digitalRead(limitSwitchPin) == LOW) {
    endMove();
    return;
  }

  digitalWrite(stepPin, HIGH);
  delayMicroseconds(PULSE_US);
  digitalWrite(stepPin, LOW);

  mvIndex++;
  if (mvIndex >= mvTotal) {
    endMove();
    return;
  }
  setTimerPeriodUs(rampPeriod(mvIndex));
}

// Start a move in the background. Returns immediately.
void startMove(int steps, int dir, unsigned int topPeriod, bool stopAtSwitch = false) {
  TIMSK3 &= ~_BV(TOIE3);
  TCCR3B = 0;
  if (steps <= 0) { mvActive = false; return; }

  stepperHold    = false;
  mvTotal        = steps;
  mvIndex        = 0;
  mvTop          = topPeriod;
  mvStart        = max(START_PERIOD_US, topPeriod);  // Never ramp "up" to a slower speed
  mvStopAtSwitch = stopAtSwitch;

  stepperEnable();
  digitalWrite(dirPin, dir);
  delayMicroseconds(5);  // Let direction signal settle

  mvActive = true;
  TCCR3A = _BV(WGM31);                  // Fast PWM mode 14 (TOP = ICR3), no pin outputs
  TCNT3  = 0;
  setTimerPeriodUs(rampPeriod(0));
  TIFR3  = _BV(TOV3);                   // clear any stale overflow flag
  TIMSK3 |= _BV(TOIE3);                 // enable overflow interrupt
  TCCR3B = _BV(WGM33) | _BV(WGM32) | _BV(CS31);  // prescaler 8 -> start
}

// Blocking version, only used by homing
void stepMotorBlocking(int steps, int dir, unsigned int topPeriod) {
  startMove(steps, dir, topPeriod);
  while (mvActive) { }
}

// ---------------- Kicker sequence (state machine) ----------------

bool kickerBusy() {
  return kickState != K_IDLE || mvActive;
}

void printKickerSettings() {
  Serial.print(F("Steps: "));
  Serial.print(travelSteps);
  Serial.print(F(" | Pull period: "));
  Serial.print(pullPeriodUs);
  Serial.print(F(" us | Reload period: "));
  Serial.print(reloadPeriodUs);
  Serial.println(F(" us"));
}

// Blocking: only runs on HOME and after STEPS changes. Returns false (and prints why) if
// the 12V is off or the limit switch isn't reached within HOME_TIMEOUT_MS.
bool homeKicker() {
  stopMotors();
  if (!powerOn) {
    Serial.println(F("HOME FAIL nopower"));
    return false;
  }
  myServo.write(SERVO_RELEASE_ANGLE);
  delay(1000);  // Give the servo time to get there

  Serial.println(F("Homing kicker..."));
  stepperEnable();

  // 1. Move forward until the limit switch is hit (slow), or give up
  digitalWrite(dirPin, RELOAD_DIR);
  delayMicroseconds(5);
  unsigned long start = millis();
  while (digitalRead(limitSwitchPin) == HIGH) {
    if (millis() - start > HOME_TIMEOUT_MS) {
      stepperDisable();
      Serial.println(F("HOME FAIL timeout"));
      return false;
    }
    digitalWrite(stepPin, HIGH);
    delayMicroseconds(HOMING_HALF_US);
    digitalWrite(stepPin, LOW);
    delayMicroseconds(HOMING_HALF_US);
  }

  myServo.write(SERVO_LATCH_ANGLE);

  // 2. Pull back travelSteps (under load)
  stepMotorBlocking(travelSteps, PULL_DIR, pullPeriodUs);

  Serial.println(F("Homing complete."));
  printKickerSettings();
  return true;
}

// Non-blocking: kicks off the sequence and returns.
void startKick() {
  // 1. Servo to release
  myServo.write(SERVO_RELEASE_ANGLE);

  // 2. Reload: forward (fast, no load). Stops early if the limit switch is hit.
  startMove(travelSteps, RELOAD_DIR, reloadPeriodUs, true);
  kickState = K_RELOAD;
}

// Call every loop(): advances the kick when each move finishes.
void updateKicker() {
  if (mvActive) return;

  switch (kickState) {
    case K_RELOAD:
      // 3. Servo to latch
      myServo.write(SERVO_LATCH_ANGLE);
      // 4. Pullback: backward (slow, under load)
      startMove(travelSteps, PULL_DIR, pullPeriodUs);
      kickState = K_PULL;
      break;

    case K_PULL:
      kickState = K_IDLE;
      Serial.println(F("KICK DONE"));
      break;

    default:
      break;
  }
}

// Power went off mid-kick: stop stepping and forget the sequence. The kicker's position is
// unknown after this, so the Pi re-homes it once the power is back.
void abortKick() {
  if (mvActive) endMove();
  kickState = K_IDLE;
}

// ---------------- Command parsing ----------------

void handleCommand(char* line) {
  char* cmd = strtok(line, ", \t");
  if (!cmd) return;
  for (char* p = cmd; *p; p++) *p = toupper(*p);

  // Collect up to 4 numeric args
  long args[4];
  uint8_t n = 0;
  char* tok;
  while (n < 4 && (tok = strtok(NULL, ", \t")) != NULL) {
    args[n++] = atol(tok);
  }

  if (strcmp(cmd, "SPEED") == 0) {
    if (n < 1) { Serial.println(F("ERR speed")); return; }
    defaultSpeed = clampSpeed(args[0]);
    Serial.println(F("OK"));
    return;
  }

  if (strcmp(cmd, "SENSE") == 0) {
    sendSensorReport();
    return;
  }

  if (strcmp(cmd, "TEAM") == 0) {
    sendTeamReport();
    return;
  }

  if (strcmp(cmd, "POWER") == 0) {
    sendPowerReport();
    return;
  }

  if (strcmp(cmd, "SWITCHES") == 0) {
    sendSwitchReports();
    return;
  }

  if (strcmp(cmd, "EVADE") == 0) {
    if (n != 1) { Serial.println(F("ERR args")); return; }
    evadeEnabled = (args[0] != 0);
    evadeOffSinceMs = millis();
    return;
  }

  // ---- Kicker commands ----
  if (strcmp(cmd, "KICK") == 0 || strcmp(cmd, "LAUNCH") == 0) {
    if (n != 0) { Serial.println(F("ERR args")); return; }
    if (kickerBusy()) { Serial.println(F("ERR busy")); return; }
    if (!powerOn) { Serial.println(F("ERR nopower")); return; }
    startKick();
    return;
  }

  if (strcmp(cmd, "HOME") == 0) {
    if (kickerBusy()) { Serial.println(F("ERR busy")); return; }
    if (homeKicker()) Serial.println(F("HOME DONE"));   // else it already printed HOME FAIL
    return;
  }

  if (strcmp(cmd, "STEPS") == 0) {
    if (kickerBusy()) { Serial.println(F("ERR busy")); return; }
    if (n != 1 || args[0] < 1 || args[0] > 20000) {
      Serial.println(F("ERR STEPS must be 1-20000"));
      return;
    }
    travelSteps = (int)args[0];
    Serial.print(F("Steps set to "));
    Serial.print(travelSteps);
    Serial.println(F(". Re-homing..."));
    homeKicker();
    return;
  }

  if (strcmp(cmd, "PULL") == 0) {
    if (n != 1 || args[0] < 300 || args[0] > 4000) {
      Serial.println(F("ERR PULL must be 300-4000 (lower = faster)"));
      return;
    }
    pullPeriodUs = (unsigned int)args[0];  // takes effect on the next move
    printKickerSettings();
    return;
  }

  if (strcmp(cmd, "RELOAD") == 0) {
    if (n != 1 || args[0] < 300 || args[0] > 4000) {
      Serial.println(F("ERR RELOAD must be 300-4000 (lower = faster)"));
      return;
    }
    reloadPeriodUs = (unsigned int)args[0];  // takes effect on the next move
    printKickerSettings();
    return;
  }

  if (strcmp(cmd, "KSET") == 0) {
    printKickerSettings();
    return;
  }

  // Manual test: "EN,1" energizes the stepper, "EN,0" releases it.
  // With EN,0 the shaft should turn freely by hand and be silent.
  // Stays energized until EN,0 or the next kick/home starts.
  if (strcmp(cmd, "EN") == 0) {
    if (kickerBusy()) { Serial.println(F("ERR busy")); return; }
    if (n != 1) { Serial.println(F("ERR EN,0 or EN,1")); return; }
    stepperHold = (args[0] != 0);
    if (stepperHold) stepperEnable(); else stepperDisable();
    Serial.println(stepperHold ? F("STEPPER ENABLED") : F("STEPPER DISABLED"));
    return;
  }

  // ---- Drive commands ----
  // During a dodge the Pi's drive commands are ignored. (Everything above this line,
  // KICK included, is always obeyed. The dodge's own command gets through because
  // `evading` is only set after it has been sent.)
  if (evading) return;
  if (n != 0 && n != 1 && n != 4) { Serial.println(F("ERR args")); return; }

  for (uint8_t a = 0; a < NUM_ACTIONS; a++) {
    if (strcmp(cmd, ACTIONS[a].name) != 0) continue;

    uint8_t spd[4];
    for (uint8_t i = 0; i < 4; i++) {
      if (n == 4)      spd[i] = clampSpeed(args[i]);
      else if (n == 1) spd[i] = clampSpeed(args[0]);
      else             spd[i] = defaultSpeed;
      setMotor(i, ACTIONS[a].dir[i], spd[i]);
    }
    return;
  }
  Serial.println(F("ERR cmd"));
}

// ---------------- Setup / loop ----------------

void setup() {
  Serial.begin(115200);

  for (uint8_t i = 0; i < 4; i++) {
    pinMode(IN1[i], OUTPUT);
    pinMode(IN2[i], OUTPUT);
    pinMode(PWM_PIN[i], OUTPUT);
  }
  stopMotors();

  // --- Ultrasonic Sensor Setup
  pinMode(trigFront, OUTPUT); pinMode(echoFront, INPUT);
  pinMode(trigBack, OUTPUT);  pinMode(echoBack, INPUT);
  pinMode(trigLeft, OUTPUT);  pinMode(echoLeft, INPUT);
  pinMode(trigRight, OUTPUT); pinMode(echoRight, INPUT);

  // --- Kicker Setup
  stepperDisable();               // set the level BEFORE making it an output,
  pinMode(enablePin, OUTPUT);     // so the driver never gets a brief enable at boot
  pinMode(stepPin, OUTPUT);
  pinMode(dirPin, OUTPUT);
  pinMode(limitSwitchPin, INPUT_PULLUP);
  digitalWrite(stepPin, LOW);
  myServo.attach(servoPin);

  // --- Team switch
  pinMode(TEAM_PIN, INPUT_PULLUP);
  delay(5);                       // let the pull-up settle before the first reading
  teamBlue = teamRaw = readTeamBlue();
  teamRawSinceMs = millis();

  // --- Play / defend switches
  for (uint8_t i = 0; i < 2; i++) {
    pinMode(toggles[i].pin, INPUT_PULLUP);
  }
  delay(5);                       // let the pull-ups settle before the first reading
  for (uint8_t i = 0; i < 2; i++) {
    toggles[i].on = toggles[i].raw = readToggle(toggles[i]);
    toggles[i].rawSinceMs = millis();
  }

  // --- Motor power sense: start from a real reading
  if (POWER_SENSE_DIGITAL) {
    pinMode(POWER_DIGITAL_PIN, INPUT);    // no pull-up: the 10k resistor pulls it to GND
    powerOn = digitalRead(POWER_DIGITAL_PIN) == HIGH;
  } else {
    powerVolts = readPowerVolts();
    powerOn = powerVolts > POWER_ON_VOLTS;
  }
  powerChangeSinceMs = millis();

  Serial.println(F("Ready... awaiting kicker home command"));
  sendTeamReport();
  sendPowerReport();
  sendSwitchReports();
}

void loop() {
  // --- 0. Advance the kick sequence; keep the stepper de-energized when idle
  updateKicker();
  if (!mvActive && !stepperHold) stepperDisable();

  // --- 1. Read Serial commands FIRST so the buffer never overflows
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      buf[bufLen] = '\0';
      handleCommand(buf);   // drive commands are ignored in there while dodging; a KICK never is
      bufLen = 0;
    } else if (bufLen < BUF_SIZE - 1) {
      buf[bufLen++] = c;
    } else {
      bufLen = 0;  // overflow: drop the line
    }
  }

  // --- 2. Ultrasonic collision avoidance (only with motor power: without it the
  //        motors can't move, and a stale dodge would lurch when the power comes back)
  updatePower();
  if (evading) {
    // In a dodge: once the 200 ms are up, stop the motors and listen to the Pi again.
    if (millis() >= evadeEndTime) {
      stopMotors();
      evading = false;
    }
  } else {
    distFront = getDistance(trigFront, echoFront);
    distBack = getDistance(trigBack, echoBack);
    distLeft = getDistance(trigLeft, echoLeft);
    distRight = getDistance(trigRight, echoRight);

    if (!evadeEnabled && millis() - evadeOffSinceMs >= EVADE_OFF_MAX_MS) {
      evadeEnabled = true;          // the Pi stopped asking: dodging back on (safety)
    }

    char evadeCmd[10] = "";
    const char *evadeWhy = NULL;
    if (EVADE_FRONT && distFront <= STOP_DISTANCE) { strcpy(evadeCmd, "BACK");    evadeWhy = "E,FRONT"; }
    else if (distBack <= STOP_DISTANCE)            { strcpy(evadeCmd, "FORWARD"); evadeWhy = "E,BACK"; }
    else if (distLeft <= STOP_DISTANCE)            { strcpy(evadeCmd, "STRAFER"); evadeWhy = "E,LEFT"; }
    else if (distRight <= STOP_DISTANCE)           { strcpy(evadeCmd, "STRAFEL"); evadeWhy = "E,RIGHT"; }

    if (evadeCmd[0] != '\0' && powerOn && evadeEnabled) {
      Serial.println(evadeWhy);     // tell the Pi it hit (nearly) a wall
      handleCommand(evadeCmd);
      // Ignore the Pi's drive commands for the next 200 ms while we move away
      evadeEndTime = millis() + 200;
      evading = true;
    }
  }

  // --- 3. Team, play and defend switches: report changes right away, plus a reminder every second
  updateTeamSwitch();
  updateToggles();

  // --- 4. Every REPORT_INTERVAL_MS, send the latest distances to the Pi
  if (millis() - lastReportMs >= REPORT_INTERVAL_MS) {
    lastReportMs = millis();
    sendSensorReport();
  }
}

// --- Ultrasonic Sensor Function (DO NOT DELETE THIS) ---
float getDistance(int trigPin, int echoPin) {
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  float echoTime = pulseIn(echoPin, HIGH, 30000);
  if (echoTime == 0) return 999.0;
  return echoTime / 148.0;
}
