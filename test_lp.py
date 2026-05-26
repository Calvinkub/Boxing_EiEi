import sys
sys.path.insert(0, r'C:\Users\calvi\claude_knowledge\boxing_input')
from cv_engine.landmark_processor import LandmarkProcessor, LandmarkFrame

def make_lms(ls_x=0.3, rs_x=0.7, wrist_x=0.5):
    lms = [(0.5, 0.5, 0.0, 1.0)] * 33
    lms[11] = (ls_x, 0.5, 0.0, 1.0)
    lms[12] = (rs_x, 0.5, 0.0, 1.0)
    lms[15] = (wrist_x, 0.3, 0.0, 1.0)
    return lms

proc = LandmarkProcessor()

f1 = proc.process(make_lms(), 0.0)
assert f1 is not None
assert len(f1.landmarks) == 33
assert f1.body_scale > 0
assert abs(f1.landmarks[11][0] - (-0.5)) < 0.01
assert abs(f1.landmarks[12][0] - 0.5) < 0.01
print('Frame 1 OK, body_scale:', f1.body_scale)

f2 = proc.process(make_lms(wrist_x=0.8), 0.033)
assert f2 is not None
assert f2.velocities[15][0] != 0.0
print('Frame 2 velocities[15]:', f2.velocities[15])

f3 = proc.process(make_lms(wrist_x=0.9), 0.066)
assert f3 is not None
print('Frame 3 accelerations[15]:', f3.accelerations[15])

f_bad = proc.process([(0.5, 0.5, 0.0, 1.0)] * 5, 0.1)
assert f_bad is None
print('ALL TESTS PASSED')
