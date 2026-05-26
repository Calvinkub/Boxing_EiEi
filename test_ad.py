import sys, time
sys.path.insert(0, r'C:\Users\calvi\claude_knowledge\boxing_input')
import config
from cv_engine.action_detector import ActionDetector, ActionEvent
from cv_engine.combat_timer import CombatTimer
from cv_engine.feature_extractor import Features

det = ActionDetector(config)

# Helper: make features with specific values
def make_features(**kwargs):
    defaults = dict(
        left_elbow_angle=170.0, right_elbow_angle=170.0,
        left_shoulder_angle=90.0, right_shoulder_angle=90.0,
        left_knee_angle=170.0, right_knee_angle=170.0,
        torso_angle=0.0, head_angle=90.0,
        left_wrist_to_face=2.0, right_wrist_to_face=2.0,
        left_wrist_to_shoulder=1.0, right_wrist_to_shoulder=1.0,
        left_wrist_to_elbow=0.5, right_wrist_to_elbow=0.5,
        torso_center_x=0.0, torso_center_y=0.5,
        torso_velocity_x=0.0, torso_velocity_y=0.0,
        left_wrist_vel_x=0.0, left_wrist_vel_y=0.0,
        right_wrist_vel_x=0.0, right_wrist_vel_y=0.0,
        left_wrist_acceleration=0.0, right_wrist_acceleration=0.0,
        left_arm_extension=0.95, right_arm_extension=0.95,
        torso_rotation=0.0,
        left_wrist_direction='IDLE', right_wrist_direction='IDLE',
        left_wrist_angular_vel=0.0, right_wrist_angular_vel=0.0,
    )
    defaults.update(kwargs)
    return Features(**defaults)

# Test 1: idle produces no event
result = det.update(make_features(), 0.0)
assert result is None, f"Expected None, got {result}"
print('Test 1 PASS: idle = no event')

# Test 2: jab fires after window fills
det2 = ActionDetector(config)
jab_f = make_features(left_wrist_vel_x=4.0, left_arm_extension=0.9, left_wrist_direction='FORWARD')
ev = None
for i in range(5):
    ev = det2.update(jab_f, i * 0.033)
assert ev is not None and ev.action == 'jab', f"Expected jab, got {ev}"
print('Test 2 PASS: jab fires:', ev)

# Test 3: jab doesn't fire again immediately (cooldown)
ev2 = det2.update(jab_f, 0.5)
assert ev2 is None or ev2.action != 'jab', "Jab should be on cooldown"
print('Test 3 PASS: cooldown works')

# Test 4: block start
det3 = ActionDetector(config)
block_f = make_features(left_wrist_to_face=0.3, right_wrist_to_face=0.3)
ev = det3.update(block_f, 0.0)
assert ev is not None and ev.action == 'block_start', f"Expected block_start, got {ev}"
print('Test 4 PASS: block_start fires:', ev)

# Test 5: block end
release_f = make_features(left_wrist_to_face=2.0, right_wrist_to_face=2.0)
ev = det3.update(release_f, 0.033)
assert ev is not None and ev.action == 'block_end', f"Expected block_end, got {ev}"
print('Test 5 PASS: block_end fires:', ev)

# Test 6: CombatTimer phases
ct = CombatTimer()
assert ct.phase == 'idle'
ct.notify_attack()
ct.update()
assert ct.phase == 'startup'
print('Test 6 PASS: combat timer startup')

# Test 7: dodge evaluation
ct2 = CombatTimer()
ct2.notify_attack()
time.sleep(0.25)  # into active phase
ct2.update()
result = ct2.evaluate_dodge()
assert result in ('perfect', 'good'), f"Expected perfect/good, got {result}"
print('Test 7 PASS: dodge evaluation:', result)

print('ALL TESTS PASSED')
