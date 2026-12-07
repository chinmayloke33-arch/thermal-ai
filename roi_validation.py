"""Palette screening only; coverage is not radiometric confidence."""
import numpy as np

MIN_VALID_PIXELS = 10
COVERAGE_WARNING = 0.8

def inspect_roi(tmap, box, mode='max'):
    h, w = tmap.shape[:2]
    x1, y1, x2, y2 = map(int, box)
    x1, x2 = sorted((max(0,min(w,x1)),max(0,min(w,x2))))
    y1, y2 = sorted((max(0,min(h,y1)),max(0,min(h,y2))))
    win = tmap[y1:y2,x1:x2]
    v = win[np.isfinite(win)]
    coverage = v.size / win.size if win.size else 0.0
    status = 'invalid' if v.size < MIN_VALID_PIXELS else ('low coverage' if coverage < COVERAGE_WARNING else 'screening')
    value = None if status == 'invalid' else float(np.max(v) if mode == 'max' else np.median(v))
    return dict(value=value, valid=int(v.size), total=int(win.size), coverage=coverage, status=status)
