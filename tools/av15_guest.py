"""Single-use virtual AA run. Never attach a phone or substitute a DSP backend."""
import sys
from av14_touch import Touch, trial
from av15_dsp import instrument as drivers
from sps15 import instrument as headers


if __name__=='__main__':
    trial.VirtualTiming=drivers(headers(Touch))
    sys.exit(trial.main('fallback15g',sys.argv[1]))
