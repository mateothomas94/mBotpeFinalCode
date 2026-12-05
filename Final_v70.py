"""
Final_v70.py  -  Phases 0-4 tools, Phase 5 behaviors incl. goal cue and shooting.

New in v3: --mode colors. Click on the ball / cards / goal box in the web page to set each
camera's color ranges; a live mask shows what they pick up; Save writes them to the
calibration file (under --where home or field). The false-alarm count (step 1.4) is a
button on the same page. Monitor mode now draws every saved color's detections.

New in v4: --mode measure (ball distance table, ball at the kicker, spot checks), and the rear
camera reconnects by itself if its USB cable drops out.

New in v5: ball gap from the ball's WIDTH (gap + c = K / width, fitted to the 2.1 rows), with the
front sensor used close in and straight ahead; a live AT KICKER indicator (camera rule or
sensor rule).

New in v6: width corrected for the ball's angle (off-center balls look wider); sensor rule for
AT KICKER at 3 in (it read 2 in more than the true gap, so 5 fired about 3 in early); --mode
kickauto: arm = kick by itself the moment the ball is AT KICKER (4.4 safety), go <speed> = drive
straight at the ball and kick on the trigger (4.3).

New in v7: drive mode measures how far each move TURNED the robot from the front camera (the
picture slides sideways as it turns), saves every move as a motion row, and takes the distance
you measure with  dist <in>  and  side <in>. kickauto "go" gives up after 6 s instead of 3.

New in v8: --mode behave runs one behavior at a time from a prompt:
  search          turn to find the ball (toward where either camera last saw it) and center it
  approach [kick] curve onto the ball and stop (or kick) when it's at the kicker
  orbit <deg>     circle the ball, keeping it centered, until the robot has turned <deg>
The camera turn measurement runs all the time, so the robot remembers which way the ball was.

New in v9 (after the first behavior test, 2026-11-17):
  - turn measurement uses only the upper half of the picture, with the ball blanked out (it
    under-counted during the orbit: the ball stays put in the picture and the near floor slides)
  - search slows earlier, stops ~10 deg before center, settles, and nudges if needed (it overshot 9-20)
  - orbit is ONE smooth move: STRAFER/STRAFEL with the front wheels slower than the rear ones =
    slide sideways while turning toward the ball; the front/rear ratio steers to keep the ball centered
  - "approach kick" also accepts typos like "kickh"

New in v10 (for the first field visit):
  - cards: green / purple, top or bottom (above or below each camera's level line), in both cameras;
    which goal it is from the left-right color order; the light-gray goal box
  - measure mode: layout (step 0.5, reads both goals' color order by itself), goal <in> and
    goalrear <in> (2.3 / 2.4: card spacings and the goal box at a measured distance)
  - orbit: the camera turn reading runs ~20% low while orbiting (sliding sideways shifts the room
    the other way), so orbit progress is scaled by ORBIT_GYRO_SCALE

New in v11: gray / white targets (low saturation) ignore hue: a gray's hue is random noise, so
its range is set by saturation and brightness only.

New in v12: the goal box is only looked for BELOW each camera's level line (it's on the floor);
the walls and white pipes are the same kind of gray but are above it.

New in v13 (first field visit, 2026-11-17): the rear camera's top/bottom card line moves to row
260 (its bottom cards sat at rows 298-324, right on the old line at 296).

New in v14: false balls (pink/purple cards) are turned down. A ball must (1) sit on the floor:
its bottom below the level line, (2) be round: not square like a card, and (3, front camera)
be the right width for where it sits, from the 2.1 distance table. Rejected candidates show as
thin gray boxes with the reason on the colors / measure pages.

New in v15 (from the field false-alarm snapshots, 2026-11-17):
  - ball: the size check also works closer than the nearest table row (red parts on another
    robot near the bottom of the picture got through); a blob touching the bottom must be at least
    ball-wide (a hand at the rear camera's corner got through); a loose ball can't be flatter than 1.6:1
  - goal box: only counts if dark MAT is just below it (the shiny floor beyond the goal and outside
    the barrier is the same gray, but has a white pipe below it, not mat)
  - the rear camera prints one line when it can't be opened, not a repeating OpenCV warning

New in v16: goal cue + shooting (P3, P5, P6, P7) in --mode behave:
  - goal cue: which goal each camera sees (card order, one post + the goal box, or the goal box
    near where a goal was), which way (+ = left) and how far (card spacing, fitted to the goal rows);
    the robot remembers both goals' directions with the camera turn measurement (the other goal is
    taken as straight the other way)
  - shoot: find the ball, get close, orbit until their goal is behind the ball (within 15 deg), then
    approach and kick, and push on for 0.8 s. COMMIT once their goal box is ahead (wide and crossing
    the middle): from then on it shoots even if the cards drop out of view. Never kicks with our
    goal (or our goal box) ahead. Ball pinned at a wall and not lined up: wall spin toward their goal.
  - penalty / kickoff: the same shoot, with a 15 s limit for the penalty
  - the ball in front of the goal box: gray pieces beside the ball are joined into one box, and
    the ball doesn't count in the "dark mat below" check
  - close to a goal: one bottom card + the goal box says which goal (the box is inside the posts);
    bottom pair distance works from one goal row (camera offset borrowed from the top-pair fit)
  - no goal known: spins up to 200 deg to find one (front or rear, either goal is enough);
    their goal unknown but ours known and behind (120+ deg): kicks anyway as a clear
  - v18: one bottom card + box must sit at a far corner of the box, and only fills in a goal
    that isn't already remembered (pairs and posts always update)
  - v19: a post only names its goal when its bottom card is at a goal box corner; every goal
    memory change is printed (what moved it); turn <deg> in behave; skipped turn frames on the page
  - v20: the goals must stay roughly opposite: a post or single card that would put both goals on
    the same side is ignored (a green+purple pair still overrides)
  - v21: a post only refines a remembered goal (within 45 deg); only a green+purple pair can move it far
  - v22: commits only with the ball within 18 in; a front goal sighting the memory ignored can't
    block a shot; ball lost while straight ahead: keeps driving for up to 1.5 s instead of turning
  - v23: at-kicker rules from the field (ball at 8 in: top row 288; at the kicker: top row 325,
    front 2 in, only ~1300 red px in the window): camera rule top row 285 -> 318, sensor rule red 2000 -> 800
  - v24: commit needs the goal lined up too (field: committed 29 deg off, kicked 43 deg off), and is
    dropped if the goal swings past the keep window; line-up window 15 -> 10 deg (up to 20 close in)
  - v25: camera kick row 318 -> 308 (318 was late), and  kicktop <row>  in behave sets + saves it live
  - v26: their goal set as "opposite of ours" is only a guess (wrong off the middle of the field):
    never shoots or commits on it; orbits to it, sweeps 60 deg each side for the real goal
    (open side first), then clears if our goal is behind
  - v26: last 18 in of an attack: slides sideways to center the ball (mecanum) and turns only to keep
    facing their goal (field log: curving after an off-center ball swung the goal 22 deg off)
  - v27: no commit from a goal box that was only named from the guess (field: committed at a wall,
    kicked into it); attacking but the ball not coming closer for 1 s = pinned: wall spin
  - v28: orbit not getting the goal any closer for 1.5 s (wall / the Arduino's wall dodge) = blocked:
    drive to the ball and wall-spin it toward their goal
  - v29: kick timing predicts: camera rule fires when (top row now + closing speed x lead) reaches the
    row at the kicker, so faster approaches kick earlier. kicktop = row at the kicker (322),
    kicklead <ms> = lead (250). Each KICK logs the top row and closing speed.
  - v30: kick on GAP, not picture rows: front sensor when it sees the ball (least lag), else the
    camera row turned into inches; kicks when gap <= drive speed x kicklead (default 200 ms)
  - v31: kick lead uses the MEASURED closing speed (front sensor / camera gap over 0.5 s), capped by
    the driven speed, so a short run-up doesn't kick early; KICK lines show both speeds
  - v32: the front sensor gap is moved on by closing speed x how old the reading is (8 Hz readings
    made post-orbit kicks up to 1.5 in late)
  - v33: goal box must be at least 110 px wide and fill 55% of its box (PVC bends at the floor
    passed); one card + box never writes the goal memory, it only confirms
  - v34: slower turning while looking/lining up (less blur): search 255 -> 170 (slow 150 -> 130),
    look-around 255 -> 160, turn-to-ball 200 -> 160, orbit 255/120 -> 220/105. Driving straight,
    wall spin and unstick stay at full speed
  - v35: a green+purple "pair" on nearly the same spot (one card read as both colors) is ignored
    (crashed with spacing 0, and flipped theirs/ours); an error in the behavior code stops the
    robot and logs it instead of killing the camera thread
  - v36: a green+purple pair must look like a goal: similar card sizes, level, spacing that fits the
    card size (from the goal rows), and under 165 in away (field: clutter outside the field read as
    "ours 197 in" and it shot the wrong way)
  - v37: kicker refresh: no kick for 15 s (and the ball not within 14 in) -> one kick cycle
  - v37: play  (behave command) = shoot, then again, forever; --play starts it when the 12V is
    switched on and stops it when it's switched off
  - v38: colors page "SAVE + keep old": widens the saved range to also cover the new clicks (one range
    for sunny + dusk light); S/V margins on new ranges 20/25 -> 25/35
  - v70: line-up window 10 -> 20 deg (lose at 28)
  - v69: field model for the goals. Off the center line the goals aren't 180 apart (side of the
    field facing theirs: theirs 0, ours ~135), so the +180 guess sent it the wrong way in corners.
    Now it keeps the field direction (set at kickoff, re-measured whenever both goals are seen with
    distances) and length (144 in, re-measured), and seeing one goal places the other where it really
    is. Goals-too-close rejection 120 -> 60 deg (corners are ~75-90). A post can now correct an
    estimated / guessed goal. Estimates can be shot at (GOAL_EST_CAN_SHOOT), never committed to
  - v68: ball-stuck window 5 -> 3 s; when stuck: spin, small back-up, spin again (same way).
    Wall flick always happens: once wall mode is at the ball (kicking range, front sensor < 5 in,
    ball dropped under the camera, or 2.5 s of driving) it pushes 0.25 s and flicks on the clock -
    losing sight of the ball no longer cancels it. Approach + orbit combo: closing in with their goal
    known but not lined up, it slides around the ball while it drives in (COMBO_* settings)
  - v67: kickoff runs at 100% speed for the first 7 s of play / kickoff (KICKOFF_FULL_SPEED_SEC),
    then the normal speed cap
  - v66: ball-stuck check: front sensor < 5 in for 90% of 5 s with the ball seen -> back up 0.1 s,
    spin 0.6 s toward the side (L / R sensor) with more room. Runs in every behavior, wall mode too
  - v65: front ball color takes the bright half too: no brightness ceiling, saturation floor <= 90
    (no recalibration - built from the saved range)
  - v64: the camera picture is stretched sideways (whole ball = 1.33x wider than tall): v57's half-ball
    rule took EVERY ball for half a ball and stretched its box down, setting off the kick early - fixed.
    Kickoff slides and drives forward together, the slide finishing before the ball
  - v63: goal box logic off: goals are named only from green+purple card pairs (and posts only refine
    a known goal); no commit - a shot is taken when it's lined up with their goal
  - v62: (built on v60 = v59 without sound) kickoff: play (and  kickoff ) start by sliding sideways until
    the ball is straight ahead, then go forward - no lane left when starting off to the side
  - v60: all sound code removed (no --quiet / --sound-device options, no sound commands)
  - v59: the red-patch fallback is front camera only (the washed-out rear camera reads white as red)
  - v58: if nothing passes the ball checks, the biggest red blob in the bottom half of the picture is
    taken as the ball (BALL_RED_FALLBACK = False turns this off)
  - v57: a far ball whose bottom half is in shadow (only the lit top half detected) still counts:
    wider-than-tall allowed up to 2.4:1 (taller-than-wide still 1.6), and its floor / size checks and
    box use the full ball (bottom = top + width). No color recalibration needed.
  - v56: wall mode drives in 0.25 s more once the ball is in kicking range, then flicks
  - v55: sounds only for power_on, play (start), kick and orbit_blocked (= ball at a wall / wall mode)
  - v54: after each flick, wall mode is simply off (no "is it off the wall?" checks); hitting the wall
    again puts it back in
  - v53: wall mode: drive up to the ball, then in kicking range FLICK it - spin 0.5 s away from the wall
    (wall right -> CCW, wall left -> CW), back up, repeat until the ball is off the wall. No kick.
  - v52: one LEFT/RIGHT dodge with the ball within 24 in = wall mode = drive straight into the ball and
    kick it (never at our goal); no spins, no "not coming closer" spin; push while the kicker re-arms
  - v51: the Arduino reports each wall dodge (E,LEFT ...): 2 in 2 s near the ball = wall mode; in wall
    mode the Arduino's dodging is switched off (EVADE,0) and the stuck check is skipped, so it can work
    the ball off the wall instead of being bounced away. Needs the new Arduino code.
  - v50: kick timing uses the asked-for speed again (cap applied after); wall mode: kicks the ball off
    whichever way it faces (never at our goal), spins while the kicker re-arms, starts as soon as an
    orbit would slide into a wall, and carries over into the next shot attempt
  - v49: defend = strafe only (no heading hold, re-centering or side limits)
  - v48: speed cap (default 80% in behave, speed <pct>); defend slides by the ball's sideways
    offset in inches (min 170) and stops 12 in from a side (was 22); wall mode sticks until the
    ball has moved: no orbiting, spin it off, alternate spin directions
  - v47: sounds go to the aux (headphone) jack by default - no flag needed; --sound-device default =
    system output (Bluetooth); ffplay errors logged to logs/sound_errors.txt
  - v46: sounds: 30 s between sound bytes; play = 15 s from the start that nothing cuts off and
    that ignores the 30 s wait; power_on still loops until the next sound / state.  sound <name>  ignores both
  - v45: sounds: a folder per event (random pick), mp3/m4a/wav/ogg via ffplay; long files play a 15 s
    clip from a random point in the first half; power_on / play loop until the next sound or state
  - v44: kicker refresh turned off (KICK_REFRESH_ON = False brings it back)
  - v43: the 12V switching on (or being on at start-up) always homes the kicker, in every mode
  - v42: PLAY and DEFEND switches (Arduino S,PLAY / S,DEFEND lines): 12V on + PLAY = play,
    + DEFEND = penalty defense ( defend : only slides left/right to block). Switches off = testing
    as usual. Needs the Arduino code with the switches (robot_control_switches.ino)
  - v41: --play without a keyboard (autostart service) keeps running instead of quitting
  - v40: ball_found sound (ball back in sight of either camera after 1+ s)
  - v39: sounds: an mp3 per event / state in ~/Finals/sounds/<name>.mp3 (mpg123; --quiet = off,
    --sound-device plughw:Headphones to pick the jack); behave:  sounds  lists them,  sound kick  tests
  - any behavior: told to move but the camera view frozen (1.5 s with a sensor under 8 in,
    2.5 s without) -> back up if clear, then turn away from the nearer side

Modes (the web page at port 5000 works in all of them):
  python3 Final_v70.py --mode monitor     watch sensors, power, team, cameras (+ saved color detections)
  python3 Final_v70.py --mode drive       type drive commands, e.g.  FORWARD 255 0.5   or  all
  python3 Final_v70.py --mode kicktest    home the kicker, then Enter = one kick (times KICK -> KICK DONE)
  python3 Final_v70.py --mode colors      click targets on the web page to set color ranges
  python3 Final_v70.py --mode measure     type a spot (e.g.  ball 24) and it records the ball there
  python3 Final_v70.py --mode kickauto    arm / go 200: kicks by itself when the ball is at the kicker
  python3 Final_v70.py --mode behave --where field --play   play by itself (12V switch = start/stop)
  python3 Final_v70.py --mode behave      search / approach [kick] / orbit <deg> / shoot / penalty / kickoff
Add --no-arduino to try it at a desk without the Arduino.

Every run writes logs/run_<date>_<time>_<mode>.csv (10 rows a second) and
logs/run_<date>_<time>_<mode>_events.txt (one line per event). The calibration file
final_calibration.json is created next to this file if it doesn't exist; later versions fill it.
"""
import os
import sys
os.environ.setdefault("LIBCAMERA_LOG_LEVELS", "*:ERROR")   # hide libcamera's INFO lines (before import)
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")          # no repeating OpenCV warnings (before import)
import argparse
import csv
import glob
import json
import logging
import threading
import time
from datetime import datetime

import cv2
import numpy as np
import serial
from flask import Flask, Response, jsonify

VERSION = "Final_v70"

# =====================================================================
#                              SETTINGS
# =====================================================================
# Hardware (unchanged from the better_v# programs)
IMAGE_W, IMAGE_H = 640, 360        # front camera image
REAR_ENABLED = True
REAR_DEVICE = "auto"               # "auto" = first USB camera, or e.g. "/dev/video1"
REAR_RAW_W, REAR_RAW_H, REAR_FPS = 640, 480, 30
REAR_ROTATE_180 = False
SENSOR_ORDER = ("front", "back", "left", "right")   # order of the numbers in "D,f,b,l,r"
TEAM_NAMES = {"BLUE": "orange", "YELLOW": "yellow"}  # what the sketch says -> our team name
ARDUINO_BAUD = 115200
ARDUINO_WAIT_SEC = 15.0            # at start-up, wait this long for the Arduino to appear
HOME_TIMEOUT_SEC = 15.0
KICK_DONE_TIMEOUT_SEC = 8.0

# Drive test (mode drive)
DRIVE_ACTIONS = ("FORWARD", "BACK", "STRAFEL", "STRAFER", "DIAGR", "DIAGL", "DIAGRB", "DIAGLB",
                 "FRIGHT", "FLEFT", "TURNCW", "TURNCCW", "REARR", "REARL")
DEFAULT_SPEED = 150
DEFAULT_SEC = 0.5
MAX_SEC = 5.0                      # a typo can't send it across the room for long
ALL_SEQUENCE = ("FORWARD", "BACK", "STRAFEL", "STRAFER", "TURNCW", "TURNCCW")   # step 0.2
ALL_PAUSE_SEC = 2.0                # pause between moves in "all" so you can see each one
GYRO_COAST_SEC = 0.6               # keep measuring the turn this long after STOP (the robot coasts)
GYRO_WIDTH = 320                   # frames are shrunk to this width for the turn measurement
GYRO_MIN_RESPONSE = 0.05           # frame pairs that match worse than this are skipped (blur)
GYRO_TOP_FRAC = 0.5                # only the upper part of the picture: far things show the turn,
                                   # the near floor slides when the robot moves sideways

# Colors (mode colors)
COLOR_TARGETS = ("ball", "green", "purple", "goalbox")
TARGET_LABEL = {"ball": "Ball", "green": "Green card", "purple": "Purple card", "goalbox": "Goal box"}
TARGET_BGR = {"ball": (0, 0, 255), "green": (0, 255, 0), "purple": (255, 0, 200), "goalbox": (255, 255, 0)}
MIN_AREA = {"ball": 150, "green": 40, "purple": 40, "goalbox": 1500}   # px (640x360): smaller blobs ignored
SAMPLE_HALF = 3              # one click samples a 7 x 7 patch
RANGE_PCT = (3, 97)          # a range covers these percentiles of the clicked pixels...
RANGE_MARGIN = (4, 25, 35)   # ...widened by this much in H, S, V
GRAY_MAX_SAT = 45            # clicked pixels this unsaturated (median) = a gray: any hue counts
DETECT_HZ = 15               # how often detections run when nobody watches (false-alarm count)
FALSE_SNAPS = 3              # snapshots saved per camera and target during the false-alarm count
CAMS = ("front", "rear")

# Measurement (mode measure)
FRONT_HFOV_DEG = 66.85       # front camera's horizontal view (calibrated earlier): pixel column -> angle
KICK_WINDOW = (160, 270, 480, 360)   # x0, y0, x1, y1: bottom-middle box where the ball sits at the kicker
MEASURE_SEC = 2.0            # each typed spot records this long and keeps the median
BALL_MAX_ASPECT = 2.0        # a ball box can't be more than 2x wider than tall (or taller than wide),
                             # unless it's cut off by the bottom edge of the picture
EDGE_PX = 3                  # a box this close to the bottom edge counts as touching it
FIT_MIN_GAP = 10             # width model is fitted to rows at least this far (closer = cut off)
FULL_BALL_RATIO = 0.5        # cut off at the bottom but at least this tall vs wide: the center is
                             # still in view, so the width is the full diameter
SENSOR_TRUST_IN = 24         # front sensor gives the gap when it reads this close...
SENSOR_TRUST_DEG = 8         # ...and the ball is within this angle of straight ahead
# Ball at the kicker (2.2 on 2026-11-17: tops 295-315, centers x 136-447, sensor 2 in
# when centered or right, but it MISSED the ball 2 in to the left). Either rule counts:
KICK_ROW_8IN = 288           # v30: ball top row with the ball 8 in out (field)
SENSOR_MAX_AGE_SEC = 0.25    # the sensor gap is moved on by (closing speed x reading age), at most this old
CLOSING_WINDOW_SEC, CLOSING_MIN_SEC = 0.5, 0.2   # measured closing speed: over the last 0.5 s (0.2 s at least)
KICK_STILL_GAP_IN = 0.7      # not moving: "at the kicker" means a gap this small
KICK_HIT_ROW = 322           # v29: ball top row at the kicker (field: 325 touching); the camera rule
KICK_LEAD_SEC = 0.20         # fires when (row now + closing speed x lead) reaches it, so the kick
TOP_RATE_WINDOW_SEC = 0.25   # point moves out when the robot comes in faster
TOP_RATE_MAX = 200           # px/s cap on the closing speed (noise)
KICK_CX_RANGE = (100, 540)   # ...and its center is between these columns
KICK_SENSOR_DISTANCE = 3     # sensor rule: front sensor at most this (in; it reads ~2 in over the gap)...
KICK_RED_MIN_PIXELS = 800   # ...and at least this much red in the kicker window
GO_MAX_SEC = 6.0             # kickauto "go": stop if no kick by then...
GO_BALL_LOST_SEC = 0.5       # ...or if the ball has been out of sight this long

# Behaviors (mode behave). Speeds and rates from Phase 3 (2026-11-17, home floor):
# turn 114 deg/s at 255, ~70 at 150; forward 17.5 in/s at 255; strafe 13 in/s at 255; nothing moves below 100.
REAR_HFOV_DEG = 54.2         # rear camera's view (fitted 2026-11-16); pixel column -> angle
BALL_MEMORY_SEC = 3.0        # where the ball was (heading) is trusted this long after the last sighting
CENTER_DEG = 6               # search is done when the ball is within this of straight ahead
SEARCH_SLOW_DEG = 30         # ...turns at SEARCH_SLOW_SPEED once the ball is this close to center...
SEARCH_STOP_LEAD_DEG = 10    # ...and stops this far before center (it coasts ~10-20 deg, test 1)
SEARCH_SETTLE_SEC = 0.4      # after stopping, wait this long, then check
SEARCH_NUDGE_SPEED = 130     # nudge back toward center at this speed if it's still off
SEARCH_MAX_NUDGES = 3
SEARCH_SPEED, SEARCH_SLOW_SPEED = 170, 130   # v34: was 255/150 (blur while spinning)
SEARCH_COMMIT_SEC = 1.0      # keep the chosen turn direction at least this long...
SEARCH_FLIP_MAX_DEG = 150    # ...and never flip while the ball is roughly behind (either way is as short)
SEARCH_MAX_TURN_DEG = 720    # give up after two full turns
APPROACH_TURN_FIRST_DEG = 25 # ball further off than this: turn in place first
APPROACH_TURN_SPEED = 160   # v34: was 200
APPROACH_FAR_SPEED = 255     # drive speed while the ball is far...
APPROACH_NEAR_SPEED = 200    # ...and once it's within APPROACH_NEAR_GAP (moving kicks connect at both)
APPROACH_NEAR_GAP = 18
STEER_PER_DEG = 6            # inner wheels slow by this much per degree the ball is off center
LOST_SEC = 0.7               # ball out of sight this long: the behavior stops
ORBIT_GAP = 10               # orbit at about this gap (in)...
ORBIT_GAP_TOL = 6            # ...stepping in or out when it's off by more than this
ORBIT_REAR_SPEED = 220       # orbit = STRAFER/STRAFEL with the rear wheels at this...
ORBIT_FRONT_SPEED = 105      # ...and the front wheels slower (slide sideways + turn toward the ball)
ORBIT_STEER_PER_DEG = 6      # front speed changes this much per degree the ball is off center
ORBIT_REAIM_DEG = 25         # ball further off than this: stop and turn back to it first
ORBIT_STOP_LEAD_DEG = 10     # stop this far before the target (it coasts)
ORBIT_TURN_SPEED, ORBIT_STEP_SPEED = 160, 200   # v34: orbit 255/120 -> 220/105, re-aim turn 200 -> 160
ORBIT_GYRO_SCALE = 1.23      # true turn / camera reading while orbiting (home floor: ~210 real vs 171
                             # and 170 read). Recheck on the field.
# Goals (field)
HORIZON_ROW = {"front": 180, "rear": 260}   # a card centered above this row is a TOP card, below a
                             # BOTTOM card. Field 2026-11-17: front tops at rows 40-130, bottoms 206;
                             # rear tops 94-200, bottoms 298-324
CARD_MAX_ASPECT = 2.0        # a card box can't be more than 2x as wide as tall or the reverse...
CARD_MIN_FILL = 0.5          # ...and the color must fill at least half of its box
GOALBOX_BELOW_PX = 10        # the goal box is looked for only this far below the level line and lower
# Ball shape checks (cards are squares, and top cards float above the floor)
BALL_BELOW_HORIZON_PX = 5    # the ball's bottom must be at least this far below the level line
BALL_MIN_CIRC = 0.6          # roundness 4*pi*area/perimeter^2: circle 1.0, square 0.79, ragged less
BALL_MAX_FILL = 0.88         # area / box area: a circle fills 0.79, a square card ~0.95
BALL_SIZE_RATIO = (0.6, 1.7) # front: width / expected width at that row (a card is ~0.45)
BALL_RED_FALLBACK = True     # v58: no blob passes the ball checks -> biggest red blob in the bottom half
                             #      of the picture (front: below row 180, rear: below 260) is the ball
FRONT_BALL_MAX_S_LO = 90     # v65: front ball saturation floor at most this; brightness up to 255
BALL_NATURAL_ASPECT = 1.33   # v64: the picture is stretched sideways: a WHOLE ball is 1.33x wider than tall
                             #      (field: width 119, height ~90). v57-v63 took every ball for a half-lit
                             #      one and stretched its box down ~30 px, which set off the kick early.
BALL_HALF_LIT_ASPECT = 1.35  # v64: half-lit = more than this x flatter than a whole ball (a half ball is 2x)
BALL_WIDE_MAX_ASPECT = 2.4   # v57: wider than tall is OK up to this (top half lit, bottom in shadow)
BALL_FREE_MAX_ASPECT = 1.6   # a ball not cut off by the bottom edge: at most this flat
BALL_TOUCH_MIN_W = {"front": 140, "rear": 110}   # a ball cut off at the bottom is close: at least this wide
PAIR_MAX_SIZE_RATIO = 1.8    # v36: the two cards of a pair can't differ in size more than this...
PAIR_MAX_TILT = 0.3          # ...or in height by more than this x their spacing...
PAIR_RATIO_RANGE = (0.6, 1.6)   # ...and spacing / card width must be within this of the goal rows' value
GOAL_MAX_DIST_IN = 165       # a pair reading farther than this is clutter (field is 144 in long)
PAIR_MIN_SPACING_CARDS = 1.5  # v35: a green+purple pair must be at least this many card widths apart
POST_MIN_SPACING_CARDS = 1.5  # ...and a post's top and bottom card this many card heights apart
GOALBOX_MIN_W = 110          # v33: narrower gray patches (PVC bends at the floor) aren't the goal box...
GOALBOX_MIN_FILL = 0.55      # ...nor are patches that fill less than this of their bounding box
GOALBOX_MAT_MAX_V = 100      # the band just below a goal box must be this dark (the mat)...
GOALBOX_MAT_BAND = (6, 16)   # ...looking this many rows below its bottom edge
TEAMS = ("orange", "yellow")
BEHAVE_TIMEOUT_SEC = {"search": 10.0, "approach": 10.0, "orbit": 12.0,
                      "shoot": 40.0, "penalty": 15.0, "kickoff": 40.0, "turn": 8.0, "play": 1e9, "defend": 1e9}
POWER_ON_HOME_DELAY_SEC = 0.5   # v43: 12V on -> wait this long, then home the kicker (always)
SPEED_PCT_DEFAULT = 80       # v48: behave mode tops out at this % of full speed (less blur); speed <pct>
KICK_REFRESH_ON = False      # v44: OFF (latch fixed). True = bring the 15 s refresh kick back
KICK_REFRESH_SEC = 15.0      # v37: no kick this long -> a refresh kick cycle...
KICK_REFRESH_CLEAR_IN = 14   # ...only with the ball at least this far from the kicker (or not seen)
DEFEND_MIN_SPEED = 170       # v48 defend: slide at least this fast (110 barely moved it sideways)...
DEFEND_GAIN_PER_IN = 20      # ...plus this per inch the ball is off to the side...
DEFEND_DEADBAND_IN = 1.5     # ...and not at all within this many inches of straight ahead
DEFEND_DEFAULT_GAP_IN = 36   # ball distance to assume when it can't be measured
DEFEND_CAMERA_BACK_IN = 4    # camera to robot-center, for the sideways offset
DEFEND_SIDE_MIN_IN = 12      # v48: stop sliding toward a side whose sensor reads less (was 22: stopped it early)
DEFEND_TURN_PER_DEG, DEFEND_TURN_MAX = 4, 40   # hold the starting heading while sliding (max 40: 60 stalled a pair)
DEFEND_HEADING_TOL_DEG = 6   # standing still: re-face the start heading if it's off by more
DEFEND_TURN_ONLY_SPEED = 120
DEFEND_CENTER_AFTER_SEC, DEFEND_CENTER_TOL_IN, DEFEND_CENTER_SPEED = 1.0, 8, 120  # no ball: re-center
DEFEND_KICK = True           # ball reaches the kicker: kick it away
GOAL_BOX_ON = False          # v63: gray goal box detection off (did more harm than good). True = back on
KICKOFF_CENTER_IN = 1.5      # v62 kickoff: slide until the ball is within this many inches of straight ahead...
KICKOFF_SLIDE_IN_S = 11.0    # v64: sideways speed while sliding (in/s, ~170-255 at the 80% cap)...
KICKOFF_FINISH_GAP_IN = 8    # ...the slide must be done this far before the ball...
KICKOFF_MARGIN = 1.5         # ...with this much time to spare (bigger = less forward while sliding)
KICKOFF_FWD_MAX = 200        # forward part at most this
KICKOFF_FULL_SPEED_SEC = 7.0  # v67: play / kickoff runs at 100% (no speed cap) for this long from the start
KICKOFF_SLIDE_MAX_SEC = 3.0  # ...for at most this long...
KICKOFF_NO_BALL_SEC = 1.0    # ...and give up (normal play) if no ball is seen in front for this long
PLAY_SHOT_SEC = 30.0         # play: a shot attempt this long without a kick starts over
TURN_TEST_SPEED, TURN_STOP_LEAD_DEG = 170, 8     # turn <deg>: speed, and stop this early (it coasts)
# Goal cue + shooting (v16). Starting values: the field tests set the real ones.
GOAL_MEMORY_SEC = 30.0       # a goal's direction (kept with the camera turn measurement) is trusted this long
POST_REFINE_DEG = 45         # a post may move a remembered goal at most this far (a pair can move it anywhere)
GOALS_APART_MIN_DEG = 60     # a post / single card that puts the two goals closer than this is ignored
                             # (v69: 120 -> 60: from a corner the goals really are only ~75-90 deg apart)
FIELD_LEN_IN = 144           # v69: goal to goal (in) - re-measured whenever both goals are seen with distances
FIELD_PAIR_SEC = 1.5         # v69: both goals seen (with distances) within this = measure the field from them
FIELD_LEN_RANGE = (90, 200)  # v69: a measured goal-to-goal outside this is a bad reading, ignored
GOAL_EST_CAN_SHOOT = True    # v69: their goal ESTIMATED from ours + the field (not the old +180 guess)
                             #      can be shot at (the own-goal guard still applies)
CARD_BOX_TOL_PX, CARD_BOX_TOL_FRAC = 60, 0.35  # a lone bottom card must be this close to a goal box corner
BALL_JOIN_PX = 20            # gray pieces this close to the ball are one goal box (the ball hides the middle)
GOAL_HALF_W_IN = 20          # close to their goal the line-up window widens to the goal's own width
LOOK_SPEED, LOOK_MAX_DEG = 160, 200   # v34: was 255   # no goal known and the ball not close: spin to look for one...
LOOK_EVERY_SEC = 8.0                  # ...at most this often
ORBIT_PROGRESS_DEG, ORBIT_STALL_SEC = 6, 1.5   # orbit must cut "goal off" by 6 deg every 1.5 s, else blocked
DODGE_WINDOW_SEC, DODGE_WALL_COUNT = 1.0, 1   # v52: one LEFT / RIGHT dodge in the last second...
DODGE_WALL_GAP_IN = 24       # ...with the ball this close in front = wall mode: drive into the ball
EVADE_RESEND_SEC = 1.0       # v51: in wall mode, re-send EVADE,0 this often (the Arduino turns
                             #      dodging back on 3 s after the last one)
ORBIT_WALL_IN = 9            # v50: orbit would slide toward a side reading less than this = wall mode
WALL_MEMORY_SEC = 6.0        # v50: a new shot attempt within this of a wall-mode one starts in wall mode
WALL_PUSH_SEC = 0.25         # v56: at a wall, once in kicking range drive in this much longer, then flick
WALL_FLICK_SEC = 0.5         # v53: at the ball by a wall: spin away from the wall this long
WALL_FLICK_FRONT_IN = 5      # v68: in wall mode, front sensor under this = at the ball (flick)...
WALL_LOST_FLICK_SEC = 1.0    # ...or the ball dropped out of view (it's under the camera) within this...
WALL_DRIVE_MAX_SEC = 2.5     # ...or wall mode has been driving at it this long: flick anyway
WALL_FREE_GAP_IN = 20        # v48: wall mode ends once (after a spin) the ball is this far away...
WALL_MOVED_DEG = 40          # ...or its direction (from where it was stuck) changed this much
WALL_PLAY_SEC = 4.0                             # ...then go to the ball and wall-spin it (this long at most)
PIN_GAP, PIN_SEC, PIN_TOP_PX = 12, 1.0, 5   # attacking within 12 in and the ball's top row not 5 px
                                             # lower after 1 s = it's pinned (wall): wall spin
FINAL_GAP, FINAL_MAX_DEG = 18, 35   # lined up and the ball this close: slide to it instead of curving
FINAL_SLOW_SPEED = 160               # ...forward speed while the ball is 10+ deg off
FINAL_STRAFE_PER_DEG, FINAL_STRAFE_MAX = 7, 110   # sideways speed per degree the ball is off center
FINAL_TURN_PER_DEG, FINAL_TURN_MAX = 3, 50        # turning per degree their goal is off the heading
GUESS_SWEEP_DEG = 60          # their goal only guessed: orbit this far each side of the guess looking for it
CLEAR_AWAY_DEG = 120         # their goal unknown but ours at least this far from ahead: kick anyway (a clear)
GOALBOX_ID_MIN_W = 150       # a goal box with no cards must be at least this wide to count as a goal...
GOALBOX_ID_DEG = 45          # ...and within this of where a goal was, to say which goal it is
OWN_GOAL_NO_KICK_DEG = 60    # our goal within this of straight ahead: never kick
ALIGN_DEG = 20               # v70: 10 -> 20. their goal within this of the ball's direction = lined up...
ALIGN_LOSE_DEG = 28          # v70: 18 -> 28 (same 8 deg hysteresis). ...and stays lined up until it's off by more than this
ALIGN_MAX_DEG = 20           # close to their goal the window widens with the goal's width, up to this
SHOOT_ORBIT_GAP = 16         # not lined up: close in to about this gap, then orbit
COMBO_ON = True              # v68: closing in with their goal known (not a guess): slide around the ball too
COMBO_SLIDE_PER_DEG = 3      # ...sideways speed per degree their goal is off the ball's direction...
COMBO_SLIDE_MAX = 130        # ...at most this...
COMBO_TURN_PER_DEG, COMBO_TURN_MAX = 4, 70   # ...and turning to keep the ball centered
COMMIT_BOX_MIN_W = 300       # commit: their goal box at least this wide (px) and crossing the middle...
COMMIT_MAX_GAP = 18         # ...and only once the ball is this close (v22: it committed at 34 in)
COMMIT_MEMORY_DEG = 35       # ...known to be theirs from the cards, or within this of where theirs was
HIDDEN_AHEAD_DEG, HIDDEN_DRIVE_SEC = 12, 1.5   # ball lost but remembered this close to ahead: drive on this long
PUSH_SEC = 0.8               # after the kick, keep driving this long
SIDE_WALL_IN = 8             # side sensor this close = a wall next to the ball
WALL_PIN_SEC = 0.6           # at the ball, pushing, view frozen this long = pinned
WALL_SPIN_SEC, WALL_SPIN_SPEED, WALL_BACK_SEC = 1.2, 255, 0.3
MIN_DISTANCE = 8             # a sensor this close counts as "something close"
STUCK_SEC, STUCK_NO_SENSOR_SEC = 1.5, 2.5   # view frozen this long while moving = stuck
STUCK_VIEW_CHANGE = 6.0      # mean gray change of a 32x18 thumbnail that counts as "the view moved"
BALL_STUCK_IN = 5            # v66: front sensor under this...
BALL_STUCK_FRACTION = 0.9    # ...for this share of the readings...
BALL_STUCK_WINDOW_SEC = 3.0  # ...over the last this long, with the ball seen = stuck on the ball (v68: 5 -> 3)
BALL_STUCK_SPIN_SEC = 0.5    # v68: then spin toward the side with more room (L vs R sensor) this long,
BALL_STUCK_BACK_SEC = 0.1    # ...back up this long...
                             # ...and spin the same way again for BALL_STUCK_SPIN_SEC
UNSTICK_BACK_SEC, UNSTICK_TURN_SEC, UNSTICK_SPEED = 0.5, 0.8, 255
RESEND_SEC = 0.5             # repeat an unchanged drive command this often (keeps the Arduino fed)

# Web page + logs
WEB_HOST, WEB_PORT = "127.0.0.1", 5000   # reach it with: ssh -L 5000:localhost:5000 gfbb@<pi>
STREAM_FPS, JPEG_QUALITY = 15, 70
LOG_HZ = 10
HERE = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(HERE, "logs")
CALIB_FILE = os.path.join(HERE, "final_calibration.json")

FONT = cv2.FONT_HERSHEY_SIMPLEX

# =====================================================================
#                          COMMAND-LINE FLAGS
# =====================================================================
parser = argparse.ArgumentParser(description=f"{VERSION}: Phase 0 bring-up tools")
parser.add_argument("--mode", choices=("monitor", "drive", "kicktest", "colors", "measure", "kickauto", "behave"), default="monitor")
parser.add_argument("--no-arduino", action="store_true", help="dry run: nothing is sent")
parser.add_argument("--no-rear", action="store_true", help="don't open the rear camera")
parser.add_argument("--where", choices=("home", "field"), default="home",
                    help="where this run is: measurements are saved under this name")
parser.add_argument("--play", action="store_true",
                    help="behave mode: play by itself - starts when the 12V is switched on, stops when it's off")
args = parser.parse_args()

# =====================================================================
#                       CALIBRATION FILE + LOGS
# =====================================================================
CALIB_SECTIONS = ("robot", "colors", "tables", "motion", "kicker", "notes")

def load_calibration():
    """Read final_calibration.json, creating it (empty sections) the first time.
    Code versions only ever add to it; they never wipe what's there."""
    data = {}
    if os.path.exists(CALIB_FILE):
        try:
            with open(CALIB_FILE) as f:
                data = json.load(f)
        except (OSError, ValueError) as e:
            print(f"WARNING: couldn't read {CALIB_FILE} ({e}). Leaving it alone; using empty values.")
            return {k: {} for k in CALIB_SECTIONS}
    changed = not os.path.exists(CALIB_FILE)
    for k in CALIB_SECTIONS:
        if k not in data:
            data[k] = {}
            changed = True
    if changed:
        data.setdefault("created", datetime.now().isoformat(timespec="seconds"))
        save_calibration(data)
    return data

def save_calibration(data):
    tmp = CALIB_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, CALIB_FILE)       # never leaves a half-written file

calib = load_calibration()
os.makedirs(LOG_DIR, exist_ok=True)
run_name = f"run_{datetime.now():%Y%m%d_%H%M%S}_{args.mode}"
events_file = open(os.path.join(LOG_DIR, run_name + "_events.txt"), "a", buffering=1)
start_time = time.perf_counter()

def event(text, show=True):
    """One line in the events log (and on screen)."""
    t = time.perf_counter() - start_time
    events_file.write(f"{t:8.2f}  {text}\n")
    if show:
        print(text)


# =====================================================================
#                           SHARED STATE
# =====================================================================
class State:
    """Everything the threads share. Simple values, replaced whole, so no locks needed."""
    def __init__(self):
        self.arduino = "dry run" if args.no_arduino else "connecting"
        self.dist = None               # {"front": 12, ...} from the last D line
        self.dist_time = None
        self.d_count = 0               # D lines received (for the rate)
        self.d_rate = 0.0
        self.unknown_lines = 0         # lines that weren't any known reply
        self.power = None              # True / False / None = no report yet
        self.power_volts = None
        self.team_raw = None           # "BLUE" / "YELLOW"
        self.play_sw = None            # v42: play switch (True/False, None = no report: old Arduino code)
        self.defend_sw = None          # v42: penalty-defense switch
        self.homed = False
        self.kick_busy = False
        self.kick_sent = None
        self.kicker_settings = None    # {"steps": 1000, "pull_us": 2000, "reload_us": 1000}
        self.last_cmd = "-"
        self.front_fps = 0.0
        self.rear_fps = 0.0
        self.rear_status = "off" if (args.no_rear or not REAR_ENABLED) else "starting"
        self.front_raw = None          # newest camera frames (untouched), for color clicks
        self.rear_raw = None
        self.running = True

S = State()
S.full_speed_until = 0.0     # v67: perf_counter time; the speed cap is off until then (kickoff)
S.drive_cmd = "STOP"
S.last_kick = time.perf_counter()
DRIVE_ACTIONS = ("FORWARD", "BACK", "STRAFEL", "STRAFER", "DIAGR", "DIAGL", "DIAGRB", "DIAGLB",
                 "FRIGHT", "FLEFT", "TURNCW", "TURNCCW", "REARR", "REARL", "STOP")
front_hist = []                        # (time, front sensor) for the measured closing speed (v31)
dodges = []                            # v51: (time, side) of the Arduino's wall dodges, last 5 s
front_long = []                        # v66: (time, front sensor) for the last BALL_STUCK_WINDOW_SEC

def recent_dodges(now, within=None):
    within = DODGE_WINDOW_SEC if within is None else within
    return sum(1 for t, _ in list(dodges) if now - t <= within)

# =====================================================================
#                               ARDUINO
# =====================================================================
ser = None
ser_lock = threading.Lock()
home_done = threading.Event()
kick_done = threading.Event()

def connect_arduino():
    global ser
    if args.no_arduino:
        print("Dry run (--no-arduino): nothing is sent to the Arduino.")
        return
    wait_until = time.perf_counter() + ARDUINO_WAIT_SEC
    ports = []
    while True:
        ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
        if ports or time.perf_counter() > wait_until:
            break
        time.sleep(0.5)
    if not ports:
        S.arduino = "NOT FOUND"
        print("WARNING: no Arduino found (/dev/ttyACM* or /dev/ttyUSB*). Running without it.")
        return
    try:
        ser = serial.Serial(ports[0], ARDUINO_BAUD, timeout=0.05, write_timeout=0.1)
        time.sleep(2)                   # the Arduino restarts when the port opens
        ser.reset_input_buffer()
        S.arduino = ports[0]
        print(f"Arduino on {ports[0]}.")
    except serial.SerialException as e:
        S.arduino = "NOT OPENED"
        ser = None
        print(f"WARNING: couldn't open the Arduino ({e}). Running without it.")

def speed_pct():
    """v48: top motor speed in behave mode, % of full (speed <pct> sets + saves it)."""
    v = calib.get("drive", {}).get("speed_pct", SPEED_PCT_DEFAULT)
    return int(v) if isinstance(v, (int, float)) else SPEED_PCT_DEFAULT

def speed_capped(command):
    """v48 (behave mode only): scale a drive command so its fastest wheel is at most speed_pct()
    of 255. All wheels scale together, so curves / orbits / slides keep their shape; commands
    already under the cap are untouched."""
    if args.mode != "behave":
        return command
    if time.perf_counter() < S.full_speed_until:      # v67: kickoff burst at 100%
        return command
    parts = command.split(",")
    try:
        nums = [int(float(x)) for x in parts[1:]]
    except ValueError:
        return command
    if not nums:
        return command
    cap = 255 * speed_pct() / 100.0
    top = max(nums)
    if top <= cap:
        return command
    k = cap / top
    return ",".join([parts[0]] + [str(int(round(n * k))) for n in nums])

def send(command, log=True):
    """The only place anything goes to the Arduino."""
    if log:
        event(f"-> {command}" + ("" if ser else "   (dry run)"), show=False)
    if command not in ("TEAM", "POWER", "SENSE"):
        S.last_cmd = command
    if command in ("KICK", "HOME"):
        S.last_kick = time.perf_counter()     # v37: refresh timer
    if command.split(",")[0] in DRIVE_ACTIONS:
        S.drive_cmd = command          # v31: the speed estimate reads this (a KICK doesn't reset it).
        command = speed_capped(command)    # v50: capped AFTER, so kick timing works as before the cap
    if ser is None:
        return True
    try:
        with ser_lock:
            ser.write((command + "\n").encode())
        return True
    except (serial.SerialException, OSError) as e:
        print(f"WARNING: write to the Arduino failed ({e}).")
        return False

def handle_line(line):
    """Sort one line from the Arduino into the shared state."""
    now = time.perf_counter()
    if line.startswith("D,"):
        parts = line.split(",")
        try:
            values = [float(p) for p in parts[1:]]
        except ValueError:
            values = []
        if len(values) == 4:
            S.dist, S.dist_time = dict(zip(SENSOR_ORDER, values)), now
            front_hist.append((now, S.dist["front"]))
            front_long.append((now, S.dist["front"]))            # v66: for the ball-stuck check
            while front_long and now - front_long[0][0] > BALL_STUCK_WINDOW_SEC:
                front_long.pop(0)
            while front_hist and now - front_hist[0][0] > CLOSING_WINDOW_SEC:
                front_hist.pop(0)
            S.d_count += 1
        else:
            S.unknown_lines += 1
            event(f"garbled sensor line: {line!r}")
        return
    if line.startswith("T,"):
        raw = line[2:].strip().upper()
        if raw != S.team_raw:
            event(f"TEAM switch: {raw} = {TEAM_NAMES.get(raw, '?')} team")
        S.team_raw = raw
        return
    if line.startswith("E,"):                  # v51: the Arduino dodged a wall: "E,LEFT" etc.
        side = line.strip()[2:].lower()
        dodges.append((now, side))
        while dodges and now - dodges[0][0] > 5.0:
            dodges.pop(0)
        event(f"ARDUINO DODGE {side} (wall within 3 in)", show=False)
        return
    if line.startswith("S,"):                  # v42: "S,PLAY,ON" / "S,DEFEND,OFF"
        parts = line.strip().upper().split(",")
        if len(parts) == 3 and parts[1] in ("PLAY", "DEFEND"):
            on = parts[2] == "ON"
            attr = "play_sw" if parts[1] == "PLAY" else "defend_sw"
            if getattr(S, attr) != on:
                event(f"{parts[1]} switch: {'ON' if on else 'OFF'}")
            setattr(S, attr, on)
        else:
            S.unknown_lines += 1
        return
    if line.startswith("P,"):
        parts = line.split(",")
        on = len(parts) > 1 and parts[1] == "ON"
        volts = None
        if len(parts) > 2:
            try:
                volts = float(parts[2])
            except ValueError:
                pass
        if on != S.power:
            event(f"MOTOR POWER {'ON' if on else 'OFF'}" + (f" ({volts:.1f} V)" if volts else ""))
            if not on:
                S.homed = False
            else:                       # v43: 12V on (or already on at start-up) -> always home the kicker
                threading.Thread(target=power_on_home, daemon=True).start()
        S.power, S.power_volts = on, volts
        return
    if line == "HOME DONE":
        S.homed = True
        home_done.set()
    elif line.startswith("HOME FAIL"):
        S.homed = False
        home_done.set()
    elif line.startswith("Steps:"):
        try:
            parts = [p.split(":")[1].split()[0] for p in line.split("|")]
            S.kicker_settings = {"steps": int(parts[0]), "pull_us": int(parts[1]), "reload_us": int(parts[2])}
        except (IndexError, ValueError):
            pass
    elif line == "KICK DONE":
        S.kick_busy = False
        kick_done.set()
    elif not (line.startswith("ERR") or line.startswith("OK") or line.startswith("Ready")):
        S.unknown_lines += 1
    event(f"[arduino] {line}", show=not line.startswith("OK"))

def arduino_reader():
    buf = b""
    while S.running:
        if ser is None:
            time.sleep(0.2)
            continue
        try:
            chunk = ser.read(256)
        except (serial.SerialException, OSError) as e:
            print(f"WARNING: lost the Arduino ({e}).")
            S.arduino = "LOST"
            return
        if not chunk:
            continue
        buf += chunk
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", errors="replace").strip()
            if line:
                handle_line(line)
        if len(buf) > 2048:
            buf = b""

def rate_counter():
    """D lines per second, worked out once a second."""
    last = S.d_count
    while S.running:
        time.sleep(1.0)
        S.d_rate = 0.5 * S.d_rate + 0.5 * (S.d_count - last)
        last = S.d_count

# =====================================================================
#                               CAMERAS
# =====================================================================
REAR_LOST_SEC = 1.5          # no rear frame this long: treat the camera as unplugged...
REAR_RETRY_SEC = 2.0         # ...and look for it again this often

def find_rear_device():
    if REAR_DEVICE != "auto":
        return REAR_DEVICE if os.path.exists(REAR_DEVICE) else None
    found = sorted(glob.glob("/dev/v4l/by-id/usb-*-video-index0"))
    return found[0] if found else None

class RearCamera:
    """USB camera read in its own thread, keeping only the newest frame (no lag). If the
    camera drops off USB (loose cable), it keeps looking and reconnects when it's back."""
    def __init__(self):
        self.cap = None
        self.frame = None
        threading.Thread(target=self._run, daemon=True).start()

    def _open(self):
        device = find_rear_device()
        if device is None:
            if S.rear_status != "NOT FOUND (looking...)":
                print("Rear camera not found (unplugged?): looking for it every 2 s.")
            S.rear_status = "NOT FOUND (looking...)"
            return False
        cap = cv2.VideoCapture(device, cv2.CAP_V4L2)
        if not cap.isOpened():
            if S.rear_status != "NOT OPENED (retrying...)":
                print("Rear camera found but can't be opened: is another copy of the program running? "
                      "(pgrep -af Final_)  Retrying every 2 s.")
            S.rear_status = "NOT OPENED (retrying...)"
            cap.release()
            return False
        for prop, value in ((cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG")),
                            (cv2.CAP_PROP_FRAME_WIDTH, REAR_RAW_W),
                            (cv2.CAP_PROP_FRAME_HEIGHT, REAR_RAW_H),
                            (cv2.CAP_PROP_FPS, REAR_FPS),
                            (cv2.CAP_PROP_BUFFERSIZE, 1)):
            cap.set(prop, value)
        self.cap = cap
        S.rear_status = "ok"
        event(f"rear camera connected: {device}")
        return True

    def _shape(self, f):
        """Rotate if needed, then CROP (never squash) to the front image's shape and size."""
        if REAR_ROTATE_180:
            f = cv2.rotate(f, cv2.ROTATE_180)
        h, w = f.shape[:2]
        if abs(w / h - IMAGE_W / IMAGE_H) > 0.01:
            if w / h > IMAGE_W / IMAGE_H:
                cw = int(round(h * IMAGE_W / IMAGE_H))
                f = f[:, (w - cw) // 2:(w - cw) // 2 + cw]
            else:
                ch = int(round(w * IMAGE_H / IMAGE_W))
                f = f[(h - ch) // 2:(h - ch) // 2 + ch, :]
        if (f.shape[1], f.shape[0]) != (IMAGE_W, IMAGE_H):
            f = cv2.resize(f, (IMAGE_W, IMAGE_H), interpolation=cv2.INTER_AREA)
        return f

    def _run(self):
        last = None
        while S.running:
            if self.cap is None:
                if not self._open():
                    time.sleep(REAR_RETRY_SEC)
                    continue
                last = time.perf_counter()
            ok, f = self.cap.read()
            now = time.perf_counter()
            if not ok:
                if now - (last or now) > REAR_LOST_SEC:      # unplugged: let go and look again
                    event("rear camera lost (no frames): looking for it again")
                    self.cap.release()
                    self.cap, self.frame, S.rear_fps = None, None, 0.0
                else:
                    time.sleep(0.01)
                continue
            if last is not None:
                S.rear_fps = 0.9 * S.rear_fps + 0.1 / max(now - last, 1e-3)
            last = now
            self.frame = self._shape(f)
        if self.cap is not None:
            self.cap.release()

def open_rear():
    if args.no_rear or not REAR_ENABLED:
        return None
    return RearCamera()

def open_front():
    from picamera2 import Picamera2
    cam = Picamera2()
    widest = max(cam.sensor_modes, key=lambda m: (m["crop_limits"][2] * m["crop_limits"][3], m["fps"]))
    cam.configure(cam.create_preview_configuration(
        main={"size": (IMAGE_W, IMAGE_H), "format": "RGB888"},          # BGR byte order in the array
        sensor={"output_size": widest["size"], "bit_depth": widest["bit_depth"]},
        queue=False))
    cam.start()
    return cam

# =====================================================================
#                               COLORS
# =====================================================================
K3, K5 = np.ones((3, 3), np.uint8), np.ones((5, 5), np.uint8)

def merge_ranges(a, b):
    """The smallest HSV range covering both a and b (hue on the circle, so red can wrap), v38."""
    def arc(r):
        lo, hi = r["lo"][0], r["hi"][0]
        return lo, (hi - lo) % 180 if lo <= hi else hi + 180 - lo
    (s1, l1), (s2, l2) = arc(a), arc(b)
    c1 = (s1, max(l1, (s2 - s1) % 180 + l2))
    c2 = (s2, max(l2, (s1 - s2) % 180 + l1))
    st, ln = min(c1, c2, key=lambda x: x[1])
    lo_h, hi_h = (0, 179) if ln >= 179 else (int(st), int((st + ln) % 180))
    return {"lo": [lo_h, min(a["lo"][1], b["lo"][1]), min(a["lo"][2], b["lo"][2])],
            "hi": [hi_h, max(a["hi"][1], b["hi"][1]), max(a["hi"][2], b["hi"][2])]}

def compute_range(pixels):
    """HSV range covering the clicked pixels (N x 3). Red hue wraps around 0/179: then lo > hi."""
    h, sat, val = (pixels[:, i].astype(float) for i in range(3))
    if np.median(sat) < GRAY_MAX_SAT:                  # gray / white: hue is noise
        lo_s, hi_s = np.percentile(sat, RANGE_PCT)
        lo_v, hi_v = np.percentile(val, RANGE_PCT)
        return {"lo": [0, int(max(0, lo_s - RANGE_MARGIN[1])), int(max(0, lo_v - RANGE_MARGIN[2]))],
                "hi": [179, int(min(255, hi_s + RANGE_MARGIN[1])), int(min(255, hi_v + RANGE_MARGIN[2]))]}
    wrap = bool((h < 30).any() and (h > 150).any())
    hh = (h + 90) % 180 if wrap else h
    lo_h, hi_h = np.percentile(hh, RANGE_PCT)
    lo_h, hi_h = max(0, lo_h - RANGE_MARGIN[0]), min(179, hi_h + RANGE_MARGIN[0])
    if wrap:
        lo_h, hi_h = (lo_h - 90) % 180, (hi_h - 90) % 180
    lo_s, hi_s = np.percentile(sat, RANGE_PCT)
    lo_v, hi_v = np.percentile(val, RANGE_PCT)
    return {"lo": [int(lo_h), int(max(0, lo_s - RANGE_MARGIN[1])), int(max(0, lo_v - RANGE_MARGIN[2]))],
            "hi": [int(hi_h), int(min(255, hi_s + RANGE_MARGIN[1])), int(min(255, hi_v + RANGE_MARGIN[2]))]}

def color_mask(hsv, rng):
    lo, hi = rng["lo"], rng["hi"]
    if lo[0] <= hi[0]:
        m = cv2.inRange(hsv, tuple(lo), tuple(hi))
    else:                                    # hue wraps around 0 (red)
        m = (cv2.inRange(hsv, (lo[0], lo[1], lo[2]), (179, hi[1], hi[2]))
             | cv2.inRange(hsv, (0, lo[1], lo[2]), (hi[0], hi[1], hi[2])))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K3)
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, K5)

def find_blobs(mask, min_area):
    """[(area, (x, y, w, h)), ...] biggest first, only blobs of at least min_area pixels."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = [(cv2.contourArea(c), cv2.boundingRect(c)) for c in contours]
    return sorted((o for o in out if o[0] >= min_area), key=lambda o: -o[0])

def saved_range(cam, target):
    """This location's saved range, else the other location's, else None."""
    colors = calib.get("colors", {})
    other = "field" if args.where == "home" else "home"
    for where in (args.where, other):
        r = colors.get(where, {}).get(cam, {}).get(target)
        if r:
            return r
    return None

class ColorTool:
    """Clicks, ranges and the false-alarm count for --mode colors."""
    def __init__(self):
        self.target = "ball"
        self.samples = {(c, t): [] for c in CAMS for t in COLOR_TARGETS}   # one array per click
        self.last_cam = {t: None for t in COLOR_TARGETS}
        self.unsaved = False
        self.counting = False
        self.count_start = 0.0
        self.frames = {c: 0 for c in CAMS}
        self.hits = {(c, t): 0 for c in CAMS for t in COLOR_TARGETS}
        self.snaps = {(c, t): 0 for c in CAMS for t in COLOR_TARGETS}

    def range(self, cam, target):
        clicks = self.samples[(cam, target)]
        return compute_range(np.vstack(clicks)) if clicks else saved_range(cam, target)

    def click(self, cam, fx, fy):
        frame = S.front_raw if cam == "front" else S.rear_raw
        if frame is None:
            return "no picture from that camera yet"
        x = int(min(max(fx, 0), 0.999) * IMAGE_W)
        y = int(min(max(fy, 0), 0.999) * IMAGE_H)
        x0, x1 = max(0, x - SAMPLE_HALF), min(IMAGE_W, x + SAMPLE_HALF + 1)
        y0, y1 = max(0, y - SAMPLE_HALF), min(IMAGE_H, y + SAMPLE_HALF + 1)
        patch = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2HSV).reshape(-1, 3)
        self.samples[(cam, self.target)].append(patch)
        self.last_cam[self.target] = cam
        self.unsaved = True
        med = tuple(int(v) for v in np.median(patch, axis=0))
        n = len(self.samples[(cam, self.target)])
        event(f"click {cam} {self.target} at ({x},{y}): HSV {med} ({n} clicks)", show=False)
        return f"{TARGET_LABEL[self.target]}, {cam}: click {n} at ({x},{y}), HSV {med}"

    def command(self, c):
        if c in COLOR_TARGETS:
            self.target = c
            return f"target: {TARGET_LABEL[c]}"
        if c == "undo":
            cam = self.last_cam[self.target]
            if cam and self.samples[(cam, self.target)]:
                self.samples[(cam, self.target)].pop()
                return f"undid the last {cam} click for {TARGET_LABEL[self.target]}"
            return "nothing to undo"
        if c == "clear":
            for cam in CAMS:
                self.samples[(cam, self.target)] = []
            return f"cleared this run's clicks for {TARGET_LABEL[self.target]} (saved range shows again)"
        if c in ("save", "save_add"):
            saved = []
            colors = calib.setdefault("colors", {}).setdefault(args.where, {})
            for (cam, t), clicks in self.samples.items():
                if clicks:
                    r = compute_range(np.vstack(clicks))
                    old = colors.get(cam, {}).get(t)
                    if c == "save_add" and old:      # v38: widen the saved range to cover the new clicks too
                        r = merge_ranges(old, r)
                    r.update(clicks=len(clicks), saved=datetime.now().isoformat(timespec="seconds"))
                    colors.setdefault(cam, {})[t] = r
                    saved.append(f"{cam} {t} {r['lo']}-{r['hi']}")
            if not saved:
                return "no new clicks to save"
            save_calibration(calib)
            self.unsaved = False
            event(f"SAVED colors ({args.where}): " + "; ".join(saved))
            return "saved: " + "; ".join(saved)
        if c == "count_start":
            self.counting, self.count_start = True, time.perf_counter()
            self.frames = {cam: 0 for cam in CAMS}
            self.hits = {k: 0 for k in self.hits}
            self.snaps = {k: 0 for k in self.snaps}
            event("false-alarm count started")
            return "false-alarm count started: keep the ball (and cards) out of view"
        if c == "count_stop":
            self.counting = False
            event("false-alarm count stopped: " + self.count_text())
            return "stopped: " + self.count_text()
        return f"unknown command {c!r}"

    def count_text(self):
        secs = time.perf_counter() - self.count_start
        parts = []
        for cam in CAMS:
            if self.frames[cam]:
                hits = ", ".join(f"{t} {self.hits[(cam, t)]}" for t in COLOR_TARGETS
                                 if self.range(cam, t) is not None)
                parts.append(f"{cam} {self.frames[cam]} frames: {hits or 'no colors set'}")
        return f"{secs:.0f} s | " + " | ".join(parts)

    def lines(self):
        out = [f"COLORS ({args.where}): target {TARGET_LABEL[self.target]}"
               + ("   UNSAVED clicks" if self.unsaved else "")]
        for cam in CAMS:
            n = len(self.samples[(cam, self.target)])
            r = self.range(cam, self.target)
            src = f"{n} clicks" if n else ("saved range" if r else "no range yet")
            out.append(f"  {cam}: {src}" + (f", H/S/V {r['lo']} to {r['hi']}" if r else ""))
        if self.counting:
            out.append("False-alarm count: " + self.count_text())
        return out

tool = ColorTool() if args.mode == "colors" else None

def expected_ball_width(bottom):
    """Front camera: how wide a ball whose bottom is at this row should be, from the 2.1 rows
    (bottom row -> gap) and the width model (gap -> width). None if the row is outside the
    measured rows or there's no table yet."""
    rows = sorted((r["bottom"], r["gap"]) for r in table_rows("ball_front")
                  if not r.get("touching") and r.get("angle_set", 0) == 0)
    model = width_model()
    if len(rows) < 2 or model is None:
        return None
    xs, ys = [r[0] for r in rows], [r[1] for r in rows]
    if bottom > xs[-1]:            # closer than the nearest row: carry on the last slope
        gap = ys[-1] + (bottom - xs[-1]) * (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
    elif bottom < xs[0]:           # farther than the farthest row
        gap = ys[0] + (bottom - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0])
    else:
        gap = float(np.interp(bottom, xs, ys))
    k, c = model
    return k / (min(max(gap, 8.0), 200.0) + c)

def ball_blobs(mask, cam):
    """([(area, box), ...] that pass the ball checks, biggest first; [(box, reason), ...] that don't)."""
    keep, reject = [], []
    fallback = []                     # v58: any red blob in the bottom half of the picture
    low_row = max(IMAGE_H // 2, HORIZON_ROW[cam])
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        area = cv2.contourArea(c)
        if area < MIN_AREA["ball"]:
            continue
        x, y, w, h = cv2.boundingRect(c)
        box = (x, y, w, h)
        if y + h / 2 >= low_row:
            fb = (x, y, w, min(IMAGE_H, y + int(w / BALL_NATURAL_ASPECT)) - y) \
                if w > BALL_HALF_LIT_ASPECT * BALL_NATURAL_ASPECT * h else box
            fallback.append((area, fb))
        if y + h >= IMAGE_H - EDGE_PX:                      # cut off at the bottom: close, so wide
            if w < BALL_TOUCH_MIN_W[cam]:
                reject.append((box, "too small for this close"))
                continue
        else:
            # v57/v64: only the lit top half shows -> the ball's real bottom is a full diameter down.
            # v64: the picture is stretched sideways (a whole ball is 1.33x wider than tall), so only
            # blobs much flatter than that are half balls, and a diameter is width / 1.33 tall.
            half = w > BALL_HALF_LIT_ASPECT * BALL_NATURAL_ASPECT * h
            yb = min(IMAGE_H, y + int(w / BALL_NATURAL_ASPECT)) if half else y + h
            if yb < HORIZON_ROW[cam] + BALL_BELOW_HORIZON_PX:
                reject.append((box, "above floor"))
                continue
            perim = cv2.arcLength(c, True)
            circ = 4 * np.pi * area / (perim * perim) if perim else 0
            fill = area / float(w * h)
            # v57: under the overhead light the bottom of a far ball is in its own shadow, so only the
            # lit top half shows: a half-disc is twice as wide as tall. Allow wide-and-flat, not tall.
            too_flat = (w / h > BALL_WIDE_MAX_ASPECT * BALL_NATURAL_ASPECT) if w >= h \
                else (h / w > BALL_FREE_MAX_ASPECT)
            if too_flat or circ < BALL_MIN_CIRC:
                reject.append((box, "not round"))
                continue
            if fill > BALL_MAX_FILL:
                reject.append((box, "square"))
                continue
            if cam == "front":
                exp = expected_ball_width(yb)
                if exp and not BALL_SIZE_RATIO[0] <= w / exp <= BALL_SIZE_RATIO[1]:
                    reject.append((box, f"wrong size ({w / exp:.2f}x)"))
                    continue
            if half:                               # report the whole ball (round), not just its top
                box = (x, y, w, yb - y)
        keep.append((area, box))
    if not keep and fallback and BALL_RED_FALLBACK and cam == "front":   # v59: front only
        # v58: nothing passed the shape checks, but there's red in the bottom half of the picture:
        # there's hardly any other red on the field, so take the biggest one as the ball
        keep = [max(fallback, key=lambda k: k[0])]
    keep.sort(key=lambda k: -k[0])
    return keep, reject

def detect(hsv, cam, targets):
    """{target: (mask, blobs)} for every target with a range."""
    out = {}
    for t in targets:
        rng = tool.range(cam, t) if tool else saved_range(cam, t)
        if rng is not None:
            m = color_mask(hsv, rng)
            if t == "goalbox":
                m[:HORIZON_ROW[cam] + GOALBOX_BELOW_PX] = 0      # floor only
            if t == "ball":
                keep, reject = ball_blobs(m, cam)
                out[t] = (m, keep, reject)
            elif t == "goalbox":
                keep, reject = goalbox_blobs(hsv, m)
                out[t] = (m, keep, reject)
            else:
                out[t] = (m, find_blobs(m, MIN_AREA[t]), [])
    return out

def draw_detections(img, results, tint=None):
    lines = []
    for t, (m, bl, rejected) in results.items():
        if t == tint:
            sel = m > 0
            img[sel] = (0.45 * img[sel] + 0.55 * np.array(TARGET_BGR[t])).astype(np.uint8)
        for (x, y, w, h), why in rejected[:6]:
            cv2.rectangle(img, (x, y), (x + w, y + h), (150, 150, 150), 1)
            cv2.putText(img, why, (x, max(12, y - 3)), FONT, 0.4, (200, 200, 200), 1, cv2.LINE_AA)
        for _, (x, y, w, h) in bl[:6]:
            cv2.rectangle(img, (x, y), (x + w, y + h), TARGET_BGR[t], 2)
        lines.append(f"{TARGET_LABEL[t]}: {len(bl)}" + (f" (biggest {int(bl[0][0])} px)" if bl else ""))
    return lines

def draw_footer(img, lines):
    """Small text block at the bottom left."""
    for i, t in enumerate(reversed(lines)):
        y = IMAGE_H - 8 - 18 * i
        cv2.putText(img, t, (6, y), FONT, 0.45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(img, t, (6, y), FONT, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

# =====================================================================
#                            MEASUREMENT
# =====================================================================
FOCAL_PX = (IMAGE_W / 2) / np.tan(np.radians(FRONT_HFOV_DEG) / 2)

def front_ball_range():
    """v65: the saved front ball color, opened up on the BRIGHT side: no brightness ceiling and a
    saturation floor of at most FRONT_BALL_MAX_S_LO. Under the overhead light the top of the ball is
    brightness ~245 with saturation ~130, and the saved range (brightness <= 223, sat >= 110) cut
    the whole lit half off. Floor, mat and white PVC have saturation under ~60, so they stay out."""
    rng = saved_range("front", "ball")
    if rng is None:
        return None
    lo, hi = list(rng["lo"]), list(rng["hi"])
    lo[1] = min(lo[1], FRONT_BALL_MAX_S_LO)
    hi[1], hi[2] = 255, 255
    return {"lo": lo, "hi": hi}

def front_ball(hsv):
    """The front camera's ball: biggest round-ish red blob, as a dict of what we measure, or None."""
    rng = front_ball_range()
    if rng is None:
        return None
    m = color_mask(hsv, rng)
    for area, (x, y, w, h) in ball_blobs(m, "front")[0]:
        touching = y + h >= IMAGE_H - EDGE_PX
        x0, y0, x1, y1 = KICK_WINDOW
        return {"bottom": y + h, "top": y, "cx": x + w / 2, "w": w, "h": h, "area": int(area),
                "touching": touching, "box": (x, y, w, h),
                "angle": float(np.degrees(np.arctan((IMAGE_W / 2 - (x + w / 2)) / FOCAL_PX))),
                "window_red": int(cv2.countNonZero(m[y0:y1, x0:x1]))}
    return None

def table_rows(name):
    """This location's rows, else the other location's (the ball-width table is camera optics,
    so the home rows hold on the field until field rows exist)."""
    tables = calib.get("tables", {})
    other = "field" if args.where == "home" else "home"
    return tables.get(args.where, {}).get(name) or tables.get(other, {}).get(name, [])

def width_model():
    """(K, c) with gap + c = K / width, least squares on the straight-ahead 2.1 rows at least
    FIT_MIN_GAP away. None with fewer than 2 such rows."""
    pts = [(r["w"], r["gap"]) for r in table_rows("ball_front")
           if r.get("angle_set", 0) == 0 and r["gap"] >= FIT_MIN_GAP and r["w"] > 0]
    if len(pts) < 2:
        return None
    x = np.array([1.0 / w for w, _ in pts])
    y = np.array([g for _, g in pts])
    (k, c), *_ = np.linalg.lstsq(np.vstack([x, -np.ones_like(x)]).T, y, rcond=None)
    return float(k), float(c)

def sensor_offset():
    """Front sensor reading minus the true gap, from the 2.1 rows where the sensor saw the ball."""
    d = [r["front_sensor"] - r["gap"] for r in table_rows("ball_front")
         if r.get("front_sensor") is not None and r["front_sensor"] < 60]
    return float(np.median(d)) if d else 0.0

def full_width(ball):
    return not ball["touching"] or ball["h"] >= FULL_BALL_RATIO * ball["w"]

def gap_from_table(ball, front=None):
    """(gap in inches, how) or (None, why). Sensor when close and straight ahead, else width."""
    if (front is not None and front <= SENSOR_TRUST_IN and abs(ball.get("angle", 0)) <= SENSOR_TRUST_DEG):
        return max(0.0, front - sensor_offset()), "sensor"
    model = width_model()
    if model is None:
        return None, "needs 2+ rows at 10 in or more"
    if not full_width(ball):
        return None, "ball cut off (under ~10 in) and the sensor doesn't see it"
    k, c = model
    # Off to the side a ball looks wider than straight ahead; cos(angle) matched the 30 and
    # 19 deg spot checks best (2026-11-17)
    w = ball["w"] * np.cos(np.radians(ball.get("angle", 0.0)))
    return max(0.0, k / w - c), "width"

def kick_saved(key, default):
    v = calib.get("kicker", {}).get(key, {})
    return v.get(args.where, default) if isinstance(v, dict) else default

def kick_top_min():
    """v29: the row the ball's top is at when the striker HITS it (kicktop <row>), default KICK_HIT_ROW."""
    return kick_saved("hit_row", KICK_HIT_ROW)

def kick_lead():
    """v29: seconds from deciding to kick to the striker hitting (kicklead <ms>), default KICK_LEAD_SEC."""
    return kick_saved("lead_ms", KICK_LEAD_SEC * 1000) / 1000.0

def predicted_top(ball):
    """Where the ball's top row will be when the striker gets there, at the current closing speed."""
    return ball["top"] + max(0.0, min(live.get("top_rate", 0.0), TOP_RATE_MAX)) * kick_lead()

def forward_speed_in():
    """Inches/s the robot is being driven forward right now (from the last drive command), v30.
    Mat: 255 -> 18 in/s, 200 -> 14 in/s."""
    cmd = (S.drive_cmd or "").split(",")
    if cmd[0] != "FORWARD":
        return 0.0
    try:
        speeds = [float(x) for x in cmd[1:]] or [255.0]
    except ValueError:
        return 0.0
    sp = sum(speeds) / len(speeds)
    return max(0.0, 0.0727 * sp - 0.55) if sp >= 100 else 0.0

def measured_closing_in(src):
    """Inches/s the ball is actually getting closer, from the front sensor (src "sensor") or the
    camera gap history; None if not enough history (v31: a short run-up kicked far too early
    because the speed came from the drive command, not the real speed)."""
    hist = front_hist if src == "sensor" else _cgap_hist
    if len(hist) < 2 or hist[-1][0] - hist[0][0] < CLOSING_MIN_SEC:
        return None
    (t0, g0), (t1, g1) = hist[0], hist[-1]
    return max(0.0, (g0 - g1) / (t1 - t0))

def closing_speed(src):
    v_cmd = forward_speed_in()
    v_meas = measured_closing_in(src)
    return v_cmd if v_meas is None else min(v_cmd, v_meas)

def camera_gap(ball):
    """Gap (in) from the ball's top row with the bottom edge touching: two field points, top row 288
    at 8 in and the kicktop row at 0, on a 1/distance curve from the level line (v30)."""
    h, hit = HORIZON_ROW["front"], kick_top_min()
    a, b = KICK_ROW_8IN - h, hit - h
    if b <= a or ball["top"] <= h:
        return None
    c = a * 8.0 / (b - a)
    return max(0.0, b * c / (ball["top"] - h) - c)

def kick_gap(ball, front, window_red):
    """(gap in inches, source) for the kick decision: the front sensor when it sees the ball (it lags
    the least), else the camera (v29 field log: the camera was 5-12 in behind at the kick)."""
    if front is not None and window_red >= KICK_RED_MIN_PIXELS and front <= SENSOR_TRUST_IN and \
            (ball is None or abs(ball.get("angle", 0)) <= SENSOR_TRUST_DEG):
        g = front - sensor_offset()
        if S.dist_time is not None:          # v32: the reading is up to ~0.12 s old (8 Hz): move it on
            age = min(time.perf_counter() - S.dist_time, SENSOR_MAX_AGE_SEC)
            g -= closing_speed("sensor") * age
        return max(0.0, g), "sensor"
    if ball and ball["touching"] and KICK_CX_RANGE[0] <= ball["cx"] <= KICK_CX_RANGE[1]:
        g = camera_gap(ball)
        if g is not None:
            return g, "camera"
    return None, ""

def at_kicker(ball, front, window_red):
    """(True/False, which rule). Kicks when the gap is down to (forward speed x kicklead), so the
    striker gets there with the ball; standing still it needs the gap under KICK_STILL_GAP_IN."""
    gap, src = kick_gap(ball, front, window_red)
    if gap is None:
        return False, ""
    need = max(KICK_STILL_GAP_IN, closing_speed(src) * kick_lead())
    return (gap <= need), src

def print_model():
    model = width_model()
    if model is None:
        print("  width model: needs 2+ straight-ahead rows at 10 in or more")
        return
    k, c = model
    print(f"  width model: gap = {k:.0f} / width - {c:.1f}   (sensor reads {sensor_offset():+.1f} in vs the gap)")
    for r in sorted(table_rows("ball_front"), key=lambda r: r["gap"]):
        if r.get("angle_set", 0) != 0:
            continue
        est = k / r["w"] - c
        used = "" if r["gap"] >= FIT_MIN_GAP else "   (closer than the fit: cut off)"
        print(f"    gap {r['gap']:5.1f}: width {r['w']:5.0f} -> {est:5.1f} in{used}")

def kick_window_red(hsv):
    rng = front_ball_range()
    if rng is None:
        return 0
    x0, y0, x1, y1 = KICK_WINDOW
    return int(cv2.countNonZero(color_mask(hsv[y0:y1, x0:x1], rng)))

class Recorder:
    """Collects front-ball measurements for MEASURE_SEC while a typed spot is being recorded."""
    def __init__(self):
        self.until = 0.0
        self.samples = []
        self.done = threading.Event()

    def start(self):
        self.samples, self.until = [], time.perf_counter() + MEASURE_SEC
        self.done.clear()

    def add(self, now, ball, window_red):
        if now < self.until:
            d = S.dist or {}
            self.samples.append((ball, window_red, d.get("front")))
        elif self.until and not self.done.is_set():
            self.done.set()

recorder = Recorder() if args.mode in ("measure", "kickauto", "behave") else None
live = {"ball": None, "window_red": 0, "top_rate": 0.0}   # newest front reading, for the overlay and checks
_top_hist = []                                   # (time, ball top row) while the ball touches the bottom edge
_cgap_hist = []                                  # (time, camera gap in) for the measured closing speed (v31)

def update_top_rate(now, ball):
    """How fast the ball's top row is moving down the picture (px/s, + = coming closer), v29."""
    if not ball or not ball["touching"]:
        _top_hist.clear()
        _cgap_hist.clear()
        live["top_rate"] = 0.0
        return
    g = camera_gap(ball)
    if g is not None:
        _cgap_hist.append((now, g))
        while _cgap_hist and now - _cgap_hist[0][0] > CLOSING_WINDOW_SEC:
            _cgap_hist.pop(0)
    _top_hist.append((now, ball["top"]))
    while _top_hist and now - _top_hist[0][0] > TOP_RATE_WINDOW_SEC:
        _top_hist.pop(0)
    t0, y0 = _top_hist[0]
    live["top_rate"] = (ball["top"] - y0) / (now - t0) if now - t0 >= 0.08 else 0.0

class KickAuto:
    """--mode kickauto: kick the moment the ball is AT KICKER. Runs in the camera thread so the
    trigger reacts on the very frame it happens."""
    def __init__(self):
        self.armed = self.driving = False
        self.t0 = self.deadline = self.last_seen = 0.0

    def arm(self):
        self.t0 = time.perf_counter()
        self.armed, self.driving = True, False

    def go(self, speed):
        now = time.perf_counter()
        self.t0, self.deadline, self.last_seen = now, now + GO_MAX_SEC, now
        self.armed, self.driving = True, True
        event(f"GO: FORWARD,{speed} until the ball is at the kicker")
        send(f"FORWARD,{speed}")

    def disarm(self, why):
        if self.driving:
            send("STOP")
        self.armed = self.driving = False
        event(why)

    def update(self, now):
        if not self.armed:
            return
        b = live["ball"]
        front = (S.dist or {}).get("front")
        if b:
            self.last_seen = now
        yes, rule = at_kicker(b, front, live["window_red"])
        if yes:
            ready = ser is None or (S.homed and not S.kick_busy)
            if ready:
                kick_done.clear()
                S.kick_busy = ser is not None
                send("KICK", log=False)
            gap = gap_from_table(b, front)[0] if b else None
            self.disarm(f"{'AUTO KICK' if ready else 'AT KICKER but the kicker is not ready: NO kick'} "
                        f"({rule}) {now - self.t0:.2f} s after start; front sensor {front}, "
                        f"red in window {live['window_red']} px"
                        + (f", ball top row {b['top']}, center x {b['cx']:.0f}" if b else "")
                        + (f", gap est {gap:.1f} in" if gap is not None else ""))
        elif self.driving and now > self.deadline:
            self.disarm(f"GO stopped: no kick within {GO_MAX_SEC:g} s")
        elif self.driving and now - self.last_seen > GO_BALL_LOST_SEC:
            self.disarm(f"GO stopped: ball out of sight for {GO_BALL_LOST_SEC:g} s")

kickauto = KickAuto() if args.mode == "kickauto" else None

class CameraGyro:
    """How far the robot turned, from how far the front picture slides sideways between frames
    (phase correlation). Only while a drive move runs, plus GYRO_COAST_SEC after it."""
    def __init__(self):
        self.active = False
        self.until = 0.0
        self.yaw = 0.0            # degrees, + = counter-clockwise (left)
        self.prev = None
        self.frames = self.skipped = 0
        self.window = None
        self.done = threading.Event()

    def start(self):
        self.yaw, self.prev, self.frames, self.skipped = 0.0, None, 0, 0
        self.until = float("inf")
        self.done.clear()
        self.active = True

    def stop_after(self, sec):
        self.until = time.perf_counter() + sec

    def update(self, frame, now):
        if not self.active:
            return
        if now > self.until:
            self.active = False
            self.done.set()
            return
        scale = GYRO_WIDTH / IMAGE_W
        h = int(round(GYRO_WIDTH * IMAGE_H / IMAGE_W))
        g = cv2.cvtColor(cv2.resize(frame, (GYRO_WIDTH, h), interpolation=cv2.INTER_AREA),
                         cv2.COLOR_BGR2GRAY).astype(np.float32)
        top = int(h * GYRO_TOP_FRAC)
        g = g[:top].copy()
        b = live.get("ball") if "live" in globals() else None
        if b:                                  # blank the ball: it can stay put while the robot turns
            x, y, w, bh = b["box"]
            x0, x1 = int(x * scale), int((x + w) * scale) + 1
            y0, y1 = int(y * scale), min(top, int((y + bh) * scale) + 1)
            if y0 < top:
                g[y0:y1, x0:x1] = float(g.mean())
        if self.window is None:
            self.window = cv2.createHanningWindow((GYRO_WIDTH, top), cv2.CV_32F)
        if self.prev is not None:
            (dx, _dy), resp = cv2.phaseCorrelate(self.prev, g, self.window)
            if resp >= GYRO_MIN_RESPONSE:
                # Turning left (CCW) slides the picture right (dx > 0)
                d = float(np.degrees(np.arctan(dx * (IMAGE_W / GYRO_WIDTH) / FOCAL_PX)))
                r = globals().get("runner")
                if r is not None and (r.last_cmd or "").startswith(("STRAFER,", "STRAFEL,")):
                    d *= ORBIT_GYRO_SCALE          # orbiting under-reads (v10 check); v16: applied here
                self.yaw += d
                self.frames += 1
            else:
                self.skipped += 1
        self.prev = g

gyro = CameraGyro() if args.mode in ("drive", "behave") else None

# =====================================================================
#                               GOALS
# =====================================================================
def find_cards(hsv, cam):
    """{(color, level): card} with the biggest card of each color at each level ("top"/"bottom")."""
    best = {}
    for color in ("green", "purple"):
        rng = saved_range(cam, color)
        if rng is None:
            continue
        for area, (x, y, w, h) in find_blobs(color_mask(hsv, rng), MIN_AREA[color]):
            if max(w / h, h / w) > CARD_MAX_ASPECT or area / float(w * h) < CARD_MIN_FILL:
                continue
            cy = y + h / 2
            level = "top" if cy < HORIZON_ROW[cam] else "bottom"
            if (color, level) not in best:                     # blobs come biggest first
                best[(color, level)] = {"color": color, "level": level, "cx": x + w / 2, "cy": cy,
                                        "w": w, "h": h, "area": int(area), "box": (x, y, w, h)}
    return best

def near_ball(box, ball, pad=None):
    if not ball:
        return False
    pad = BALL_JOIN_PX if pad is None else pad
    x, y, w, h = box
    bx, by, bw, bh = ball["box"]
    return x < bx + bw + pad and bx - pad < x + w and y < by + bh + pad and by - pad < y + h

def goalbox_blobs(hsv, mask, ball=None):
    """Goal box candidates with dark mat just below them (or cut off by the bottom edge):
    ([(area, box), ...], [(box, reason), ...]). Columns under the ball don't count in the mat
    check (v16: a ball sitting on the gray box made the band below look bright)."""
    keep, reject = [], []
    for area, (x, y, w, h) in find_blobs(mask, MIN_AREA["goalbox"]):
        if not near_ball((x, y, w, h), ball):      # v33: a pipe bend / post foot isn't a goal box:
            if w < GOALBOX_MIN_W:                  # the box is a wide, solid patch of floor
                reject.append(((x, y, w, h), "too narrow"))
                continue
            if area / float(w * h) < GOALBOX_MIN_FILL:
                reject.append(((x, y, w, h), "not solid"))
                continue
        y0, y1 = y + h + GOALBOX_MAT_BAND[0], y + h + GOALBOX_MAT_BAND[1]
        if y0 < IMAGE_H:
            xa, xb = x + w // 5, x + w - w // 5
            band = hsv[y0:min(y1, IMAGE_H), xa:xb, 2]
            if ball and band.size:
                bx, by, bw, bh = ball["box"]
                if y0 < by + bh + BALL_JOIN_PX and by - BALL_JOIN_PX < y1:     # band crosses the ball's rows
                    cols = np.arange(xa, xb)
                    band = band[:, (cols < bx - BALL_JOIN_PX) | (cols > bx + bw + BALL_JOIN_PX)]
            if band.size and float(np.median(band)) > GOALBOX_MAT_MAX_V:
                reject.append(((x, y, w, h), "no mat below"))
                continue
        keep.append((area, (x, y, w, h)))
    return keep, reject

def find_goal_box(hsv, cam, ball=None):
    """v63: switched off (GOAL_BOX_ON = False) - the robot no longer uses the gray goal box for anything:
    no commit, no naming a goal from a post / single card next to the box, no box-only sightings."""
    if not GOAL_BOX_ON:
        return None
    return _find_goal_box(hsv, cam, ball)

def _find_goal_box(hsv, cam, ball=None):
    """The goal box. With the ball on it (front camera), the gray pieces next to the ball are
    joined into one box, since the ball hides the middle (v16)."""
    rng = saved_range(cam, "goalbox")
    if rng is None:
        return None
    m = color_mask(hsv, rng)
    m[:HORIZON_ROW[cam] + GOALBOX_BELOW_PX] = 0          # floor only: walls / pipes are above
    if ball:                                             # the ball is never gray box
        bx, by, bw, bh = ball["box"]
        m[by:by + bh, bx:bx + bw] = 0
    blobs = goalbox_blobs(hsv, m, ball)[0]
    if not blobs:
        return None
    area, (x, y, w, h) = blobs[0]
    x0, y0, x1, y1 = x, y, x + w, y + h
    joined = False
    if near_ball((x, y, w, h), ball):
        for a2, b2 in blobs[1:]:
            if near_ball(b2, ball):
                area += a2
                x0, y0 = min(x0, b2[0]), min(y0, b2[1])
                x1, y1 = max(x1, b2[0] + b2[2]), max(y1, b2[1] + b2[3])
                joined = True
    return {"x0": x0, "x1": x1, "top": y0, "bottom": y1, "cx": (x0 + x1) / 2, "area": int(area),
            "box": (x0, y0, x1 - x0, y1 - y0), "joined": joined}

_ratio_cache = {}

def pair_ratio(cam, level):
    """Typical (pair spacing / card width) for this camera and level, from the goal rows (v36)."""
    if (cam, level) not in _ratio_cache:
        rs = []
        for r in table_rows(f"goal_{cam}"):
            c = r.get("cards", {})
            g, p = c.get(f"green_{level}"), c.get(f"purple_{level}")
            if g and p and g.get("w") and p.get("w"):
                rs.append(abs(g["cx"] - p["cx"]) / ((g["w"] + p["w"]) / 2))
        _ratio_cache[(cam, level)] = float(np.median(rs)) if rs else None
    return _ratio_cache[(cam, level)]

def pair_ok(g, p, cam, level):
    """A green+purple pair that could be one goal's two posts (v35/v36): apart, similar size,
    level with each other, and spaced like a real goal for their size."""
    sp = abs(g["cx"] - p["cx"])
    if sp < PAIR_MIN_SPACING_CARDS * max(g["w"], p["w"]):
        return False        # v35: one card read as both colors
    if max(g["w"], p["w"]) > PAIR_MAX_SIZE_RATIO * min(g["w"], p["w"]) or \
            max(g["h"], p["h"]) > PAIR_MAX_SIZE_RATIO * min(g["h"], p["h"]):
        return False        # very different sizes = not the same distance
    if abs(g["cy"] - p["cy"]) > PAIR_MAX_TILT * sp:
        return False        # not level with each other
    want = pair_ratio(cam, level) if cam else None
    if want:
        r = sp / ((g["w"] + p["w"]) / 2)
        if not PAIR_RATIO_RANGE[0] * want <= r <= PAIR_RATIO_RANGE[1] * want:
            return False    # spacing doesn't fit the card size (clutter far apart / close together)
    return True

def goal_reading(cards, cam=None):
    """What the cards say: a same-level pair (spacing, middle, which color is on the left) or one
    post with its top and bottom card (vertical spacing). None if neither."""
    for level in ("top", "bottom"):
        g, p = cards.get(("green", level)), cards.get(("purple", level))
        if g and p and not pair_ok(g, p, cam, level):
            continue
        if g and p:
            return {"kind": f"{level} pair", "spacing": abs(g["cx"] - p["cx"]),
                    "mid_x": (g["cx"] + p["cx"]) / 2, "left": "green" if g["cx"] < p["cx"] else "purple"}
    for color in ("green", "purple"):
        t, b = cards.get((color, "top")), cards.get((color, "bottom"))
        if t and b and b["cy"] - t["cy"] >= POST_MIN_SPACING_CARDS * max(t["h"], b["h"]):
            return {"kind": f"{color} post", "vspacing": b["cy"] - t["cy"], "mid_x": (t["cx"] + b["cx"]) / 2}
    return None

def team_now():
    return TEAM_NAMES.get(S.team_raw, "orange") if S.team_raw else "orange"

def which_goal(left_color):
    """'theirs' / 'ours' / None from the color on the LEFT of a goal (seen from the field side),
    using the layout recorded in step 0.5 for the current team."""
    layout = calib.get("notes", {}).get("layout", {}).get(team_now())
    if not layout or not left_color:
        return None
    if left_color == layout.get("theirs_left"):
        return "theirs"
    if left_color == layout.get("ours_left"):
        return "ours"
    return None

def draw_goal(img, cards, box, cam):
    if box:
        x, y, w, h = box["box"]
        cv2.rectangle(img, (x, y), (x + w, y + h), TARGET_BGR["goalbox"], 2)
        cv2.putText(img, "goal box", (x + 4, y + 16), FONT, 0.5, TARGET_BGR["goalbox"], 1, cv2.LINE_AA)
    cv2.line(img, (0, HORIZON_ROW[cam]), (IMAGE_W, HORIZON_ROW[cam]), (90, 90, 90), 1)
    for (color, level), c in cards.items():
        x, y, w, h = c["box"]
        cv2.rectangle(img, (x, y), (x + w, y + h), TARGET_BGR[color], 2)
        cv2.putText(img, f"{color[0].upper()}-{'T' if level == 'top' else 'B'}", (x, y - 4), FONT, 0.5,
                    TARGET_BGR[color], 1, cv2.LINE_AA)
    g = goal_reading(cards, cam)
    if g:
        who = which_goal(g.get("left")) if "left" in g else None
        text = (f"{g['kind']}: spacing {g['spacing']:.0f} px, {g['left']} on the left"
                + (f" = {who.upper()} goal" if who else "")) if "spacing" in g else \
            f"{g['kind']}: top-bottom {g['vspacing']:.0f} px"
        draw_footer(img, [text])

goal_live = {"front": ({}, None), "rear": ({}, None)}   # newest (cards, goal box) per camera

# =====================================================================
#                             BEHAVIORS
# =====================================================================
REAR_FOCAL_PX = (IMAGE_W / 2) / np.tan(np.radians(REAR_HFOV_DEG) / 2)

def wrap_deg(a):
    return (a + 180.0) % 360.0 - 180.0

def rear_ball(hsv):
    """Biggest red blob in the rear picture -> {"cx", "w", "bearing"} (bearing in robot terms,
    + = left: a ball on the LEFT of the rear picture is behind the robot's RIGHT side)."""
    rng = saved_range("rear", "ball")
    if rng is None:
        return None
    for area, (x, y, w, h) in ball_blobs(color_mask(hsv, rng), "rear")[0]:
        cx = x + w / 2
        a = float(np.degrees(np.arctan((IMAGE_W / 2 - cx) / REAR_FOCAL_PX)))
        return {"cx": cx, "w": w, "bearing": wrap_deg(180.0 + a)}
    return None

class Memory:
    """Where the ball was, as a heading in the camera-gyro frame (no field position)."""
    def __init__(self):
        self.ball_heading = None
        self.ball_time = -1e9
        self.ball_src = ""
        self.front_seen = -1e9
        self.rear = None
        self.rear_frame_id = None

    def update(self, now, rear_frame):
        b = live["ball"]
        if b:
            self.ball_heading, self.ball_time, self.ball_src = gyro.yaw + b["angle"], now, "front"
            self.front_seen = now
        if rear_frame is not None and id(rear_frame) != self.rear_frame_id:
            self.rear_frame_id = id(rear_frame)
            self.rear = rear_ball(cv2.cvtColor(rear_frame, cv2.COLOR_BGR2HSV))
            if self.rear and not b:
                self.ball_heading, self.ball_time, self.ball_src = gyro.yaw + self.rear["bearing"], now, "rear"

    def ball_bearing(self, now):
        """Which way the ball is from where the robot points now (deg, + = left), or None."""
        if self.ball_heading is None or now - self.ball_time > BALL_MEMORY_SEC:
            return None
        return wrap_deg(self.ball_heading - gyro.yaw)

mem = Memory() if args.mode == "behave" else None

def turn_cmd(direction, speed):
    return f"{'TURNCCW' if direction > 0 else 'TURNCW'},{speed}"

class Behavior:
    name = "?"
    def __init__(self, arg, now):
        self.arg, self.t0, self.yaw0 = arg, now, gyro.yaw
        self.state = ""

    def timed_out(self, now):
        return now - self.t0 > BEHAVE_TIMEOUT_SEC[self.name]

class Turn(Behavior):
    """Turn in place by arg deg (+ = left) using the camera turn measurement. For checking the
    measurement and the goal memory with the robot's own turns."""
    name = "turn"
    def __init__(self, arg, now):
        super().__init__(arg, now)
        self.target = float(arg) if arg else 90.0

    def step(self, now):
        turned = gyro.yaw - self.yaw0
        left = self.target - turned
        if abs(left) <= TURN_STOP_LEAD_DEG:
            return "STOP", f"DONE: turned {turned:+.0f} deg (asked {self.target:+.0f}) in {now - self.t0:.1f} s"
        self.state = f"turning, {turned:+.0f} of {self.target:+.0f}"
        return turn_cmd(1 if left > 0 else -1, TURN_TEST_SPEED if abs(left) > 30 else 150), None

class Search(Behavior):
    """Turn to the ball (toward where either camera last saw it) and center it in the front view."""
    name = "search"
    def __init__(self, arg, now):
        super().__init__(arg, now)
        self.dir, self.dir_until = 0, 0.0
        self.settle_until = None      # stopped near center, waiting for the coast to end
        self.nudges = 0

    def step(self, now):
        b = live["ball"]
        if self.settle_until is not None:
            if now < self.settle_until:
                self.state = "settling"
                return "STOP", None
            self.settle_until = None
            if b and abs(b["angle"]) <= CENTER_DEG:
                return "STOP", (f"DONE: ball centered ({b['angle']:+.0f} deg) after {now - self.t0:.1f} s, "
                                f"turned {gyro.yaw - self.yaw0:+.0f} deg, {self.nudges} nudges")
            if self.nudges >= SEARCH_MAX_NUDGES and b:
                return "STOP", f"DONE (not quite centered: {b['angle']:+.0f} deg) after {now - self.t0:.1f} s"
            self.nudges += 1
        if b:
            angle = b["angle"]
            if self.nudges:                       # after a stop: small slow nudges
                if abs(angle) <= CENTER_DEG / 2:
                    self.settle_until = now + SEARCH_SETTLE_SEC
                    return "STOP", None
                self.state = f"nudging ({angle:+.0f} deg)"
                return turn_cmd(1 if angle > 0 else -1, SEARCH_NUDGE_SPEED), None
            if abs(angle) <= SEARCH_STOP_LEAD_DEG:
                self.settle_until = now + SEARCH_SETTLE_SEC
                return "STOP", None
            self.state = f"centering ({angle:+.0f} deg)"
            speed = SEARCH_SPEED if abs(angle) > SEARCH_SLOW_DEG else SEARCH_SLOW_SPEED
            return turn_cmd(1 if angle > 0 else -1, speed), None
        if abs(gyro.yaw - self.yaw0) > SEARCH_MAX_TURN_DEG:
            return "STOP", f"GAVE UP: no ball after {SEARCH_MAX_TURN_DEG} deg of turning"
        bearing = mem.ball_bearing(now)
        want = (1 if bearing > 0 else -1) if bearing is not None else (self.dir or 1)
        if self.dir == 0 or (want != self.dir and now >= self.dir_until
                              and (bearing is None or abs(bearing) <= SEARCH_FLIP_MAX_DEG)):
            self.dir, self.dir_until = want, now + SEARCH_COMMIT_SEC
        self.state = (f"turning {'left' if self.dir > 0 else 'right'} toward the ball ({mem.ball_src}, "
                      f"{bearing:+.0f} deg)" if bearing is not None else
                      f"turning {'left' if self.dir > 0 else 'right'}, no idea where it is")
        return turn_cmd(self.dir, SEARCH_SPEED), None

class Approach(Behavior):
    """Curve onto the ball; stop (or kick) the moment it's at the kicker."""
    name = "approach"
    def step(self, now):
        b = live["ball"]
        front = (S.dist or {}).get("front")
        yes, rule = at_kicker(b, front, live["window_red"])
        if yes:
            kicked = ""
            if self.arg == "kick":
                if ser is None or (S.homed and not S.kick_busy):
                    kick_done.clear()
                    S.kick_busy = ser is not None
                    send("KICK", log=False)
                    kicked = ", KICKED"
                else:
                    kicked = ", kicker not ready: no kick"
            return "STOP", f"DONE: at the kicker ({rule}) after {now - self.t0:.1f} s{kicked}"
        if not b:
            if now - mem.front_seen > LOST_SEC:
                return "STOP", f"LOST the ball after {now - self.t0:.1f} s"
            return None, None                                   # keep the last command a moment
        angle = b["angle"]
        if abs(angle) > APPROACH_TURN_FIRST_DEG:
            self.state = f"turning to the ball ({angle:+.0f} deg)"
            return turn_cmd(1 if angle > 0 else -1, APPROACH_TURN_SPEED), None
        gap, _ = gap_from_table(b, front)
        if gap is None:
            gap = 6.0                                           # cut off at the bottom: it's close
        base = APPROACH_FAR_SPEED if gap > APPROACH_NEAR_GAP else APPROACH_NEAR_SPEED
        slow = int(min(base, STEER_PER_DEG * abs(angle)))
        left, right = (base - slow, base) if angle > 0 else (base, base - slow)
        self.state = f"driving, gap {gap:.0f} in, angle {angle:+.0f} deg"
        return f"FORWARD,{left},{right},{left},{right}", None

class Orbit(Behavior):
    """Circle the ball at about ORBIT_GAP, keeping it centered, until the robot has turned arg deg.
    + = the robot slides right around the ball and turns left (counter-clockwise)."""
    name = "orbit"
    def __init__(self, arg, now):
        super().__init__(arg, now)
        self.target = float(arg) if arg else 180.0
        self.sign = 1 if self.target > 0 else -1

    def step(self, now):
        b = live["ball"]
        turned = gyro.yaw - self.yaw0       # already scaled while orbiting (v16)
        if turned * self.sign >= abs(self.target) - ORBIT_STOP_LEAD_DEG:
            return "STOP", f"DONE: orbited {turned:+.0f} deg in {now - self.t0:.1f} s"
        if not b:
            if now - mem.front_seen > LOST_SEC:
                return "STOP", f"LOST the ball after orbiting {turned:+.0f} deg"
            return None, None
        angle = b["angle"]
        if abs(angle) > ORBIT_REAIM_DEG:
            self.state = f"re-aiming ({angle:+.0f} deg), orbited {turned:+.0f}"
            return turn_cmd(1 if angle > 0 else -1, ORBIT_TURN_SPEED), None
        gap, _ = gap_from_table(b, (S.dist or {}).get("front"))
        if gap is not None and gap > ORBIT_GAP + ORBIT_GAP_TOL:
            self.state = f"closing in (gap {gap:.0f} in)"
            return f"FORWARD,{ORBIT_STEP_SPEED}", None
        if gap is not None and gap < ORBIT_GAP - ORBIT_GAP_TOL:
            self.state = f"backing off (gap {gap:.0f} in)"
            return f"BACK,{ORBIT_STEP_SPEED}", None
        # Slide sideways with the front wheels slower than the rear: the robot turns toward the
        # ball while it slides. Ball drifting toward the turn side = not turning enough: slow the
        # front more.
        front = int(np.clip(ORBIT_FRONT_SPEED - ORBIT_STEER_PER_DEG * angle * self.sign, 0, ORBIT_REAR_SPEED))
        rear = ORBIT_REAR_SPEED
        self.state = f"orbiting {'right' if self.sign > 0 else 'left'} (front {front}, ball {angle:+.0f} deg), turned {turned:+.0f}"
        action = "STRAFER" if self.sign > 0 else "STRAFEL"
        return f"{action},{front},{front},{rear},{rear}", None

# ------------------------------- goal cue -------------------------------
_fit_cache = {}

def spacing_fit(cam, kind):
    """(K, c) with distance = K / spacing - c, from the goal_<cam> rows. kind: "top" / "bottom"
    (green-purple spacing at that level) or "post" (top-to-bottom spacing on one post)."""
    if (cam, kind) in _fit_cache:
        return _fit_cache[(cam, kind)]
    _fit_cache[(cam, kind)] = None                         # guards the borrow below from looping
    pts = []
    for r in table_rows(f"goal_{cam}"):
        c = r.get("cards", {})
        if kind in ("top", "bottom"):
            g, p = c.get(f"green_{kind}"), c.get(f"purple_{kind}")
            if g and p:
                pts.append((abs(g["cx"] - p["cx"]), r["dist"]))
        else:
            for col in ("green", "purple"):
                t, b = c.get(f"{col}_top"), c.get(f"{col}_bottom")
                if t and b:
                    pts.append((b["cy"] - t["cy"], r["dist"]))
    fit = None
    if pts and len({round(d) for _, d in pts}) == 1:       # one distance only: borrow the camera offset
        other = next((f for f in (spacing_fit(cam, k) for k in ("top", "bottom", "post") if k != kind) if f), None)
        if other:
            c0 = other[1]
            fit = (float(np.mean([sp * (d + c0) for sp, d in pts])), c0)
    if len({round(d) for _, d in pts}) >= 2:
        x = np.array([1.0 / sp for sp, _ in pts])
        y = np.array([d for _, d in pts])
        (k, c0), *_ = np.linalg.lstsq(np.vstack([x, -np.ones_like(x)]).T, y, rcond=None)
        fit = (float(k), float(c0))
    _fit_cache[(cam, kind)] = fit
    return fit

def cam_bearing(cam, x):
    """Robot-frame bearing (deg, + = left) of picture column x in that camera."""
    if cam == "front":
        return float(np.degrees(np.arctan((IMAGE_W / 2 - x) / FOCAL_PX)))
    return wrap_deg(180.0 + float(np.degrees(np.arctan((IMAGE_W / 2 - x) / REAR_FOCAL_PX))))

def card_at_box_corner(c, box):
    """A bottom card sits at a far corner of the goal box: level with its far (top) edge and at
    its left or right end. Anything else (clutter, glare 'boxes') doesn't name a goal (v18)."""
    w = box["x1"] - box["x0"]
    tol_x = max(CARD_BOX_TOL_PX, CARD_BOX_TOL_FRAC * w)
    at_end = min(abs(c["cx"] - box["x0"]), abs(c["cx"] - box["x1"])) <= tol_x
    level = box["top"] - 2 * c["h"] - CARD_BOX_TOL_PX <= c["cy"] <= box["top"] + c["h"] + CARD_BOX_TOL_PX
    return at_end and level

def goal_sighting(cam, cards, box, now):
    """What this camera says about a goal: {"goal": "theirs"/"ours"/None, "bearing", "dist", "src"} or None."""
    g = goal_reading(cards, cam)
    if g and "left" in g:                                  # a green-purple pair: which goal is certain
        level = g["kind"].split()[0]
        fit = spacing_fit(cam, level)
        dist = fit[0] / g["spacing"] - fit[1] if fit else None
        if dist is not None and not 0 < dist <= GOAL_MAX_DIST_IN:
            return None     # v36: farther than the field is long = not a goal (field: "ours 197 in")
        return {"goal": which_goal(g["left"]), "bearing": cam_bearing(cam, g["mid_x"]),
                "dist": dist, "src": f"{cam} {g['kind']}"}
    bottoms = [c for (_, level), c in cards.items() if level == "bottom"]
    if not g and len(bottoms) == 1:                        # close in: only one bottom card (top cards
        c = bottoms[0]                                     # alone are ignored: wall clutter looks like them)
        color = c["color"]
        left = None
        if box and card_at_box_corner(c, box):             # the goal box lies inside the posts
            left = color if box["cx"] > c["cx"] else ("purple" if color == "green" else "green")
        b = cam_bearing(cam, box["cx"] if box else c["cx"])
        goal = which_goal(left) if left else None
        if goal is None:                                   # no box to tell the side: memory
            for name in ("theirs", "ours"):
                mb = gmem.bearing(name, now) if gmem else None
                if mb is not None and abs(wrap_deg(mb - b)) <= GOALBOX_ID_DEG:
                    goal = name
        return {"goal": goal, "bearing": b, "dist": None, "src": f"{cam} 1 card" + (" + box" if left else ""),
                "from_memory": left is None, "weak": True}
    if g:                                                  # one post (top + bottom card)
        post = g["kind"].split()[0]
        fit = spacing_fit(cam, "post")
        left = None
        bottom = cards.get((post, "bottom"))
        if box and bottom and card_at_box_corner(bottom, box):   # the goal box lies inside the posts
            left = post if box["cx"] > g["mid_x"] else ("purple" if post == "green" else "green")
        x = box["cx"] if left else g["mid_x"]
        return {"goal": which_goal(left) if left else None, "bearing": cam_bearing(cam, x),
                "dist": fit[0] / g["vspacing"] - fit[1] if fit else None, "src": f"{cam} {g['kind']}"}
    if box and box["x1"] - box["x0"] >= GOALBOX_ID_MIN_W:  # goal box alone: which goal from memory
        b = cam_bearing(cam, box["cx"])
        goal = None
        for name in ("theirs", "ours"):
            mb = gmem.bearing(name, now) if gmem else None
            if mb is not None and abs(wrap_deg(mb - b)) <= GOALBOX_ID_DEG:
                goal = name
        return {"goal": goal, "bearing": b, "dist": None, "src": f"{cam} goal box", "from_memory": True}
    return None

def _vec(h, d):
    return np.array([np.cos(np.radians(h)), np.sin(np.radians(h))]) * d

def _head(v):
    return float(np.degrees(np.arctan2(v[1], v[0])))

class GoalMemory:
    """Both goals' directions as headings in the camera-turn frame.
    v69: the field model. The goals are NOT 180 deg apart unless the robot is on the center line
    (side of the field facing their goal: theirs 0, ours ~135). So it keeps the field's direction
    (heading from our goal to theirs) and length; a sighting of one goal (bearing + distance) then
    puts the other goal where the field says it is:  other = this goal +/- length along the field.
    The field direction is measured whenever both goals are seen with distances (any position works),
    and set at kickoff from the robot's heading (it starts facing their goal).
    No field direction yet = the old guess: straight the other way ("opposite of ...")."""
    def __init__(self):
        self.h = {"theirs": None, "ours": None}
        self.t = {"theirs": -1e9, "ours": -1e9}
        self.dist = {"theirs": None, "ours": None}
        self.src = {"theirs": "", "ours": ""}
        self.real = {"theirs": None, "ours": None}    # v69: last real sighting (t, heading, dist)
        self.seen = {"front": None, "rear": None}
        self.logged = {}
        self.axis = None            # v69: heading from our goal toward theirs (camera-turn frame)
        self.axis_src = ""
        self.axis_t = -1e9
        self.length = float(FIELD_LEN_IN)

    def derived(self, name):
        """True if that goal's direction was worked out from the other goal, not seen."""
        return self.src[name].startswith(("opposite", "est"))

    def guess(self, name):
        """The old +180 guess (no field direction known) - never shot at."""
        return self.src[name].startswith("opposite") or (self.src[name].startswith("est") and not GOAL_EST_CAN_SHOOT)

    def kickoff_axis(self, now):
        """v69: start of play: the robot faces their goal, so that's the field direction (unless both
        goals were just measured, which is better)."""
        if now - self.axis_t < 2.0 and self.axis_src == "both goals":
            return
        r = self.real["theirs"]
        if r and now - r[0] < 1.0:
            self.axis, self.axis_src = r[1], "kickoff (their goal seen)"
        else:
            self.axis, self.axis_src = float(gyro.yaw), "kickoff (facing their goal)"
        self.axis_t = now
        event(f"  field: direction {self.axis:+.0f} deg from {self.axis_src}, length {self.length:.0f} in")

    def _learn_field(self, now):
        rt, ro = self.real["theirs"], self.real["ours"]
        if not rt or not ro or rt[2] is None or ro[2] is None or abs(rt[0] - ro[0]) > FIELD_PAIR_SEC:
            return
        if now - self.axis_t < 0.3 and self.axis_src == "both goals":
            return
        v = _vec(rt[1], rt[2]) - _vec(ro[1], ro[2])        # our goal -> their goal
        L = float(np.hypot(*v))
        if not FIELD_LEN_RANGE[0] <= L <= FIELD_LEN_RANGE[1]:
            return
        new_axis = _head(v)
        if self.axis is None or self.axis_src != "both goals" or abs(wrap_deg(new_axis - self.axis)) > 20:
            event(f"  field: measured from both goals - direction {new_axis:+.0f} deg, length {L:.0f} in")
            self.axis = new_axis
        else:
            self.axis = wrap_deg(self.axis + 0.3 * wrap_deg(new_axis - self.axis))
        self.length = 0.8 * self.length + 0.2 * L
        self.axis_src, self.axis_t = "both goals", now

    def update(self, now):
        for cam in ("front", "rear"):
            cards, box = goal_live[cam]
            sgt = goal_sighting(cam, cards, box, now)
            self.seen[cam] = sgt
            if not sgt or not sgt["goal"] or sgt.get("from_memory"):
                continue
            if sgt.get("weak"):
                continue        # one card + box: confirms only, never writes memory (v33: a false card +
                                # a PVC bend set "theirs" toward a side wall at the start of a run)
            name = sgt["goal"]
            other = "ours" if name == "theirs" else "theirs"
            ob = self.bearing(other, now)
            if ("pair" not in sgt["src"] and ob is not None and not self.derived(other)
                    and abs(wrap_deg(ob - sgt["bearing"])) < GOALS_APART_MIN_DEG):
                if now - self.logged.get("reject", -9) > 1.0:
                    self.logged["reject"] = now
                    event(f"  goal memory: IGNORED {name} at {sgt['bearing']:+.0f} deg from {sgt['src']}: "
                          f"{other} is at {ob:+.0f} (the goals can't be that close together)")
                continue        # v20: a post/card can't put both goals on the same side; a pair can
            old = self.bearing(name, now)
            if ("post" in sgt["src"] and old is not None and not self.derived(name)
                    and abs(wrap_deg(old - sgt["bearing"])) > POST_REFINE_DEG):
                continue        # v21: a post can refine a SEEN goal but never move it far
                                # (v69: an estimated / guessed goal it can move anywhere)
            if (old is None or abs(wrap_deg(old - sgt["bearing"])) > 30) and now - self.logged.get(name, -9) > 1.0:
                self.logged[name] = now
                event(f"  goal memory: {name} {sgt['bearing']:+.0f} deg from {sgt['src']}"
                      + ("" if old is None else f" (was {old:+.0f})") + f"  [heading {gyro.yaw:+.0f}]")
            h = gyro.yaw + sgt["bearing"]
            self.h[name], self.t[name] = h, now
            self.dist[name], self.src[name] = sgt["dist"], sgt["src"]
            self.real[name] = (now, h, sgt["dist"])
            self._learn_field(now)
            if now - self.t[other] > 1.0 or self.derived(other):
                self._place_other(name, other, h, sgt["dist"], now)

    def _place_other(self, name, other, h, d, now):
        """v69: put the other goal where the field model says (or straight opposite with no model)."""
        if self.axis is None:
            self.h[other], self.t[other] = h + 180.0, now
            self.dist[other], self.src[other] = None, f"opposite of {name}"
            return
        d = self.length / 2 if d is None else d          # no distance: assume mid-field
        g = _vec(h, d)                                    # robot -> the goal we see
        step = _vec(self.axis, self.length)               # our goal -> their goal
        o = g + step if name == "ours" else g - step      # robot -> the other goal
        oh, od = _head(o), float(np.hypot(*o))
        prev = self.bearing(other, now)
        self.h[other], self.t[other] = oh, now
        self.dist[other], self.src[other] = od, f"est from {name}"
        nb = wrap_deg(oh - gyro.yaw)
        if (prev is None or abs(wrap_deg(prev - nb)) > 30) and now - self.logged.get("est" + other, -9) > 1.0:
            self.logged["est" + other] = now
            event(f"  goal memory: {other} ESTIMATED {nb:+.0f} deg, {od:.0f} in (from {name} "
                  f"{wrap_deg(h - gyro.yaw):+.0f} deg {d:.0f} in + field {self.axis_src})")

    def bearing(self, name, now):
        if self.h[name] is None or now - self.t[name] > GOAL_MEMORY_SEC:
            return None
        return wrap_deg(self.h[name] - gyro.yaw)

    def text(self, now):
        parts = []
        for name in ("theirs", "ours"):
            b = self.bearing(name, now)
            if b is None:
                parts.append(f"{name}: ?")
            else:
                d = self.dist[name]
                parts.append(f"{name} {b:+.0f} deg" + (f" {d:.0f} in" if d else "") + f" ({self.src[name]})")
        if self.axis is not None:
            parts.append(f"field {wrap_deg(self.axis - gyro.yaw):+.0f} deg {self.length:.0f} in ({self.axis_src})")
        return "goals: " + "   ".join(parts)

gmem = GoalMemory() if args.mode == "behave" else None

def trusted_front(now):
    """The front camera's goal sighting if it can be believed: a green+purple pair, or it agrees
    with where that goal is remembered (v22: an ignored 'ours' post stopped a committed shot)."""
    sgt = gmem.seen["front"]
    if not sgt or not sgt["goal"]:
        return None
    if "pair" in sgt["src"]:
        return sgt
    mb = gmem.bearing(sgt["goal"], now)
    if mb is None or gmem.derived(sgt["goal"]):        # v69: an estimate can't overrule a real sighting
        return sgt
    return sgt if abs(wrap_deg(mb - sgt["bearing"])) <= POST_REFINE_DEG else None

def own_goal_ahead(now):
    sgt = trusted_front(now)
    if sgt and sgt["goal"] == "ours":
        return True
    b = gmem.bearing("ours", now)
    return b is not None and abs(b) <= OWN_GOAL_NO_KICK_DEG

def commit_ok(now):
    """Their goal box ahead: wide, crossing the middle, and theirs (cards now, or memory)."""
    cards, box = goal_live["front"]
    if not box or box["x1"] - box["x0"] < COMMIT_BOX_MIN_W or not box["x0"] < IMAGE_W / 2 < box["x1"]:
        return False
    sgt = trusted_front(now)
    if sgt and sgt["goal"] == "ours":
        return False
    if sgt and sgt["goal"] == "theirs" and not sgt.get("from_memory"):
        return True                 # v27: a box named only from memory (here: from the guess) doesn't count
    b = gmem.bearing("theirs", now)
    if gmem.derived("theirs"):
        return False                # v26: a guess never commits (v69: nor an estimate)
    return b is not None and abs(b) <= COMMIT_MEMORY_DEG

# --------------------------- shared moves -----------------------------
def approach_cmd(b, front):
    angle = b["angle"]
    if abs(angle) > APPROACH_TURN_FIRST_DEG:
        return turn_cmd(1 if angle > 0 else -1, APPROACH_TURN_SPEED)
    gap, _ = gap_from_table(b, front)
    gap = 6.0 if gap is None else gap
    base = APPROACH_FAR_SPEED if gap > APPROACH_NEAR_GAP else APPROACH_NEAR_SPEED
    slow = int(min(base, STEER_PER_DEG * abs(angle)))
    left, right = (base - slow, base) if angle > 0 else (base, base - slow)
    return f"FORWARD,{left},{right},{left},{right}"

def orbit_cmd(b, front, sign):
    """One step of the smooth orbit (see Orbit). sign + = slide right, turn left (CCW)."""
    angle = b["angle"]
    if abs(angle) > ORBIT_REAIM_DEG:
        return turn_cmd(1 if angle > 0 else -1, ORBIT_TURN_SPEED)
    gap, _ = gap_from_table(b, front)
    if gap is not None and gap > ORBIT_GAP + ORBIT_GAP_TOL:
        return f"FORWARD,{ORBIT_STEP_SPEED}"
    if gap is not None and gap < ORBIT_GAP - ORBIT_GAP_TOL:
        return f"BACK,{ORBIT_STEP_SPEED}"
    fr = int(np.clip(ORBIT_FRONT_SPEED - ORBIT_STEER_PER_DEG * angle * sign, 0, ORBIT_REAR_SPEED))
    action = "STRAFER" if sign > 0 else "STRAFEL"
    return f"{action},{fr},{fr},{ORBIT_REAR_SPEED},{ORBIT_REAR_SPEED}"

def approach_orbit_cmd(b, front, sign, delta, slide_ok=True):
    """v68: closing in AND orbiting at once, when their goal is known but not lined up: drive forward
    toward the ball, slide sideways in the orbit direction (sign + = slide right, like orbit_cmd), and
    turn to keep the ball centered. One FORWARD command with per-wheel speeds FL, FR, RL, RR."""
    angle = b["angle"]
    if abs(angle) > APPROACH_TURN_FIRST_DEG:
        return turn_cmd(1 if angle > 0 else -1, APPROACH_TURN_SPEED)
    gap, _ = gap_from_table(b, front)
    gap = 30.0 if gap is None else gap
    f = APPROACH_FAR_SPEED if gap > APPROACH_NEAR_GAP else APPROACH_NEAR_SPEED
    sl = min(COMBO_SLIDE_MAX, COMBO_SLIDE_PER_DEG * abs(delta)) * sign if slide_ok else 0.0   # + = right
    r = float(np.clip(COMBO_TURN_PER_DEG * angle, -COMBO_TURN_MAX, COMBO_TURN_MAX))           # + = turn left
    w = [f + sl - r, f - sl + r, f - sl - r, f + sl + r]
    top = max(w)
    if top > 255:
        w = [v * 255.0 / top for v in w]
    fl, fr, rl, rr = (int(np.clip(v, 0, 255)) for v in w)
    return f"FORWARD,{fl},{fr},{rl},{rr}"

def final_cmd(angle, goal_bearing):
    """Last stretch to the ball (v26): drive forward, SLIDE sideways to center the ball (mecanum) and
    turn only to keep facing their goal, so lining the ball up doesn't swing the shot off.
    FORWARD with per-wheel speeds FL,FR,RL,RR: slide right = FL,RR up / FR,RL down."""
    f = APPROACH_NEAR_SPEED if abs(angle) < 10 else FINAL_SLOW_SPEED
    sl = float(np.clip(-FINAL_STRAFE_PER_DEG * angle, -FINAL_STRAFE_MAX, FINAL_STRAFE_MAX))   # + = slide right
    r = 0.0 if goal_bearing is None else float(np.clip(FINAL_TURN_PER_DEG * goal_bearing, -FINAL_TURN_MAX, FINAL_TURN_MAX))
    w = [f + sl - r, f - sl + r, f - sl - r, f + sl + r]                                      # + r = turn left
    fl, fr, rl, rr = (int(np.clip(v, 0, 255)) for v in w)
    return f"FORWARD,{fl},{fr},{rl},{rr}"

def view_frozen_for(state, now):
    """Seconds the front view has stayed the same (state: dict with since/ref), using runner.thumb."""
    th = runner.thumb
    if th is None:
        return 0.0
    if state.get("ref") is None or float(np.abs(th - state["ref"]).mean()) > STUCK_VIEW_CHANGE:
        state["ref"], state["since"] = th, now
        return 0.0
    return now - state["since"]

def sensors_fresh(now):
    return S.dist is not None and S.dist_time is not None and now - S.dist_time < 0.5

# ------------------------------ shoot ----------------------------------
WALL_MEMORY = {"t": -1e9, "h": 0.0, "spins": 0}   # v50: wall mode carried into the next shot attempt

def wall_note(beh, now):
    """Keep / clear the shared wall memory from a Shoot's wall mode."""
    if beh.wall_mode:
        WALL_MEMORY.update(t=now, h=beh.wall_h, spins=beh.wall_spins, side=beh.wall_side)
    else:
        WALL_MEMORY["t"] = -1e9

class Shoot(Behavior):
    """Find the ball, line it up with their goal (orbit), approach and kick; commit near their goal."""
    name = "shoot"
    def __init__(self, arg, now):
        super().__init__(arg, now)
        self.search = None
        self.aligned = self.committed = False
        self.push_until = None
        self.orbit_sign = 0
        self.spin_until = self.back_until = 0.0
        self.spin_dir = 1
        self.pin = {}
        self.look_yaw0 = None
        self.last_look = -1e9
        self.pin_t0 = self.pin_top = None   # attacking but the ball stopped coming closer (v27)
        self.orb_best, self.orb_t = None, now   # orbit progress (v28): best |goal off| and when it last improved
        self.wall_play_until = 0.0              # (v28, unused since v48)
        self.wall_mode = False                  # v48: ball stuck at a wall: never orbit, go spin it off,
        self.wall_spins = 0                     #      until the ball has actually moved
        self.wall_h = None
        self.wall_side = None                   # v53: "left" / "right" - which side the wall is on
        self.flick_until = 0.0                  # v54: end of the current flick + back-up
        self.wall_push_until = None             # v56: end of the extra drive-in before the flick
        self.wall_t0 = None                     # v68: when the current wall mode started
        if now - WALL_MEMORY["t"] < WALL_MEMORY_SEC:   # v50: the last attempt left the ball on a wall
            self.wall_mode, self.wall_spins, self.wall_h = True, WALL_MEMORY["spins"], WALL_MEMORY["h"]
            self.wall_side = WALL_MEMORY.get("side")
        self.sweep = None            # their goal only guessed (opposite of ours): orbit side to side to find it
        self.sweep_done = False

    def wall_flick(self, now):
        """v53/v68: FLICK - spin away from the wall for WALL_FLICK_SEC, then back up
        (wall on the right -> CCW / left turn, wall on the left -> CW / right turn)."""
        self.wall_push_until = None
        side = (S.dist or {}) if sensors_fresh(now) else {}
        ws = self.wall_side or ("right" if side.get("right", 255) < side.get("left", 255) else "left")
        self.spin_dir = 1 if ws == "right" else -1
        self.wall_spins += 1
        self.spin_until = now + WALL_FLICK_SEC
        self.back_until = self.spin_until + WALL_BACK_SEC
        self.flick_until = self.back_until              # dodging stays off through the flick + back-up
        self.state = "wall spin"
        event(f"  shoot: WALL FLICK {'CCW (left)' if self.spin_dir > 0 else 'CW (right)'} - wall on the {ws}")
        # v54: assume the flick worked - wall mode off. If the ball's still on the wall, the
        # next dodge / blocked orbit / pinned push will put it straight back into wall mode.
        self.wall_mode = False
        self.wall_t0 = None
        WALL_MEMORY["t"] = -1e9
        return turn_cmd(self.spin_dir, WALL_SPIN_SPEED)

    def step(self, now):
        b = live["ball"]
        front = (S.dist or {}).get("front")
        if self.push_until is not None:                    # kicked: push on, then done
            if now < self.push_until:
                self.state = "pushing after the kick"
                return f"FORWARD,{APPROACH_FAR_SPEED}", None
            return "STOP", (f"SHOT{' (committed)' if self.committed else ''} after {now - self.t0:.1f} s")
        if now < self.spin_until:
            self.state = "wall spin"
            return turn_cmd(self.spin_dir, WALL_SPIN_SPEED), None
        if now < self.back_until:
            return f"BACK,{ORBIT_STEP_SPEED}", None
        # v68: wall mode - once it's at the ball the push + flick run on the clock, ball seen or not
        if self.wall_mode and self.wall_t0 is None:
            self.wall_t0 = now
        elif not self.wall_mode and self.wall_push_until is None:
            self.wall_t0 = None
        if self.wall_mode and self.wall_push_until is None:
            fr = front if sensors_fresh(now) else None
            why = None
            if fr is not None and fr < WALL_FLICK_FRONT_IN:
                why = f"front sensor {fr:g} in"
            elif not b and now - mem.front_seen < WALL_LOST_FLICK_SEC:
                why = "ball under the camera"
            elif now - self.wall_t0 > WALL_DRIVE_MAX_SEC:
                why = f"driving {WALL_DRIVE_MAX_SEC:g} s"
            if why:
                self.wall_push_until = now + WALL_PUSH_SEC
                event(f"  shoot: WALL MODE at the ball ({why}) - push then flick")
        if self.wall_push_until is not None:
            if now < self.wall_push_until:
                self.state = "WALL MODE: at the ball - driving in a little more before the flick"
                return f"FORWARD,{APPROACH_FAR_SPEED}", None
            return self.wall_flick(now), None
        if self.look_yaw0 is not None:                     # looking around for a goal
            turned = abs(gyro.yaw - self.look_yaw0)
            if gmem.bearing("theirs", now) is None and gmem.bearing("ours", now) is None and turned < LOOK_MAX_DEG:
                self.state = f"looking for a goal ({turned:.0f} deg)"
                return turn_cmd(1, LOOK_SPEED), None
            event(f"  shoot: look-around done after {turned:.0f} deg: {gmem.text(now)}")
            self.look_yaw0, self.last_look = None, now
        if not b:                                          # no ball: search for it
            if now - mem.front_seen < LOST_SEC:
                return None, None
            mb = mem.ball_bearing(now)
            if (self.search is None and mb is not None and abs(mb) <= HIDDEN_AHEAD_DEG
                    and now - mem.front_seen < HIDDEN_DRIVE_SEC):
                self.state = f"ball not seen but straight ahead ({mb:+.0f} deg): driving on"
                return f"FORWARD,{APPROACH_NEAR_SPEED}", None   # v22: don't stop and turn for a -1 deg ball
            if self.wall_mode and now - mem.front_seen < WALL_LOST_FLICK_SEC:
                return f"FORWARD,{APPROACH_NEAR_SPEED}", None     # v68: (flick handled above)
            self.wall_mode = False
            self.wall_push_until = None
            if self.search is None:
                self.search = Search(None, now)
            cmd, res = self.search.step(now)
            self.state = "searching: " + self.search.state
            if res:
                self.search = None
            return cmd or "STOP", None
        self.search = None
        theirs, ours = gmem.bearing("theirs", now), gmem.bearing("ours", now)
        ours_ahead = own_goal_ahead(now)
        angle = b["angle"]
        gap, _ = gap_from_table(b, front)
        gap = 6.0 if gap is None else gap
        if theirs is None and ours is None and gap > SHOOT_ORBIT_GAP and now - self.last_look > LOOK_EVERY_SEC:
            self.look_yaw0 = gyro.yaw
            event("  shoot: no goal known: looking around")
            return turn_cmd(1, LOOK_SPEED), None
        delta = None if theirs is None else wrap_deg(theirs - angle)
        guess = theirs is not None and gmem.guess("theirs")     # v69: field estimates aren't guesses
        if not guess:
            self.sweep, self.sweep_done = None, False
        win = ALIGN_DEG
        d_theirs = gmem.dist["theirs"] if theirs is not None else None
        if d_theirs:                                       # close to their goal: the goal itself is the window
            win = min(ALIGN_MAX_DEG, max(win, float(np.degrees(np.arctan(GOAL_HALF_W_IN / max(d_theirs, 1.0))))))
        self.aligned = (delta is not None and not guess
                        and abs(delta) <= (win + ALIGN_LOSE_DEG - ALIGN_DEG if self.aligned else win))
        # v26: "opposite of ours" is only a guess (it's only right on the line between the goals):
        # never shoot at it; orbit to it, sweep side to side for the real goal, then clear if ours is behind
        clearing = (ours is not None and abs(ours) >= CLEAR_AWAY_DEG
                    and (theirs is None or (guess and self.sweep_done)))
        keep = win + ALIGN_LOSE_DEG - ALIGN_DEG
        if self.committed and delta is not None and abs(delta) > keep:
            self.committed = False     # v24: committed but the goal swung off: line it up again
            event(f"  shoot: commit dropped (their goal {delta:+.0f} deg off)")
        if (not self.committed and gap <= COMMIT_MAX_GAP and commit_ok(now)
                and (delta is None or abs(delta) <= win)):   # v24: commit only when lined up too
            self.committed = True
            event(f"  shoot: COMMIT (their goal box ahead, ball gap {gap:.0f} in)")
        side_dodge = [sd for t, sd in list(dodges) if now - t <= DODGE_WINDOW_SEC and sd in ("left", "right")
                      and t > self.flick_until]            # v54: only dodges after the last flick count
        if side_dodge and (self.wall_mode or gap <= DODGE_WALL_GAP_IN):
            if not self.wall_mode:
                self.wall_mode, self.wall_spins, self.wall_h = True, 0, gyro.yaw + angle
                event(f"  shoot: WALL MODE (wall on the {side_dodge[-1]}, ball in front): driving up to the ball")
            self.wall_side = side_dodge[-1]                    # newest dodge = where the wall is
        can_kick = (self.aligned or self.committed or clearing) and not ours_ahead
        wall_note(self, now)
        yes, rule = at_kicker(b, front, live["window_red"])
        if yes and self.wall_mode:                              # in kicking range: push a bit, then flick
            self.wall_push_until = now + WALL_PUSH_SEC
            event("  shoot: WALL MODE at the ball (kicking range) - push then flick")
            self.state = "WALL MODE: at the ball - driving in a little more before the flick"
            return f"FORWARD,{APPROACH_FAR_SPEED}", None
        if yes:
            kicker_ready = ser is None or (S.homed and not S.kick_busy)
            if can_kick:
                if kicker_ready:
                    kg, ksrc = kick_gap(b, front, live["window_red"])
                    kv_cmd, kv_meas = forward_speed_in(), measured_closing_in(ksrc)
                    kick_done.clear()
                    S.kick_busy = ser is not None
                    send("KICK", log=False)
                    why = ("CLEAR (their goal unknown, ours behind)" if clearing and not self.aligned
                           else "committed" if delta is None else f"their goal {delta:+.0f} deg off")
                    event(f"  shoot: KICK ({rule}), {why}   [gap {kg if kg is None else round(kg, 1)} in, "
                          f"driven {kv_cmd:.0f} in/s, measured {'?' if kv_meas is None else f'{kv_meas:.0f}'} in/s, "
                          f"top {b['top']}, front {front}]")
                    self.push_until = now + PUSH_SEC
                self.state = "at the ball, kicking"
                return f"FORWARD,{APPROACH_FAR_SPEED}", None
            side = (S.dist or {}) if sensors_fresh(now) else {}
            near_wall = min(side.get("left", 255), side.get("right", 255)) < SIDE_WALL_IN
            pushing = (runner.last_cmd or "").startswith("FORWARD")
            if near_wall or (pushing and view_frozen_for(self.pin, now) >= WALL_PIN_SEC):
                # v53: at the ball, not allowed to kick, wall beside / pinned: wall mode -> flick next frame
                self.wall_mode, self.wall_spins, self.wall_h = True, 0, gyro.yaw + angle
                self.wall_side = "right" if side.get("right", 255) < side.get("left", 255) else "left"
                self.pin = {}
                event(f"  shoot: WALL MODE ({'wall beside' if near_wall else 'pinned'}, wall on the {self.wall_side})")
                return "STOP", None
            self.state = "at the ball but " + ("our goal is ahead" if ours_ahead else "not lined up") + ": backing off"
            return f"BACK,{ORBIT_STEP_SPEED}", None
        self.pin = {}
        goal_txt = ("their goal ?" if delta is None else
                    f"their goal ~{delta:+.0f} deg off (guess)" if guess else f"their goal {delta:+.0f} deg off")
        if can_kick and gap <= PIN_GAP and not self.wall_mode:     # v52: wall mode just drives in
            if self.pin_t0 is None or b["top"] > self.pin_top + PIN_TOP_PX:
                self.pin_t0, self.pin_top = now, b["top"]
            elif now - self.pin_t0 >= PIN_SEC:          # pushing but the ball isn't getting closer: wall
                side = (S.dist or {}) if sensors_fresh(now) else {}
                self.wall_mode, self.wall_spins, self.wall_h = True, 0, gyro.yaw + angle
                self.wall_side = "right" if side.get("right", 255) < side.get("left", 255) else "left"
                self.pin_t0 = None
                self.committed = False
                event(f"  shoot: WALL MODE (ball not coming closer for {PIN_SEC:g} s, wall on the {self.wall_side})")
                return approach_cmd(b, front), None
        else:
            self.pin_t0 = None
        if self.wall_mode:                                 # v53/v54: drive up to the ball, then flick
            self.state = f"WALL MODE: driving up to the ball (wall {self.wall_side or '?'}), gap {gap:.0f}"
            return approach_cmd(b, front), None
        if can_kick:
            self.state = f"ATTACK ({'committed' if self.committed else goal_txt}), gap {gap:.0f}"
            if gap <= FINAL_GAP and abs(angle) <= FINAL_MAX_DEG:
                aim = None if (theirs is None or guess) else theirs
                return final_cmd(angle, aim), None
            return approach_cmd(b, front), None
        if self.wall_mode:                                 # v48: ball at a wall: get to it, spin it off
            moved = abs(wrap_deg(gyro.yaw + angle - self.wall_h)) > WALL_MOVED_DEG
            if gap >= WALL_FREE_GAP_IN or moved:          # v50: (wall mode only ever starts within 16 in)
                self.wall_mode = False
                WALL_MEMORY["t"] = -1e9
                event(f"  shoot: ball off the wall ({'moved' if moved else f'{gap:.0f} in away'}) - back to normal")
            else:
                self.state = f"WALL MODE: going to the ball to spin it off (try {self.wall_spins + 1}), {goal_txt}"
                return approach_cmd(b, front), None
        if gap > SHOOT_ORBIT_GAP:
            self.orb_best = None
            if COMBO_ON and delta is not None and not guess and not self.committed:
                # v68: approach + orbit together: slide toward the side that lines up the shot
                sign = 1 if delta > 0 else -1
                self.orbit_sign = sign
                side = (S.dist or {}) if sensors_fresh(now) else {}
                slide_ok = side.get("right" if sign > 0 else "left", 255) >= ORBIT_WALL_IN
                self.state = (f"closing in + orbiting {'right' if sign > 0 else 'left'} (gap {gap:.0f}), {goal_txt}"
                              + ("" if slide_ok else ", wall on that side: no slide"))
                return approach_orbit_cmd(b, front, sign, delta, slide_ok), None
            self.state = f"closing in (gap {gap:.0f}), {goal_txt}" + (", OUR goal ahead" if ours_ahead else "")
            return approach_cmd(b, front), None
        if delta is not None and not guess:                # v28: orbit not getting anywhere = blocked
            if self.orb_best is None or abs(delta) < self.orb_best - ORBIT_PROGRESS_DEG:
                self.orb_best, self.orb_t = abs(delta), now
            elif now - self.orb_t > ORBIT_STALL_SEC:
                self.orb_best = None
                self.wall_mode, self.wall_spins, self.wall_h = True, 0, gyro.yaw + angle
                event(f"  shoot: ORBIT BLOCKED (their goal still {delta:+.0f} deg off after {ORBIT_STALL_SEC:g} s): "
                      "going to the ball to spin it off")
                return approach_cmd(b, front), None
        if guess and not self.sweep_done and (self.sweep or abs(delta) <= win):
            if self.sweep is None:             # facing the guess and no cards: look either side of it
                side = (S.dist or {}) if sensors_fresh(now) else {}
                d = 1 if side.get("left", 0) >= side.get("right", 0) else -1   # field center = the open side
                self.sweep = {"yaw0": gyro.yaw, "dir": d, "phase": 1}
                event(f"  shoot: their goal only guessed: sweeping {'left' if d > 0 else 'right'} first")
            sw = self.sweep
            sign = sw["dir"] if sw["phase"] == 1 else -sw["dir"]
            if (gyro.yaw - sw["yaw0"]) * sign >= GUESS_SWEEP_DEG:
                if sw["phase"] == 1:
                    sw["phase"] = 2
                    sign = -sign
                else:
                    self.sweep, self.sweep_done = None, True
                    event("  shoot: their goal not found either side of the guess"
                          + (": clearing (ours is behind)" if ours is not None and abs(ours) >= CLEAR_AWAY_DEG else ""))
                    return "STOP", None
            self.orbit_sign = sign
            self.state = f"sweeping {'left' if sign > 0 else 'right'} for their goal (guess {delta:+.0f})"
            return orbit_cmd(b, front, sign), None
        want = (1 if delta > 0 else -1) if delta is not None else (self.orbit_sign or 1)
        if self.orbit_sign == 0 or (delta is not None and abs(delta) < 150):
            self.orbit_sign = want
        side = (S.dist or {}) if sensors_fresh(now) else {}
        slide_side = side.get("right" if self.orbit_sign > 0 else "left", 255)
        if slide_side < ORBIT_WALL_IN:                     # v50: orbiting would slide into a wall
            self.wall_mode, self.wall_spins, self.wall_h = True, 0, gyro.yaw + angle
            self.wall_side = "right" if self.orbit_sign > 0 else "left"
            event(f"  shoot: WALL MODE (orbit would hit the wall: {'right' if self.orbit_sign > 0 else 'left'} "
                  f"sensor {slide_side:g} in) - going to kick / spin it off")
            return approach_cmd(b, front), None
        self.state = f"orbiting {'right' if self.orbit_sign > 0 else 'left'} to line up, {goal_txt}"
        return orbit_cmd(b, front, self.orbit_sign), None

def mix_forward_slide(f, s):
    """v64: one mecanum command that drives forward at f and slides at s (+ = right) together.
    Wheel speeds FL = f+s, FR = f-s, RL = f-s, RR = f+s, sent as FORWARD when forward is the bigger
    part, else as STRAFER / STRAFEL (each action has its own fixed wheel directions)."""
    f, s = max(0, int(f)), int(s)
    a = abs(s)
    if f >= a:
        w = [f + s, f - s, f - s, f + s]
        action = "FORWARD"
    elif s > 0:                     # mostly right: STRAFER = FL+, FR-, RL-, RR+
        w = [f + a, a - f, a - f, f + a]
        action = "STRAFER"
    else:                           # mostly left:  STRAFEL = FL-, FR+, RL+, RR-
        w = [a - f, f + a, f + a, a - f]
        action = "STRAFEL"
    top = max(w)
    if top > 255:
        w = [v * 255.0 / top for v in w]
    return action + "," + ",".join(str(int(max(0, v))) for v in w)

def start_full_speed(now):
    """v67: no speed cap for the first KICKOFF_FULL_SPEED_SEC of play / kickoff."""
    S.full_speed_until = now + KICKOFF_FULL_SPEED_SEC
    if gmem is not None:
        gmem.kickoff_axis(now)          # v69: starts facing their goal = the field's direction
    event(f"  kickoff: 100% speed for {KICKOFF_FULL_SPEED_SEC:g} s, then {speed_pct()}%")

class KickoffSlide:
    """v62: at the start of play: slide sideways (no turning) until the ball is straight ahead, so the
    robot sits between the ball and our goal before it drives in - starting a bit off to the side
    can't leave a lane for the other team. Then normal play takes over. step() -> command, or None
    when it's done (ball centered, not seen, or KICKOFF_SLIDE_MAX_SEC up)."""
    def __init__(self, now):
        self.t0 = now
        self.state = "kickoff: sliding to line up with the ball"

    def step(self, now):
        b = live["ball"]
        if now - self.t0 > KICKOFF_SLIDE_MAX_SEC:
            event(f"  kickoff: slide time up ({KICKOFF_SLIDE_MAX_SEC:g} s) - going for the ball")
            return None
        if not b:
            if now - self.t0 > KICKOFF_NO_BALL_SEC:
                event("  kickoff: no ball in front - normal play")
                return None
            self.state = "kickoff: looking for the ball in front"
            return "STOP"
        g, _ = gap_from_table(b, (S.dist or {}).get("front"))
        g = DEFEND_DEFAULT_GAP_IN if g is None else g
        lat = (g + DEFEND_CAMERA_BACK_IN) * float(np.tan(np.radians(b["angle"])))   # in, + = ball to the left
        if abs(lat) <= KICKOFF_CENTER_IN:
            event(f"  kickoff: lined up with the ball ({lat:+.1f} in) - going forward")
            return None
        sp = int(np.clip(DEFEND_MIN_SPEED + DEFEND_GAIN_PER_IN * (abs(lat) - KICKOFF_CENTER_IN),
                         DEFEND_MIN_SPEED, 255))
        # v64: drive forward at the same time, only as fast as still lets the slide finish
        # before the ball: (time to slide the rest) x margin <= (time to reach the ball)
        t_slide = abs(lat) / KICKOFF_SLIDE_IN_S
        room = max(0.0, g - KICKOFF_FINISH_GAP_IN)
        fwd_in_s = room / (t_slide * KICKOFF_MARGIN) if t_slide > 0 else 0.0
        fwd = int(np.clip((fwd_in_s + 0.55) / 0.0727, 0, KICKOFF_FWD_MAX)) if fwd_in_s > 0.5 else 0
        self.state = (f"kickoff: sliding {'left' if lat > 0 else 'right'} + forward {fwd}, "
                      f"ball {lat:+.0f} in sideways, {g:.0f} in out")
        return mix_forward_slide(fwd, sp if lat < 0 else -sp)

class Play(Behavior):
    """Match mode (v37): shoot, then go again, forever (until stop / 12V off). A shot attempt that
    hasn't scored a kick in PLAY_SHOT_SEC starts over fresh (new search, new line-up).
    v62: starts with the kickoff slide (line up with the ball sideways, then go)."""
    name = "play"
    def __init__(self, arg, now):
        super().__init__(arg, now)
        self.inner = None
        self.kicks = 0
        self.kickoff = KickoffSlide(now)
        start_full_speed(now)

    def step(self, now):
        if self.kickoff is not None:
            cmd = self.kickoff.step(now)
            if cmd is not None:
                self.state = self.kickoff.state
                return cmd, None
            self.kickoff = None
        if self.inner is None or now - self.inner.t0 > PLAY_SHOT_SEC:
            if self.inner is not None:
                event(f"  play: no shot in {PLAY_SHOT_SEC:g} s, starting over")
            self.inner = Shoot(None, now)
        cmd, res = self.inner.step(now)
        self.state = f"[{self.kicks} kicks] {self.inner.state}"
        if res:
            if res.startswith("SHOT"):
                self.kicks += 1
            event(f"  play: {res}  ({self.kicks} kicks so far)")
            self.inner = None
        return cmd or "STOP", None

class Defend(Behavior):
    """Penalty defense (v49: strafe only). Placed in our goal box facing the shooter, it ONLY slides
    left / right to stay in front of the ball: no turning, no re-centering, no side limits. Ball not
    seen = stand still. Ball reaches the kicker = kick it away."""
    name = "defend"

    def step(self, now):
        b = live["ball"]
        front = (S.dist or {}).get("front")
        if b and DEFEND_KICK and at_kicker(b, front, live["window_red"])[0] and S.homed and not S.kick_busy:
            kick_done.clear()
            S.kick_busy = ser is not None
            send("KICK", log=False)
            event("  defend: ball at the kicker - KICK it away")
        if not b:
            self.state = "waiting for the ball"
            return "STOP", None
        angle = b["angle"]                                    # + = ball to the left
        g, _ = gap_from_table(b, front)
        g = DEFEND_DEFAULT_GAP_IN if g is None else g
        lat = (g + DEFEND_CAMERA_BACK_IN) * float(np.tan(np.radians(angle)))   # in, + = ball left of us
        if abs(lat) < DEFEND_DEADBAND_IN:
            self.state = f"in front of the ball ({lat:+.1f} in)"
            return "STOP", None
        sp = int(np.clip(DEFEND_MIN_SPEED + DEFEND_GAIN_PER_IN * (abs(lat) - DEFEND_DEADBAND_IN),
                         DEFEND_MIN_SPEED, 255))
        self.state = f"sliding {'left' if lat > 0 else 'right'}: ball {lat:+.0f} in sideways ({g:.0f} in out)"
        return f"{'STRAFEL' if lat > 0 else 'STRAFER'},{sp}", None

class Penalty(Shoot):
    name = "penalty"

class Kickoff(Shoot):
    """v62: the kickoff slide first, then a normal shot."""
    name = "kickoff"
    def __init__(self, arg, now):
        super().__init__(arg, now)
        self.kickoff = KickoffSlide(now)
        start_full_speed(now)

    def step(self, now):
        if self.kickoff is not None:
            cmd = self.kickoff.step(now)
            if cmd is not None:
                self.state = self.kickoff.state
                return cmd, None
            self.kickoff = None
        return super().step(now)

BEHAVIORS = {"search": Search, "approach": Approach, "orbit": Orbit, "turn": Turn, "play": Play,
             "defend": Defend,
             "shoot": Shoot, "penalty": Penalty, "kickoff": Kickoff}

def in_wall_mode(beh):
    """Is this behavior (or play's current shot attempt) in wall mode?"""
    if beh is None:
        return False
    now = time.perf_counter()
    for b in (beh, getattr(beh, "inner", None)):
        if b is not None and (getattr(b, "wall_mode", False) or now < getattr(b, "flick_until", 0.0)):
            return True
    return False

class Runner:
    """Runs the current behavior every front frame (in the camera thread) and sends its commands."""
    def __init__(self):
        self.current = None
        self.result = None
        self.done = threading.Event()
        self.last_cmd, self.last_sent = None, 0.0
        self.thumb = None
        self.stuck = {}
        self.unstick_back_until = self.unstick_until = 0.0
        self.unstick_dir = 1

    def start(self, name, arg):
        self.result = None
        self.done.clear()
        self.last_cmd = None
        S.full_speed_until = 0.0          # v67: only play / kickoff turn the burst on
        self.current = BEHAVIORS[name](arg, time.perf_counter())
        event(f"BEHAVIOR {name} {arg or ''} start")

    def stop(self, why):
        S.full_speed_until = 0.0          # v67: kickoff burst ends with the behavior
        send("STOP")
        if self.current:
            self.result = why
            event(f"BEHAVIOR {self.current.name}: {why}")
        self.current = None
        self.done.set()

    def evade_control(self, beh, now):
        """v51: the Arduino's wall dodging fights wall mode (it keeps sliding the robot away from the
        wall the ball is on): switch it off while in wall mode, back on after."""
        want_off = in_wall_mode(beh)
        if want_off and (not getattr(self, "evade_off", False) or now - getattr(self, "evade_sent", -9) > EVADE_RESEND_SEC):
            if not getattr(self, "evade_off", False):
                event("  Arduino wall dodging OFF (wall mode)")
            send("EVADE,0", log=False)
            self.evade_off, self.evade_sent = True, now
        elif not want_off and getattr(self, "evade_off", False):
            send("EVADE,1", log=False)
            self.evade_off = False
            event("  Arduino wall dodging back ON")

    def check_ball_stuck(self, now):
        """v66/v68: front sensor under BALL_STUCK_IN for BALL_STUCK_FRACTION of the last
        BALL_STUCK_WINDOW_SEC, AND the ball is seen = wedged on the ball. Then: spin toward the side
        (left / right sensor) with more room, a small back-up, then spin the same way again."""
        steps = getattr(self, "bs_steps", [])
        while steps and now >= steps[0][0]:
            steps.pop(0)
        if steps:
            return steps[0][1]
        hist = list(front_long)
        if len(hist) < 5 or hist[-1][0] - hist[0][0] < BALL_STUCK_WINDOW_SEC * 0.9:
            return None                              # not a full window of readings yet
        close = sum(1 for _, d in hist if d < BALL_STUCK_IN) / len(hist)
        ball_seen = live["ball"] is not None or (now - mem.front_seen) < 1.0
        if close < BALL_STUCK_FRACTION or not ball_seen:
            return None
        side = S.dist or {}
        d = 1 if side.get("left", 0) >= side.get("right", 0) else -1    # + = turn left (CCW)
        spin = turn_cmd(d, UNSTICK_SPEED)
        t1 = now + BALL_STUCK_SPIN_SEC
        t2 = t1 + BALL_STUCK_BACK_SEC
        t3 = t2 + BALL_STUCK_SPIN_SEC
        self.bs_steps = [(t1, spin), (t2, f"BACK,{UNSTICK_SPEED}"), (t3, spin)]
        front_long.clear()                           # needs another full window to trigger again
        event(f"  BALL STUCK: front under {BALL_STUCK_IN:g} in for {100 * close:.0f}% of "
              f"{BALL_STUCK_WINDOW_SEC:g} s with the ball in front - spin {'left' if d > 0 else 'right'}, "
              f"back up, spin again (L {side.get('left', '?')} / R {side.get('right', '?')})")
        return spin

    def check_stuck(self, now):
        """Told to move but the view frozen -> (command) while backing up / turning, else None."""
        if now < self.unstick_back_until:
            return f"BACK,{UNSTICK_SPEED}"
        if now < self.unstick_until:
            return turn_cmd(self.unstick_dir, UNSTICK_SPEED)
        moving = bool(self.last_cmd) and not self.last_cmd.startswith("STOP")
        at_ball = at_kicker(live["ball"], (S.dist or {}).get("front"), live["window_red"])[0]
        if not moving or at_ball or not sensors_fresh(now):    # ball at the front: the behavior's job
            self.stuck = {}
            return None
        close = min(S.dist.values()) < MIN_DISTANCE
        frozen = view_frozen_for(self.stuck, now)
        if frozen < (STUCK_SEC if close else STUCK_NO_SENSOR_SEC):
            return None
        d = S.dist
        back_clear = d["back"] >= MIN_DISTANCE
        self.unstick_dir = -1 if d["left"] < d["right"] else 1          # away from the nearer side
        self.unstick_back_until = now + (UNSTICK_BACK_SEC if back_clear else 0.0)
        self.unstick_until = self.unstick_back_until + UNSTICK_TURN_SEC
        self.stuck = {}
        near = ", ".join(f"{k} {v:g}" for k, v in d.items() if v < MIN_DISTANCE) or "no sensor close"
        event(f"  STUCK: view frozen {frozen:.1f} s ({near}): "
              + ("backing up, then " if back_clear else "") + f"turning {'left' if self.unstick_dir > 0 else 'right'}")
        return self.check_stuck(now)

    def update(self, now):
        f = S.front_raw
        if f is not None:
            self.thumb = cv2.cvtColor(cv2.resize(f, (32, 18), interpolation=cv2.INTER_AREA),
                                      cv2.COLOR_BGR2GRAY).astype(np.int16)
        beh = self.current
        self.evade_control(beh, now)
        if beh is None:
            return
        stuck_cmd = self.check_ball_stuck(now)          # v66: wedged on the ball (front sensor + ball)
        if stuck_cmd:
            if stuck_cmd != self.last_cmd or now - self.last_sent > RESEND_SEC:
                send(stuck_cmd, log=False)
                self.last_cmd, self.last_sent = stuck_cmd, now
            return
        unstick = None if in_wall_mode(beh) else self.check_stuck(now)   # v51: wall mode works the wall itself
        if unstick:
            if unstick != self.last_cmd or now - self.last_sent > RESEND_SEC:
                send(unstick, log=False)
                self.last_cmd, self.last_sent = unstick, now
            return
        if beh.timed_out(now):
            self.stop(f"TIMED OUT after {BEHAVE_TIMEOUT_SEC[beh.name]:g} s ({beh.state})")
            return
        cmd, result = beh.step(now)
        if result:
            self.stop(result)
            return
        if cmd and (cmd != self.last_cmd or now - self.last_sent > RESEND_SEC):
            if cmd != self.last_cmd:
                event(f"  {beh.name}: {cmd}  ({beh.state})", show=False)
            send(cmd, log=False)
            self.last_cmd, self.last_sent = cmd, now

runner = Runner() if args.mode == "behave" else None

# =====================================================================
#                              WEB PAGE
# =====================================================================
class Stream:
    """One MJPEG stream. Encoding runs in its own thread and only while someone watches."""
    def __init__(self):
        self.clients, self.jpeg, self.last = 0, None, 0.0
        self._frame, self._ready = None, threading.Event()
        threading.Thread(target=self._encode, daemon=True).start()

    def due(self, now):
        return self.clients > 0 and now - self.last >= 1.0 / STREAM_FPS

    def submit(self, frame, now):
        self.last, self._frame = now, frame
        self._ready.set()

    def _encode(self):
        while True:
            self._ready.wait()
            self._ready.clear()
            frame, self._frame = self._frame, None
            if frame is not None:
                ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
                if ok:
                    self.jpeg = buf.tobytes()

    def response(self):
        def gen():
            self.clients += 1
            try:
                while True:
                    if self.jpeg is None:
                        time.sleep(0.05)
                        continue
                    yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + self.jpeg + b"\r\n"
                    time.sleep(1.0 / STREAM_FPS)
            finally:
                self.clients -= 1
        return Response(gen(), mimetype="multipart/x-mixed-replace; boundary=frame")

front_stream, rear_stream = Stream(), Stream()
app = Flask(__name__)
logging.getLogger("werkzeug").setLevel(logging.ERROR)     # no line per request in the terminal

INDEX_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Robot</title>
<style>body{margin:0;padding:12px;background:#111;color:#ddd;font:14px monospace}
img{width:100%;max-width:960px;display:block;margin-bottom:8px;background:#000}
h3{margin:6px 0}#s{white-space:pre;margin-bottom:8px}</style></head><body>
<div id="s">connecting...</div>
<h3>FRONT</h3><img data-src="/video" src="/video" onerror="this.dataset.waiting=1">
<h3>REAR</h3><img data-src="/video_rear" src="/video_rear" onerror="this.dataset.waiting=1">
<script>
// When the robot program stops, ask again only every 2, 4, 8 ... 30 s (keeps the SSH window quiet)
let fails = 0;
async function poll() {
  try {
    const r = await fetch('/status', {cache: 'no-store'});
    const s = await r.json();
    document.getElementById('s').textContent = s.text;
    if (fails > 0) document.querySelectorAll('img').forEach(i => {
      delete i.dataset.waiting; i.src = i.dataset.src + '?t=' + Date.now(); });
    fails = 0; setTimeout(poll, 500);
  } catch (e) {
    fails++; document.getElementById('s').textContent = 'robot program not answering';
    setTimeout(poll, Math.min(30000, 2000 * 2 ** Math.min(fails, 4)));
  }
}
poll();
</script></body></html>"""

COLORS_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Robot colors</title>
<style>body{margin:0;padding:12px;background:#111;color:#ddd;font:14px monospace}
img{width:100%;max-width:960px;display:block;margin-bottom:8px;background:#000;cursor:crosshair}
h3{margin:6px 0}#s,#m{white-space:pre;margin-bottom:8px}#m{color:#ff0}
button{font:14px monospace;margin:2px;padding:6px 10px}</style></head><body>
<div>Target: <button onclick="cmd('ball')">Ball</button><button onclick="cmd('green')">Green card</button>
<button onclick="cmd('purple')">Purple card</button><button onclick="cmd('goalbox')">Goal box</button>
&nbsp; <button onclick="cmd('undo')">Undo click</button><button onclick="cmd('clear')">Clear target</button>
<button onclick="cmd('save')">SAVE</button><button onclick="cmd('save_add')">SAVE + keep old</button>
&nbsp; <button onclick="cmd('count_start')">Start false-alarm count</button><button onclick="cmd('count_stop')">Stop count</button></div>
<div id="m">Pick a target, then click on it in either picture (several clicks, near and far).</div>
<div id="s">connecting...</div>
<h3>FRONT</h3><img id="front" data-src="/video" src="/video" onerror="this.dataset.waiting=1">
<h3>REAR</h3><img id="rear" data-src="/video_rear" src="/video_rear" onerror="this.dataset.waiting=1">
<script>
function show(t) { document.getElementById('m').textContent = t; }
function cmd(c) { fetch('/cmd?c=' + c).then(r => r.text()).then(show).catch(() => show('no answer')); }
for (const cam of ['front', 'rear']) {
  const img = document.getElementById(cam);
  img.addEventListener('click', e => {
    const r = img.getBoundingClientRect();
    const fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
    fetch(`/click?cam=${cam}&x=${fx}&y=${fy}`).then(r => r.text()).then(show).catch(() => show('no answer'));
  });
}
let fails = 0;
async function poll() {
  try {
    const r = await fetch('/status', {cache: 'no-store'});
    const s = await r.json();
    document.getElementById('s').textContent = s.text;
    if (fails > 0) document.querySelectorAll('img').forEach(i => {
      delete i.dataset.waiting; i.src = i.dataset.src + '?t=' + Date.now(); });
    fails = 0; setTimeout(poll, 500);
  } catch (e) {
    fails++; document.getElementById('s').textContent = 'robot program not answering';
    setTimeout(poll, Math.min(30000, 2000 * 2 ** Math.min(fails, 4)));
  }
}
poll();
</script></body></html>"""

@app.route("/")
def index():
    return COLORS_HTML if tool else INDEX_HTML

@app.route("/click")
def click():
    from flask import request
    if not tool:
        return "not in colors mode"
    try:
        cam = request.args["cam"]
        fx, fy = float(request.args["x"]), float(request.args["y"])
    except (KeyError, ValueError):
        return "bad click"
    return tool.click(cam if cam in CAMS else "front", fx, fy)

@app.route("/cmd")
def cmd_route():
    from flask import request
    return tool.command(request.args.get("c", "")) if tool else "not in colors mode"

@app.route("/video")
def video():
    return front_stream.response()

@app.route("/video_rear")
def video_rear():
    return rear_stream.response()

@app.route("/status")
def status():
    return jsonify({"text": "\n".join(status_lines() + (tool.lines() if tool else []))})

@app.route("/favicon.ico")
def favicon():
    return "", 204

def run_web():
    try:
        app.run(host=WEB_HOST, port=WEB_PORT, threaded=True)
    except (OSError, SystemExit) as e:
        print(f"WARNING: web page could not start on port {WEB_PORT} ({e or 'port in use'}). "
              f"Another copy running? Check: sudo ss -ltnp | grep {WEB_PORT}")

# =====================================================================
#                          STATUS + DRAWING
# =====================================================================
def dist_text():
    if S.dist is None:
        return "Dist: no reports yet"
    age = time.perf_counter() - S.dist_time
    vals = "  ".join(f"{k[0].upper()} {S.dist[k]:g}" for k in SENSOR_ORDER)
    return f"Dist: {vals}   ({S.d_rate:.1f}/s{', STALE' if age > 0.5 else ''})"

def sw_text(v):
    return "no report" if v is None else ("ON" if v else "off")

def status_lines():
    team = f"{S.team_raw} = {TEAM_NAMES.get(S.team_raw, '?')}" if S.team_raw else "no report"
    power = "no report" if S.power is None else ("ON" if S.power else "OFF")
    if S.power_volts:
        power += f" ({S.power_volts:.1f} V)"
    kicker = "busy" if S.kick_busy else ("homed" if S.homed else "not homed")
    return [f"{VERSION}  mode {args.mode}  Arduino {S.arduino}",
            dist_text(),
            f"12V power: {power}   Team switch: {team}   Kicker: {kicker}   "
            f"Play: {sw_text(S.play_sw)}   Defend: {sw_text(S.defend_sw)}",
            f"Front {S.front_fps:.0f} fps   Rear {S.rear_fps:.0f} fps ({S.rear_status})   "
            f"Unknown Arduino lines: {S.unknown_lines}",
            f"Last command: {S.last_cmd}"]

def draw_panel(img, lines):
    h = 22 * len(lines) + 10
    w = 10 + max(cv2.getTextSize(t, FONT, 0.5, 1)[0][0] for t in lines)
    roi = img[0:h, 0:min(w, img.shape[1])]
    roi[:] = (roi * 0.4).astype(np.uint8)
    for i, t in enumerate(lines):
        cv2.putText(img, t, (6, 20 + 22 * i), FONT, 0.5, (255, 255, 255), 1, cv2.LINE_AA)

def draw_center_lines(img):
    """A thin center line (handy for step 0.5: which card is left of the goal)."""
    cv2.line(img, (IMAGE_W // 2, 0), (IMAGE_W // 2, IMAGE_H), (0, 200, 255), 1)

def count_false(cam, frame, results):
    """False-alarm count: a frame counts as a hit for every target with any blob."""
    tool.frames[cam] += 1
    for t, (_, bl, _rej) in results.items():
        if bl:
            tool.hits[(cam, t)] += 1
            if tool.snaps[(cam, t)] < FALSE_SNAPS:
                tool.snaps[(cam, t)] += 1
                img = frame.copy()
                draw_detections(img, {t: results[t]})
                path = os.path.join(LOG_DIR, f"{run_name}_false_{cam}_{t}_{tool.snaps[(cam, t)]}.jpg")
                cv2.imwrite(path, img)
                event(f"false {t} in {cam} camera: saved {os.path.basename(path)}", show=False)

def draw_measure(img):
    """Measure mode overlay: the ball box, kicker window and the numbers being recorded."""
    x0, y0, x1, y1 = KICK_WINDOW
    cv2.rectangle(img, (x0, y0), (x1 - 1, y1 - 1), (0, 0, 255), 1)
    b = live["ball"]
    d = S.dist or {}
    if runner is not None:
        beh = runner.current
        title = f"BEHAVE: {beh.name} - {beh.state}" if beh else "BEHAVE: idle"
    elif kickauto:
        title = "KICKAUTO" + ((" ARMED" + (" + DRIVING" if kickauto.driving else "")) if kickauto.armed else "")
    else:
        title = "MEASURE" + ("   RECORDING..." if time.perf_counter() < recorder.until else "")
    lines = [f"{title} ({args.where})",
             f"front sensor {d.get('front', '?')} in   red in kicker window {live['window_red']} px"]
    front = d.get("front")
    if b:
        x, y, w, h = b["box"]
        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 255), 2)
        gap, how = gap_from_table(b, front)
        lines.append(f"ball: width {b['w']}, top row {b['top']}, center x {b['cx']:.0f}"
                     f"{' (cut off)' if b['touching'] else ''}, angle {b['angle']:+.1f} deg")
        lines.append(f"gap: {gap:.1f} in ({how})" if gap is not None else f"gap: ? ({how})")
    else:
        lines.append("ball: not seen")
    if runner is not None:
        now = time.perf_counter()
        bearing = mem.ball_bearing(now)
        rear = f"rear ball at {mem.rear['bearing']:+.0f} deg" if mem.rear else "rear: no ball"
        lines.append(f"heading {gyro.yaw:+.0f} deg ({gyro.skipped} skipped)   remembered ball "
                     + (f"{bearing:+.0f} deg ({mem.ball_src})" if bearing is not None else "-") + f"   {rear}")
        lines.append(gmem.text(now) + ("   COMMIT ok" if commit_ok(now) else "")
                     + ("   OUR GOAL AHEAD" if own_goal_ahead(now) else ""))
    yes, rule = at_kicker(b, front, live["window_red"])
    draw_panel(img, lines)
    text = f"AT KICKER ({rule})" if yes else "not at kicker"
    cv2.putText(img, text, (10, IMAGE_H - 50), FONT, 1.0, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(img, text, (10, IMAGE_H - 50), FONT, 1.0, (0, 255, 0) if yes else (180, 180, 180), 2, cv2.LINE_AA)

def camera_loop(front, rear):
    last, last_count = None, 0.0
    while S.running:
        frame = front.capture_array() if front is not None else np.zeros((IMAGE_H, IMAGE_W, 3), np.uint8)
        if front is None:
            time.sleep(1 / 30)
        rear_frame = rear.frame if rear is not None else None
        S.front_raw, S.rear_raw = frame, rear_frame
        if gyro is not None:
            gyro.update(frame, time.perf_counter())
        now = time.perf_counter()
        if last is not None:
            S.front_fps = 0.9 * S.front_fps + 0.1 / max(now - last, 1e-3)
        last = now
        if recorder is not None:
            hsv_f = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            live["ball"], live["window_red"] = front_ball(hsv_f), kick_window_red(hsv_f)
            update_top_rate(now, live["ball"])
            recorder.add(now, live["ball"], live["window_red"])
            if kickauto is not None:
                kickauto.update(now)
            if args.mode in ("measure", "behave"):
                goal_live["front"] = (find_cards(hsv_f, "front"), find_goal_box(hsv_f, "front", live["ball"]))
                if rear_frame is not None and id(rear_frame) != getattr(camera_loop, "rear_id", None):
                    camera_loop.rear_id = id(rear_frame)
                    hsv_r = cv2.cvtColor(rear_frame, cv2.COLOR_BGR2HSV)
                    goal_live["rear"] = (find_cards(hsv_r, "rear"), find_goal_box(hsv_r, "rear"))
            if runner is not None:
                try:
                    mem.update(now, rear_frame)
                    gmem.update(now)
                    runner.update(now)
                    kicker_refresh(now)
                except Exception as e:       # v35: never let one bad frame kill the camera thread
                    import traceback
                    if now - getattr(camera_loop, "last_err", -9) > 2.0:
                        camera_loop.last_err = now
                        event(f"ERROR in behavior update: {e!r} (robot stopped)")
                        traceback.print_exc()
                    if runner.current is not None:
                        runner.stop(f"error: {e!r}")
                    send("STOP", log=False)
        counting = bool(tool and tool.counting and now - last_count >= 1.0 / DETECT_HZ)
        if counting:
            last_count = now
        targets = COLOR_TARGETS if (counting or not tool) else (tool.target,)
        for cam, img_raw, stream in (("front", frame, front_stream), ("rear", rear_frame, rear_stream)):
            due = stream.due(now)
            if img_raw is None:
                if due and cam == "rear":
                    img = np.zeros((IMAGE_H, IMAGE_W, 3), np.uint8)
                    cv2.putText(img, f"REAR CAMERA: {S.rear_status}", (20, IMAGE_H // 2), FONT, 0.8, (0, 0, 255), 2)
                    stream.submit(img, now)
                continue
            if not (due or counting):
                continue
            hsv = cv2.cvtColor(img_raw, cv2.COLOR_BGR2HSV)
            results = detect(hsv, cam, COLOR_TARGETS if counting else targets)
            if counting:
                count_false(cam, img_raw, results)
            if due:
                img = img_raw.copy()
                shown = {t: results[t] for t in targets if t in results}
                det_lines = draw_detections(img, shown, tint=tool.target if tool else None)
                draw_center_lines(img)
                if recorder is not None and args.mode in ("measure", "behave"):
                    draw_goal(img, *goal_live[cam], cam)
                if recorder is not None and cam == "front":
                    draw_measure(img)
                    stream.submit(img, now)
                    continue
                if tool:
                    draw_footer(img, [f"{cam.upper()}  {TARGET_LABEL[tool.target]}"] + det_lines)
                elif cam == "front":
                    draw_panel(img, status_lines())
                    if det_lines:
                        draw_footer(img, det_lines)
                else:
                    draw_panel(img, [f"REAR  {S.rear_fps:.0f} fps"])
                    if det_lines:
                        draw_footer(img, det_lines)
                stream.submit(img, now)

def log_loop():
    """10 rows a second into the run's CSV."""
    path = os.path.join(LOG_DIR, run_name + ".csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "mode", "front", "back", "left", "right", "dist_age", "d_rate", "power",
                    "team", "homed", "kick_busy", "last_cmd", "front_fps", "rear_fps"])
        while S.running:
            now = time.perf_counter()
            d = S.dist or {}
            age = "" if S.dist_time is None else f"{now - S.dist_time:.2f}"
            w.writerow([f"{now - start_time:.2f}", args.mode] + [d.get(k, "") for k in SENSOR_ORDER]
                       + [age, f"{S.d_rate:.1f}", S.power, S.team_raw, S.homed, S.kick_busy, S.last_cmd,
                          f"{S.front_fps:.1f}", f"{S.rear_fps:.1f}"])
            f.flush()
            time.sleep(1.0 / LOG_HZ)

# =====================================================================
#                                MODES
# =====================================================================
def power_ok():
    if ser is None:
        return True                 # dry run
    if S.power:
        return True
    print("  12V motor power is " + ("OFF" if S.power is False else "not reported yet")
          + ": switch it on first.")
    return False

MEASURE_HELP = """
MEASURE commands (each records the front camera for 2 s; hold still):
  ball <gap>              2.1: ball straight ahead, <gap> in from the kicker face to the ball
                          (do 0, 6, 12, 24, 48, 96)
  kicker <shift>          2.2: ball touching the kicker, shifted <shift> in (L2, C, R2 = 2 in left,
                          centered, 2 in right)
  check <gap> <angle>     2.5: ball at a taped spot; prints measured vs table (angle + = left)
  layout                  0.5: robot in OUR goal box facing THEIR goal: reads which color is on the
                          left of each goal (front = theirs, rear = ours) for the current team
  goal <in>               2.3/2.4: facing the goal's middle, <in> from the kicker face to the goal
                          line: records the cards (top and bottom) and the goal box
  goalrear <in>           the same with the rear camera (robot facing away; <in> from the back bumper)
  list                    show the rows recorded so far (and the width model)
  model                   show the width model and how well it fits each row
  undo                    remove the last row
  note <text>             line in the events log
  q                       quit
"""

def record():
    """Record MEASURE_SEC of front readings; returns medians or None if the ball wasn't seen."""
    recorder.start()
    recorder.done.wait(MEASURE_SEC + 3)
    balls = [b for b, _, _ in recorder.samples if b]
    reds = [r for _, r, _ in recorder.samples]
    fronts = [f for _, _, f in recorder.samples if f is not None]
    if not recorder.samples:
        print("  no camera frames: is the front camera running?")
        return None
    seen = len(balls) / len(recorder.samples)
    row = {"window_red": int(np.median(reds)), "front_sensor": float(np.median(fronts)) if fronts else None,
           "seen": round(seen, 2), "n": len(recorder.samples)}
    if len(balls) < 0.5 * len(recorder.samples):
        print(f"  ball seen in only {seen:.0%} of frames: not recorded. Check the colors / view.")
        return None
    for k in ("bottom", "top", "cx", "w", "h", "area", "angle"):
        row[k] = round(float(np.median([b[k] for b in balls])), 1)
    row["touching"] = sum(b["touching"] for b in balls) > len(balls) / 2
    return row

def add_row(name, row):
    tables = calib.setdefault("tables", {}).setdefault(args.where, {})
    tables.setdefault(name, []).append(row)
    save_calibration(calib)
    event(f"{name} row saved: {row}", show=False)

def record_goal(cam):
    """2 s of the camera's cards + goal box; medians of what was seen at least half the time."""
    samples = []
    t_end = time.perf_counter() + MEASURE_SEC
    while time.perf_counter() < t_end:
        samples.append(goal_live[cam])
        time.sleep(1.0 / 15)
    n = len(samples)
    row = {"n": n, "cards": {}}
    for key in (("green", "top"), ("purple", "top"), ("green", "bottom"), ("purple", "bottom")):
        seen = [c[key] for c, _ in samples if key in c]
        if len(seen) >= n / 2:
            row["cards"][f"{key[0]}_{key[1]}"] = {k: round(float(np.median([c[k] for c in seen])), 1)
                                                  for k in ("cx", "cy", "w", "h")}
    boxes = [b for _, b in samples if b]
    if len(boxes) >= n / 2:
        row["box"] = {k: round(float(np.median([b[k] for b in boxes])), 1) for k in ("x0", "x1", "top", "bottom")}
    readings = [goal_reading(c) for c, _ in samples]
    lefts = [r["left"] for r in readings if r and "left" in r]
    if lefts:
        row["left"] = max(set(lefts), key=lefts.count)
    return row

def describe_goal_row(row):
    parts = [f"{k} at ({v['cx']:.0f},{v['cy']:.0f}) {v['w']:.0f}x{v['h']:.0f}" for k, v in row["cards"].items()]
    if "box" in row:
        b = row["box"]
        parts.append(f"goal box x {b['x0']:.0f}-{b['x1']:.0f}, rows {b['top']:.0f}-{b['bottom']:.0f}")
    if "left" in row:
        parts.append(f"{row['left']} on the left")
    return "; ".join(parts) if parts else "NOTHING seen (check the field colors)"

def run_measure():
    print(MEASURE_HELP)
    print_model()
    last = None
    while True:
        try:
            raw = input("measure> ").strip()
        except EOFError:
            return
        words = raw.lower().split()
        if not words:
            continue
        if words[0] in ("q", "quit", "exit"):
            return
        if words[0] == "note":
            event(f"NOTE: {raw[4:].strip()}")
            continue
        if words[0] == "list":
            for name in ("ball_front", "kicker", "checks", "goal_front", "goal_rear"):
                for r in table_rows(name):
                    print(f"  {name}: {r}")
            print_model()
            continue
        if words[0] == "model":
            print_model()
            continue
        if words[0] == "undo":
            if last and calib.get("tables", {}).get(args.where, {}).get(last):
                gone = calib["tables"][args.where][last].pop()
                save_calibration(calib)
                print(f"  removed {last}: {gone}")
                last = None
            else:
                print("  nothing to undo")
            continue
        if words[0] == "layout":
            team = team_now()
            print(f"  reading both goals for the {team} team (2 s)...")
            front, rear = record_goal("front"), record_goal("rear")
            theirs, ours = front.get("left"), rear.get("left")
            print(f"  front (their goal): {theirs or 'no green+purple pair seen'};  "
                  f"rear (our goal): {ours or 'no green+purple pair seen'}")
            if theirs:
                layouts = calib.setdefault("notes", {}).setdefault("layout", {})
                other = "yellow" if team == "orange" else "orange"
                ours = ours or ("purple" if theirs == "green" else "green")
                layouts[team] = {"theirs_left": theirs, "ours_left": ours}
                layouts[other] = {"theirs_left": ours, "ours_left": theirs}    # the other team: goals swap
                save_calibration(calib)
                event(f"LAYOUT saved: {layouts}")
            continue
        if words[0] in ("goal", "goalrear") and len(words) == 2:
            try:
                dist = float(words[1])
            except ValueError:
                print("  e.g.  goal 48")
                continue
            cam = "front" if words[0] == "goal" else "rear"
            print(f"  recording the goal with the {cam} camera at {dist:g} in ...")
            row = record_goal(cam)
            row["dist"] = dist
            add_row(f"goal_{cam}", row)
            last = f"goal_{cam}"
            print(f"  saved: {describe_goal_row(row)}")
            continue
        try:
            if words[0] == "ball" and len(words) == 2:
                gap = float(words[1])
                print(f"  recording ball at {gap:g} in ...")
                row = record()
                if row:
                    row.update(gap=gap, angle_set=0)
                    add_row("ball_front", row)
                    last = "ball_front"
                    print(f"  saved: bottom row {row['bottom']}{' (cut off)' if row['touching'] else ''}, "
                          f"width {row['w']}, front sensor {row['front_sensor']}, red in window {row['window_red']} px")
                continue
            if words[0] == "kicker" and len(words) == 2:
                shift = words[1].upper()
                print(f"  recording ball at the kicker, {shift} ...")
                row = record()
                if row:
                    row["shift"] = shift
                    add_row("kicker", row)
                    last = "kicker"
                    yes, rule = at_kicker({"touching": row["touching"], "top": row["top"], "cx": row["cx"]},
                                          row["front_sensor"], row["window_red"])
                    print(f"  saved: front sensor {row['front_sensor']}, red in window {row['window_red']} px, "
                          f"box top {row['top']} center x {row['cx']}   -> "
                          + (f"AT KICKER ({rule})" if yes else "NOT at kicker"))
                continue
            if words[0] == "check" and len(words) == 3:
                gap, angle = float(words[1]), float(words[2])
                print(f"  checking ball at {gap:g} in, {angle:+g} deg ...")
                row = record()
                if row:
                    ball = {"touching": row["touching"], "w": row["w"], "h": row["h"], "angle": row["angle"]}
                    est, how = gap_from_table(ball, row["front_sensor"])
                    row.update(gap=gap, angle_set=angle, gap_est=None if est is None else round(est, 1))
                    add_row("checks", row)
                    last = "checks"
                    if est is None:
                        print(f"  no gap estimate: {how}")
                    else:
                        err = est - gap
                        ok = abs(err) <= max(2.0, 0.10 * gap)
                        print(f"  gap: measured {est:.1f} in ({how}) vs taped {gap:g} ({err:+.1f})   "
                              f"angle: {row['angle']:+.1f} vs {angle:+g} deg   {'PASS' if ok and abs(row['angle'] - angle) <= 5 else 'off'}")
                continue
        except ValueError:
            pass
        print("  didn't understand that: type one of the commands above")

KICKAUTO_HELP = """
KICKAUTO commands (12V on; watch the AT KICKER text on the front picture):
  arm            robot stays still; kicks by itself the first time something is AT KICKER (4.4:
                 hold a box or your shoe at the kicker -> must NOT kick; then the ball -> kicks)
  go <speed>     drive straight forward at <speed> until the ball is AT KICKER, then kick and stop
                 (4.3: ball about 4 ft straight ahead; stops after 3 s or if the ball is lost)
  stop           disarm and stop the motors
  h              home the kicker
  note <text>    line in the events log, e.g.  note go 255 #1: connected, went straight
  q              quit
"""

def run_kickauto():
    print(KICKAUTO_HELP)
    send("POWER", log=False)
    time.sleep(0.5)
    apply_saved_kicker()
    home_kicker()
    while True:
        try:
            raw = input("kickauto> ").strip()
        except EOFError:
            return
        words = raw.lower().split()
        if not words:
            continue
        if words[0] in ("q", "quit", "exit"):
            return
        if words[0] == "note":
            event(f"NOTE: {raw[4:].strip()}")
        elif words[0] == "h":
            home_kicker(force=True)
        elif words[0] == "stop":
            kickauto.disarm("disarmed by hand")
            send("STOP")
        elif words[0] == "arm":
            if not S.homed and ser is not None:
                print("  kicker not homed: press h first")
                continue
            kickauto.arm()
            print("  ARMED: kicks the moment something is AT KICKER (type stop to disarm)")
        elif words[0] == "go" and len(words) == 2 and words[1].isdigit():
            if not S.homed and ser is not None:
                print("  kicker not homed: press h first")
                continue
            if not power_ok():
                continue
            if live["ball"] is None:
                print("  the front camera doesn't see the ball: not going")
                continue
            kickauto.go(max(0, min(255, int(words[1]))))
        else:
            print("  commands: arm, go <speed>, stop, h, note <text>, q")

BEHAVE_HELP = """
BEHAVE commands (12V on, 3+ ft clear around the robot and the ball):
  search            turn until the ball is centered in front (uses the rear camera too)
  approach          curve onto the ball and STOP when it's at the kicker
  approach kick     same, but kick when it gets there
  orbit 180         circle the ball (gap ~10 in) until the robot has turned 180 deg; -180 = other way
  speed 80          top motor speed in % (all behaviors; saved). speed = show
  kicktop 322       row of the ball's top when it touches the kicker (saved)
  kicklead 200      ms of lead: kicks when gap <= speed x lead (bigger = earlier; saved)
  turn 90           turn in place 90 deg left (-90 = right), measured by the camera
  defend            penalty defense: only slides left/right to stay in front of the ball
  play              play by itself: shoot, then again, until  stop  (or start with --play)
  shoot             find the ball, line it up with THEIR goal, kick (commits near their goal box)
  penalty           the same with the 15 s penalty limit (robot at the middle of our goal box)
  kickoff           the same, from our goal box at any heading
  stop              stop whatever is running
  h                 home the kicker (needed before approach kick)
  note <text>       line in the events log
  q                 quit
"""

def kicker_refresh(now):
    """v37: no kick for KICK_REFRESH_SEC -> one kick cycle so the latch is re-set (a strong spring makes
    the servo creep off and the next kick is lost). Not with the ball near the kicker."""
    if not KICK_REFRESH_ON or ser is None or not S.power or not S.homed or S.kick_busy \
            or now - S.last_kick < KICK_REFRESH_SEC:
        return
    b = live["ball"]
    if b:
        g, _ = gap_from_table(b, (S.dist or {}).get("front"))
        if g is None or g < KICK_REFRESH_CLEAR_IN:
            return                       # ball close (or can't tell): wait
    kick_done.clear()
    S.kick_busy = True
    send("KICK", log=False)
    event(f"  kicker refresh (no kick for {KICK_REFRESH_SEC:g} s)")

def auto_wanted():
    """What the switches ask for (v42): None, "play" or "defend". Needs the 12V on.
    DEFEND wins over PLAY. --play acts like the play switch stuck ON."""
    if not (S.power or ser is None):
        return None
    if S.defend_sw:
        return "defend"
    if S.play_sw or args.play:
        return "play"
    return None

def play_supervisor():
    """v42: follows the 12V, PLAY and DEFEND switches. It only acts when what they ask for CHANGES,
    and only stops behaviors it started itself - so with both switches off, testing by hand is
    untouched, and typing  stop  during auto play sticks until a switch (or the 12V) is flipped."""
    was = None
    while True:
        time.sleep(0.2)
        want = auto_wanted()
        if want == was:
            continue
        cur = runner.current
        if was and cur is not None and getattr(cur, "auto", False):
            runner.stop(f"switches: {want or 'off'}")
        if want:
            time.sleep(0.5)                                    # let the power / switch settle
            if auto_wanted() != want:
                continue                                       # changed again: next loop handles it
            event(f"AUTO: {want.upper()} (12V on, {'DEFEND' if want == 'defend' else 'PLAY'} switch"
                  + (" / --play" if args.play and want == "play" else "") + ") - homing the kicker")
            if not (ser is None or S.homed or home_kicker()):
                event("AUTO: kicker didn't home - starting anyway")
            runner.start(want, None)
            if runner.current is not None:
                runner.current.auto = True
        was = want

def run_behave():
    print(BEHAVE_HELP)
    send("POWER", log=False)
    send("SWITCHES", log=False)
    time.sleep(0.5)
    apply_saved_kicker()
    gyro.start()                       # runs for the whole session
    print("SWITCHES: 12V on + PLAY switch = play by itself, + DEFEND switch = penalty defense."
          + ("  (--play: plays with the PLAY switch off too)" if args.play else "")
          + "  Both off = test by hand as usual.\n")
    threading.Thread(target=play_supervisor, daemon=True).start()
    while True:
        try:
            raw = input("behave> ").strip()
        except EOFError:
            if not sys.stdin.isatty():  # v41/v42: started at boot (no keyboard): the switches run it
                print("no keyboard (autostart): the 12V / PLAY / DEFEND switches run the robot")
                while True:
                    time.sleep(3600)
            return
        words = raw.lower().split()
        if not words:
            continue
        if words[0] in ("q", "quit", "exit"):
            runner.stop("quit")
            return
        if words[0] == "note":
            event(f"NOTE: {raw[4:].strip()}")
        elif words[0] == "stop":
            runner.stop("stopped by hand")
        elif words[0] == "h":
            home_kicker(force=True)
        elif words[0] == "speed":
            if len(words) == 2 and words[1].isdigit() and 40 <= int(words[1]) <= 100:
                calib.setdefault("drive", {})["speed_pct"] = int(words[1])
                save_calibration(calib)
                event(f"SPEED saved: top speed {int(words[1])}% ({round(2.55 * int(words[1]))} of 255)")
            else:
                print(f"  now {speed_pct()}%.  e.g.  speed 80   (40-100; % of full motor speed, behave mode)")
        elif words[0] in ("kicktop", "kicklead"):
            key, lo, hi = ("hit_row", 280, 359) if words[0] == "kicktop" else ("lead_ms", 0, 600)
            if len(words) == 2 and words[1].isdigit() and lo <= int(words[1]) <= hi:
                calib.setdefault("kicker", {}).setdefault(key, {})[args.where] = int(words[1])
                save_calibration(calib)
                event(f"{words[0].upper()} saved: {int(words[1])} ({args.where})   "
                      f"[hit row {kick_top_min()}, lead {kick_lead() * 1000:.0f} ms]")
            else:
                print(f"  hit row {kick_top_min()}, lead {kick_lead() * 1000:.0f} ms.  e.g.  kicktop 322  "
                      "(row of the ball's top when it's touching the kicker)   kicklead 250  (bigger = earlier)")
        elif words[0] in BEHAVIORS:
            if not power_ok():
                continue
            arg = words[1] if len(words) > 1 else None
            if words[0] == "approach" and arg is not None:
                arg = "kick" if arg.startswith("kick") else None
            if words[0] in ("orbit", "turn") and arg is not None:
                try:
                    float(arg)
                except ValueError:
                    print("  e.g.  orbit 180   turn -90")
                    continue
            if words[0] in ("shoot", "penalty", "kickoff", "play", "defend") and not S.homed and ser is not None:
                if not home_kicker():
                    continue
            runner.start(words[0], arg)     # runs in the background: type  stop  any time
        else:
            print("  commands: play, kicktop <row>, kicklead <ms>, search, approach [kick], orbit <deg>, turn <deg>, shoot, penalty, kickoff, stop, h, note <text>, q")

def run_colors():
    print(f"\nCOLORS ({args.where}): open http://localhost:{WEB_PORT}, pick a target, click on it in the "
          "pictures, check the live mask, press SAVE. Ctrl+C here when done.\n")
    while True:
        time.sleep(1.0)

def run_monitor():
    print("\nMONITOR: nothing is sent except status requests. One line a second below; "
          "the web page shows it live. Ctrl+C to stop.\n")
    send("TEAM", log=False)
    send("POWER", log=False)
    while True:
        time.sleep(1.0)
        print(f"{dist_text()} | 12V {'?' if S.power is None else ('ON' if S.power else 'OFF')} | "
              f"team {S.team_raw or '?'} | front {S.front_fps:.0f} fps, rear {S.rear_fps:.0f} fps | "
              f"unknown lines {S.unknown_lines}")

last_move = None   # the newest motion row, so  dist  /  side  can be added to it

def drive_once(action, speed, sec):
    """Run one timed move; with the camera gyro, measure how far it turned and save a motion row."""
    global last_move
    event(f"DRIVE {action},{speed} for {sec:g} s")
    gyro.start()
    send(f"{action},{speed}")
    time.sleep(sec)
    send("STOP")
    gyro.stop_after(GYRO_COAST_SEC)
    gyro.done.wait(GYRO_COAST_SEC + 1.0)
    ok = gyro.frames >= 3 and gyro.skipped <= gyro.frames
    turn = f"{gyro.yaw:+.0f} deg ({'left/CCW' if gyro.yaw > 0 else 'right/CW'})" if ok else "? (camera couldn't track)"
    rate = f", {abs(gyro.yaw) / sec:.0f} deg/s" if ok and action.startswith("TURN") else ""
    print(f"  turned {turn}{rate}   [{gyro.frames} frames, {gyro.skipped} blurred]")
    row = {"action": action, "speed": speed, "sec": sec, "yaw_deg": round(gyro.yaw, 1) if ok else None,
           "frames": gyro.frames, "skipped": gyro.skipped, "where": args.where,
           "time": datetime.now().isoformat(timespec="seconds")}
    calib.setdefault("motion", {}).setdefault("moves", []).append(row)
    save_calibration(calib)
    last_move = row
    event(f"move row: {row}", show=False)

def run_drive():
    print("\nDRIVE: type a command and press Enter. Examples:")
    print(f"  FORWARD 255 0.5      action, speed 0-255 (default {DEFAULT_SPEED}), seconds (default {DEFAULT_SEC:g})")
    print(f"  all                  step 0.2: {', '.join(ALL_SEQUENCE)}, 0.5 s at 150, {ALL_PAUSE_SEC:g} s apart")
    print("  dist 18 / side -2    distance it went (in) / sideways drift (in, + = robot's left), for the last move")
    print("  note <text>          line in the events log")
    print("  stop / q             stop the motors / quit")
    print(f"  Actions: {' '.join(DRIVE_ACTIONS)}\n")
    send("POWER", log=False)
    while True:
        try:
            text = input("drive> ").strip()
        except EOFError:
            return
        if not text:
            continue
        words = text.replace(",", " ").split()
        word = words[0].upper()
        if word in ("Q", "QUIT", "EXIT"):
            return
        if word == "STOP":
            send("STOP")
            continue
        if word == "NOTE":
            event(f"NOTE: {text[4:].strip()}")
            continue
        if word in ("DIST", "SIDE") and len(words) == 2:
            if last_move is None:
                print("  no move yet")
                continue
            try:
                inches = float(words[1])
            except ValueError:
                print("  e.g.  dist 18   or  side -2  (+ = robot's left)")
                continue
            last_move["dist_in" if word == "DIST" else "side_in"] = inches
            save_calibration(calib)
            event(f"{word.lower()} {inches:g} in for {last_move['action']},{last_move['speed']} "
                  f"{last_move['sec']:g} s", show=False)
            if word == "DIST":
                print(f"  {inches / last_move['sec']:.1f} in/s (includes speeding up and coasting)")
            continue
        if word == "ALL":
            if not power_ok():
                continue
            for action in ALL_SEQUENCE:
                print(f"  {action} ...")
                drive_once(action, DEFAULT_SPEED, DEFAULT_SEC)
                time.sleep(ALL_PAUSE_SEC)
            print("  done. Did each one move as named?")
            continue
        if word not in DRIVE_ACTIONS:
            print(f"  unknown action {words[0]!r}")
            continue
        try:
            speed = int(words[1]) if len(words) > 1 else DEFAULT_SPEED
            sec = float(words[2]) if len(words) > 2 else DEFAULT_SEC
        except ValueError:
            print("  speed must be a whole number and seconds a number, e.g.  TURNCW 130 1.0")
            continue
        speed = max(0, min(255, speed))
        sec = max(0.0, min(MAX_SEC, sec))
        if power_ok():
            drive_once(word, speed, sec)

home_lock = threading.Lock()

def power_on_home():
    """v43: runs when the 12V comes on: home the kicker, whatever mode or switches."""
    t_on = time.perf_counter()
    time.sleep(POWER_ON_HOME_DELAY_SEC)            # let the motor driver power settle
    with home_lock:                                # (waits for any homing already under way)
        if S.power and not (S.homed and getattr(S, "home_time", -99) >= t_on):
            _home_kicker()                         # not already homed since the 12V came on: home

def home_kicker(force=False):
    """Home the kicker. One at a time: a second caller waits for the first and uses its result
    (v43: the 12V-on homing and the auto-play start could otherwise both send HOME)."""
    if not force and S.homed:
        return True
    with home_lock:
        if not force and S.homed:                      # homed while we waited
            return True
        return _home_kicker()

def _home_kicker():
    if not power_ok():
        return False
    print("  homing the kicker...")
    home_done.clear()
    t0 = time.perf_counter()
    send("HOME")
    if ser is None:
        S.homed = True
        return True
    if not home_done.wait(HOME_TIMEOUT_SEC):
        print("  no reply to HOME.")
        return False
    print(f"  {'HOME DONE' if S.homed else 'HOME FAILED'} after {time.perf_counter() - t0:.2f} s")
    if S.homed:
        S.home_time = time.perf_counter()
    return S.homed

KICKTEST_HELP = """
KICKTEST commands:
  Enter            one kick, timed until KICK DONE
  h                home the kicker
  pull 1500        pull-back step period in us (300-4000, lower = faster, it's under spring load)
  reload 700       reload step period in us (300-4000, lower = faster, no load)
  kset             show the Arduino's current kicker settings
  save             save the current settings to the calibration file (sent at every start-up)
  note <text>      write a line into this run's events log, e.g.  note 4.1 kick 2: 3 in left at 5 ft
  q                quit
"""

def apply_saved_kicker():
    """Send the kicker speeds saved in the calibration file (the Arduino forgets them at reset)."""
    k = calib.get("kicker", {}).get("settings")
    if not k:
        return
    print(f"  saved kicker settings: pull {k['pull_us']} us, reload {k['reload_us']} us")
    send(f"PULL,{k['pull_us']}")
    send(f"RELOAD,{k['reload_us']}")

def save_kicker():
    send("KSET", log=False)
    time.sleep(0.5)
    if not S.kicker_settings:
        print("  no settings report from the Arduino; not saved.")
        return
    calib.setdefault("kicker", {})["settings"] = dict(S.kicker_settings, where=args.where,
                                                       saved=datetime.now().isoformat(timespec="seconds"))
    save_calibration(calib)
    event(f"saved kicker settings {S.kicker_settings} ({args.where})")

def run_kicktest():
    print(KICKTEST_HELP)
    send("POWER", log=False)
    time.sleep(0.5)
    apply_saved_kicker()
    home_kicker()
    send("KSET", log=False)
    times = []
    while True:
        try:
            raw = input("kick> ").strip()
        except EOFError:
            return
        text = raw.lower()
        words = text.split()
        if text in ("q", "quit", "exit"):
            break
        if text == "h":
            home_kicker(force=True)
            continue
        if words and words[0] == "note":
            event(f"NOTE: {raw[4:].strip()}")
            continue
        if text == "kset":
            send("KSET", log=False)
            time.sleep(0.3)
            continue
        if text == "save":
            save_kicker()
            continue
        if len(words) == 2 and words[0] in ("pull", "reload"):
            try:
                us = int(words[1])
            except ValueError:
                print("  needs a whole number of microseconds, e.g.  pull 1500")
                continue
            if not 300 <= us <= 4000:
                print("  must be 300 to 4000")
                continue
            send(f"{words[0].upper()},{us}")
            time.sleep(0.3)
            send("KSET", log=False)
            times = []                   # new settings: start the timing summary over
            continue
        if text:
            print(f"  unknown command {raw!r} (Enter alone = kick)")
            continue
        if not S.homed:
            print("  kicker not homed: press h first.")
            continue
        kick_done.clear()
        S.kick_busy = True
        t0 = time.perf_counter()
        event("KICK")
        send("KICK", log=False)
        if ser is None:
            S.kick_busy = False
            continue
        if kick_done.wait(KICK_DONE_TIMEOUT_SEC):
            dt = time.perf_counter() - t0
            times.append(dt)
            event(f"KICK DONE after {dt:.2f} s")
            if len(times) > 1:
                print(f"  this setting: {len(times)} kicks, average {sum(times) / len(times):.2f} s")
        else:
            S.kick_busy = False
            event(f"no KICK DONE within {KICK_DONE_TIMEOUT_SEC:g} s")
    if times:
        print(f"  {len(times)} kicks, KICK -> KICK DONE: {min(times):.2f} to {max(times):.2f} s")

# =====================================================================
#                                MAIN
# =====================================================================
def main():
    print(f"{VERSION}, mode {args.mode}, at {args.where}. Calibration file: {CALIB_FILE}")
    print(f"Logs: {os.path.join(LOG_DIR, run_name)}.csv / _events.txt")
    threading.Thread(target=run_web, daemon=True).start()
    print(f"Web page: on your laptop run  ssh -L {WEB_PORT}:localhost:{WEB_PORT} gfbb@<pi>  "
          f"then open http://localhost:{WEB_PORT}")
    connect_arduino()
    threading.Thread(target=arduino_reader, daemon=True).start()
    threading.Thread(target=rate_counter, daemon=True).start()
    try:
        front = open_front()
    except Exception as e:                       # no Pi camera: keep going, the rest still works
        print(f"WARNING: front camera didn't start ({e}).")
        front = None
    rear = open_rear()
    threading.Thread(target=camera_loop, args=(front, rear), daemon=True).start()
    threading.Thread(target=log_loop, daemon=True).start()
    event(f"start {VERSION} mode {args.mode} at {args.where}", show=False)
    try:
        {"monitor": run_monitor, "drive": run_drive, "kicktest": run_kicktest,
         "colors": run_colors, "measure": run_measure, "kickauto": run_kickauto,
         "behave": run_behave}[args.mode]()
    except KeyboardInterrupt:
        print()
    finally:
        send("STOP")
        event("stop", show=False)
        S.running = False
        time.sleep(0.2)
        if front is not None:
            try:
                front.stop()
            except Exception:
                pass
        if tool and tool.unsaved:
            print("NOTE: some color clicks were NOT saved (press SAVE on the page before Ctrl+C).")
        print("Stopped (STOP sent).")

if __name__ == "__main__":
    main()
