import sys
sys.path.insert(0, r'C:\Users\calvi\claude_knowledge\boxing_input')
from cv_engine.landmark_processor import LandmarkProcessor
from cv_engine.feature_extractor import FeatureExtractor, Features

def make_lms(ls=(0.3,0.5), rs=(0.7,0.5), le=(0.2,0.7), re=(0.8,0.7),
             lw=(0.1,0.9), rw=(0.9,0.9), lh=(0.35,0.9), rh=(0.65,0.9),
             lk=(0.35,1.1), rk=(0.65,1.1), la=(0.35,1.3), ra=(0.65,1.3), nose=(0.5,0.3)):
    lms = [(0.5,0.5,0.0,1.0)]*33
    lms[0]  = (*nose, 0.0, 1.0)
    lms[11] = (*ls,   0.0, 1.0)
    lms[12] = (*rs,   0.0, 1.0)
    lms[13] = (*le,   0.0, 1.0)
    lms[14] = (*re,   0.0, 1.0)
    lms[15] = (*lw,   0.0, 1.0)
    lms[16] = (*rw,   0.0, 1.0)
    lms[23] = (*lh,   0.0, 1.0)
    lms[24] = (*rh,   0.0, 1.0)
    lms[25] = (*lk,   0.0, 1.0)
    lms[26] = (*rk,   0.0, 1.0)
    lms[27] = (*la,   0.0, 1.0)
    lms[28] = (*ra,   0.0, 1.0)
    return lms

proc = LandmarkProcessor()
feat = FeatureExtractor()

f1 = proc.process(make_lms(), 0.0)
assert f1 is not None
features = feat.extract(f1)
assert isinstance(features, Features)
assert 0 <= features.left_elbow_angle <= 180
assert 0 <= features.right_elbow_angle <= 180
assert 0 <= features.left_arm_extension <= 1.0
assert features.left_wrist_to_face >= 0
print('left_elbow_angle:', features.left_elbow_angle)
print('left_wrist_to_face:', features.left_wrist_to_face)
print('left_wrist_direction:', features.left_wrist_direction)

f2 = proc.process(make_lms(lw=(0.5, 0.5)), 0.033)
features2 = feat.extract(f2)
print('Frame2 left_wrist_vel_x:', features2.left_wrist_vel_x)
print('ALL TESTS PASSED')
