import numpy as np
from worshipchart.audio import predict,smooth,LABELS

def test_template_matching():
    profile=np.zeros((1,12));profile[0,[0,4,7]]=1/np.sqrt(3)
    labels,score=predict(profile)
    assert labels==['C']
    assert score[0]>.99

def test_smoothing():
    assert smooth(['C','C','G','C','C'])==['C']*5
