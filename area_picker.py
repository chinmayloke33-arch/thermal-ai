"""
area_picker.py - draw rectangles (click and drag) on the thermal image
instead of clicking single points.

  Maximum area   -> hottest value inside the rectangle
  Minimum area A -> selectable reference statistic (screening only)
  Minimum area B -> optional second reference, the higher one is used

Requires:  streamlit-image-coordinates >= 0.2.0   (click_and_drag support)
           e.g. in requirements.txt:  streamlit-image-coordinates>=0.2.0

Usage in Appcure.py (same return value as render_point_picker):

    from area_picker import render_area_picker
    result = render_area_picker(image, file_key=file_key)
"""

import cv2
import numpy as np
import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates

from thermal_core import analyze_thermal_image, analyze_with_manual_bar

DISPLAY_WIDTH = 700
MAX_PERCENTILE = 100   # use 100 for the absolute hottest pixel
MIN_BOX = 8             # a plain click becomes a box of +/- this many px
MIN_VALID_PIXELS = 10   # fewer valid pixels in the box -> ask to redraw
EDGE_MARGIN = 1.0       # deg C from the colour-scale limits


from roi_validation import inspect_roi


def area_temperature(tmap, box, mode="max"):
    return inspect_roi(tmap, box, mode)["value"]


def _empty():
    return {"max": None, "minA": None, "minB": None,
            "barTop": None, "barBot": None, "last": None}


def _to_box(click, W, H):
    """Convert a component result (display pixels) to an original-pixel box."""
    s = W / click["width"]
    if "x1" in click:
        x1, y1, x2, y2 = (click["x1"], click["y1"],
                          click["x2"], click["y2"])
    else:  # plain click from an older component version
        x1 = x2 = click["x"]
        y1 = y2 = click["y"]
    x1, x2 = sorted((x1 * s, x2 * s))
    y1, y2 = sorted((y1 * s, y2 * s))
    if (x2 - x1) < 4 and (y2 - y1) < 4:  # click, not a drag
        x1, x2 = x1 - MIN_BOX, x2 + MIN_BOX
        y1, y2 = y1 - MIN_BOX, y2 + MIN_BOX
    return (max(0, int(x1)), max(0, int(y1)),
            min(W, int(x2)), min(H, int(y2)))


def render_area_picker(pil_image, file_key):
    ss = st.session_state
    k = f"ap_{file_key}"
    ss.setdefault(k, _empty())
    pts = ss[k]

    method = st.radio("Measurement method", ["OEM report values (recommended)", "Image palette estimate (screening only)"], key=f"{k}_method")
    if method.startswith("OEM"):
        vals = [st.text_input(f"Area0{i} maximum (°C)", key=f"{k}_oem{i}") for i in (1,2,3)]
        try:
            a,b,c = map(float, vals)
        except ValueError:
            return None
        if not np.isfinite([a,b,c]).all() or a < max(b,c):
            st.error("Invalid or reversed measurement. Verify OEM report.")
            return None
        st.metric("Temperature difference °C", f"{a-max(b,c):.2f}")
        verified = st.checkbox("I verified these three area maxima against the original OEM report", key=f"{k}_verified_" + str((a,b,c)))
        return {"max":a,"min":max(b,c),"delta":a-max(b,c),"source":f"OEM report manual: A1={a}, A2={b}, A3={c}","verified":verified}
    st.warning("Rendered image estimates are not radiometric measurements and cannot be saved as fault decisions. Verify using OEM software.")
    # Temperature map is computed once per image
    if f"{k}_res" not in ss:
        with st.spinner("Reading colour scale..."):
            ss[f"{k}_res"] = analyze_thermal_image(pil_image)
    res = ss[f"{k}_res"]
    tmap = res.get("_tmap")

    manual = tmap is None
    override = False
    if manual:
        st.warning(
            "The colour bar was not detected automatically. Enter the "
            "scale limits shown on the image, then click the middle of "
            "the colour bar at its TOP end and BOTTOM end."
        )
        m1, m2 = st.columns(2)
        txt_max = m1.text_input("Scale top (max) °C", key=f"{k}_smax")
        txt_min = m2.text_input("Scale bottom (min) °C", key=f"{k}_smin")
        try:
            sc_max, sc_min = float(txt_max), float(txt_min)
        except ValueError:
            sc_max = sc_min = None
    else:
        for w_ in res["warnings"]:
            st.warning(w_)
        st.caption(
            f"Scale read: {res['min']} to {res['max']} °C "
            f"({res['source']})"
        )
        override = st.checkbox(
            "Enter the colour-scale limits manually (if the read scale is wrong)",
            key=f"{k}_override",
        )
        if override:
            o1, o2 = st.columns(2)
            ov_max = o1.number_input(
                "Scale top (max) °C", value=float(res["max"]),
                step=0.1, format="%.1f", key=f"{k}_ov_max",
            )
            ov_min = o2.number_input(
                "Scale bottom (min) °C", value=float(res["min"]),
                step=0.1, format="%.1f", key=f"{k}_ov_min",
            )
            if not np.isfinite([ov_max, ov_min]).all() or ov_max <= ov_min:
                st.error("Scale top must be higher than scale bottom.")
                return None
            else:
                # Colour -> temperature is linear between the scale limits,
                # so move the detected map onto the typed limits.
                span = float(res["max"]) - float(res["min"])
                if span > 0:
                    tmap = (
                        ov_min
                        + (tmap - float(res["min"]))
                        * ((ov_max - ov_min) / span)
                    )

    target = st.radio(
        "Draw on the image (click and drag) to set:",
        ["Maximum area", "Minimum area A", "Minimum area B (optional)"]
        + (["Scale bar TOP", "Scale bar BOTTOM"] if manual else []),
        horizontal=True,
        key=f"{k}_target",
    )
    key_of = {
        "Maximum area": "max",
        "Minimum area A": "minA",
        "Minimum area B (optional)": "minB",
        "Scale bar TOP": "barTop",
        "Scale bar BOTTOM": "barBot",
    }[target]

    rgb = np.array(pil_image.convert("RGB"))
    H, W = rgb.shape[:2]
    scale = DISPLAY_WIDTH / W
    disp = cv2.resize(rgb, (DISPLAY_WIDTH, int(H * scale)))
    colours = {"max": (255, 40, 40), "minA": (40, 160, 255),
               "minB": (40, 255, 160),
               "barTop": (255, 220, 0), "barBot": (255, 220, 0)}
    labels = {"max": "MAX", "minA": "MIN A", "minB": "MIN B",
              "barTop": "BAR TOP", "barBot": "BAR BOTTOM"}

    for name, p in pts.items():
        if name == "last" or p is None:
            continue
        if name in ("barTop", "barBot"):  # still single points
            cx, cy = int(p[0] * scale), int(p[1] * scale)
            cv2.drawMarker(disp, (cx, cy), colours[name],
                           cv2.MARKER_CROSS, 22, 2)
            cv2.putText(disp, labels[name], (cx + 10, cy - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, colours[name], 2)
        else:
            x1, y1, x2, y2 = [int(v * scale) for v in p]
            cv2.rectangle(disp, (x1, y1), (x2, y2), colours[name], 2)
            cv2.putText(disp, labels[name], (x1 + 4, max(14, y1 - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, colours[name], 2)

    click = streamlit_image_coordinates(
        disp, key=f"{k}_img", click_and_drag=True
    )

    # Process a NEW selection only (the component repeats the last value)
    if click and click != pts["last"]:
        pts["last"] = click
        if key_of in ("barTop", "barBot"):
            s = W / click["width"]
            cx = click.get("x1", click.get("x"))
            cy = click.get("y1", click.get("y"))
            pts[key_of] = (int(cx * s), int(cy * s))
        else:
            pts[key_of] = _to_box(click, W, H)
        st.rerun()

    col1, col2 = st.columns(2)
    if key_of in ("max", "minA", "minB") and col1.button("Clear selected area", key=f"{k}_clear_one"):
        pts[key_of] = None
        st.rerun()
    if col2.button("Clear areas", key=f"{k}_clear"):
        ss[k] = _empty()
        st.rerun()

    if manual:
        if sc_max is None or sc_min is None or pts["barTop"] is None or pts["barBot"] is None:
            st.info("Enter scale limits and click the bar TOP and BOTTOM.")
            return None
        ck = (pts["barTop"], pts["barBot"], sc_max, sc_min)
        if ss.get(f"{k}_mkey") != ck:
            ss[f"{k}_mkey"] = ck
            ss[f"{k}_mres"] = analyze_with_manual_bar(
                pil_image, pts["barTop"], pts["barBot"], sc_max, sc_min
            )
        mres = ss.get(f"{k}_mres")
        if not mres:
            st.error("Bar points or scale limits are not valid.")
            return None
        tmap = mres["_tmap"]
        scale_lo, scale_hi = sc_min, sc_max
    elif override:
        scale_lo, scale_hi = ov_min, ov_max
    else:
        scale_lo, scale_hi = res["min"], res["max"]

    reference_modes = {"Robust upper reference (95th percentile)": "p95", "OEM-style area maximum": "max", "Median (healthy component only)": "median", "Absolute minimum (diagnostic only)": "min"}
    ref_choice = st.selectbox("Reference temperature statistic — screening only", list(reference_modes), key=f"{k}_ref_mode")
    ref_mode = reference_modes[ref_choice]
    results = {}
    for name, label in (("max", "Maximum area"), ("minA", "Minimum area A"), ("minB", "Minimum area B")):
        if pts[name] is None:
            continue
        r = results[name] = inspect_roi(tmap, pts[name], "max" if name == "max" else ref_mode)
        detail = f"{label}: {r['valid']}/{r['total']} palette-matched pixels ({r['coverage']:.1%})."
        if r["status"] == "invalid":
            st.error(detail + " Too few usable pixels. Redraw this area or clear it if optional.")
        elif r["status"] == "low coverage":
            st.warning(detail + " Low coverage; provisional screening only. Redraw or verify in OEM software.")
            st.caption(f"Provisional selected statistic: {r['value']:.2f} °C")
        else:
            st.caption(detail + f" Selected statistic: {r['value']:.2f} °C")
        if r["stats"]:
            st.caption("ROI statistics: " + " | ".join(f"{n}: {v:.2f} °C" for n,v in r["stats"].items()))
    if pts["max"] is None or pts["minA"] is None:
        st.info("Draw a Maximum area and at least Minimum area A.")
        return None
    if any(r["status"] == "invalid" for r in results.values()):
        return None
    if any(r["status"] == "low coverage" for r in results.values()):
        signature = repr(([(n, pts[n]) for n in results], scale_lo, scale_hi, ref_mode))
        if not st.checkbox("Show provisional comparison despite low coverage (not for fault decisions)", key=f"{k}_low_{signature}"):
            return None
    t_max = results["max"]["value"]
    t_a = results["minA"]["value"]
    t_b = results.get("minB", {}).get("value")

    t_min = max(v for v in (t_a, t_b) if v is not None)  # higher of A / B
    if t_max < t_min:
        st.error("Maximum area is cooler than the reference area. Check ROI placement.")
        return None
    delta = round(t_max - t_min, 1)

    c1, c2, c3 = st.columns(3)
    c1.metric("Maximum °C", f"{t_max:.1f}")
    c2.metric("Reference °C", f"{t_min:.1f}")
    c3.metric("Difference °C", f"{delta:.1f}")
    st.caption(f"Reference statistic: {ref_choice}. Higher of selected reference areas is used. Absolute minimum is diagnostic, not an OEM reference.")
    if t_b is not None:
        st.caption(f"Min A = {t_a:.1f} °C, Min B = {t_b:.1f} °C "
                   "(the higher one is used)")

    # Warnings shown while the user is still adjusting the areas
    if t_min < -5 or delta > 40:
        st.warning(
            "The Minimum looks like cold background. Draw Minimum area A "
            "over a healthy wire."
        )
    if (scale_lo is not None and scale_hi is not None
            and (t_max >= scale_hi - EDGE_MARGIN
                 or t_min <= scale_lo + EDGE_MARGIN)):
        st.warning(
            f"A reading is at the edge of the colour scale "
            f"({scale_lo} to {scale_hi} °C) and is not reliable. "
            "Verify in IR Reporter."
        )

    return {"max": round(t_max, 1), "min": round(t_min, 1), "delta": delta,
            "scale_min": scale_lo, "scale_max": scale_hi,
            "verified": False, "source": f"Palette screening; reference={ref_mode}; scale={scale_lo}..{scale_hi}"}
