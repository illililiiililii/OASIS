"""Offline transcription of fixed-rate, single-camera observations. No pixels or identifiers stored."""
import csv
from fractions import Fraction
from io import StringIO
import re

COLUMNS = ('state','context','trial','fps_num','fps_den','r_on','image','warning','guides',
           'complete','r_off','returned','touch','black_frames','partial_frames','warning_sound')
STATES = ('stock','enhanced','restored')
MODES = ('cold','map','aa')


def timing(raw):
    rows = csv.reader(StringIO(raw.decode('utf-8-sig')), strict=True)
    if tuple(next(rows)) != COLUMNS:
        raise ValueError('unexpected header')
    seen, result, issues = {}, [], []
    for row in rows:
        if len(result) >= 200 or len(row) != len(COLUMNS):
            raise ValueError('row count or schema')
        state, mode, *numbers, sound = row
        if (state not in STATES or mode not in MODES or mode == 'aa' and state != 'enhanced'
                or sound not in ('PASS','FAIL','UNKNOWN')
                or not all(re.fullmatch(r'0|[1-9][0-9]{0,8}', n) for n in numbers)):
            raise ValueError('invalid code')
        trial, num, den, on, image, warning, guides, full, off, back, touch, black, partial = map(int,numbers)
        key = state, mode, trial
        if (not trial or key in seen or not den or not 1 <= Fraction(num,den) <= 1000
                or not on <= min(image,warning,guides) <= max(image,warning,guides) <= full < off <= back <= touch
                or black + partial > full-on):
            raise ValueError('inconsistent observation')
        period = Fraction(1000*den, num)
        seen[key] = (period, image-on, full-on, warning-on, guides-on, back-off, touch-off, black, partial)
        result.append(dict(state=state, context=mode, trial=trial, first_ms=float((image-on)*period),
                           warning_ms=float((warning-on)*period), guides_ms=float((guides-on)*period),
                           complete_ms=float((full-on)*period), release_ms=float((back-off)*period),
                           touch_recovered_ms=float((touch-off)*period), black=black, partial=partial,
                           sound=sound, sample_period_ms=float(period)))
        if black or partial or image < full or sound != 'PASS':
            issues.append('visibility_or_warning_review')
    if not seen:
        raise ValueError('empty worksheet')
    for entry in result:
        state, mode, trial = (entry[k] for k in ('state','context','trial'))
        if state == 'stock' or mode == 'aa':
            continue
        period, first, full, *details = seen[state,mode,trial]
        ref = seen.get(('stock',mode,trial))
        if ref is None or ref[0] != period:
            issues.append('no_matching_baseline')
            continue
        entry['first_delta_ms'] = float((first-ref[1])*period)
        entry['full_delta_ms'] = float((full-ref[2])*period)
        for name, new, old in zip(('warning','guides','release','touch','black','partial'),
                                  details, ref[3:], strict=True):
            if name in ('black','partial'):
                entry[name+'_delta_frames'] = new-old
            else:
                entry[name+'_delta_ms'] = float((new-old)*period)
            if new > old:
                issues.append('regression_'+name)
        if first > ref[1] or full > ref[2]:
            issues.append('slower_than_stock')
    missing = [s+'_'+m for s in STATES for m in MODES
               if (m != 'aa' or s == 'enhanced') and not any(k[:2]==(s,m) for k in seen)]
    return dict(records=result, missing=missing, flags=sorted(set(issues)), source='manual_constant_rate',
                first8_verified=False, overlay_23223_verified=False, installation='HOLD')
