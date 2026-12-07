# KRCL OHE Thermal Intelligence — engineering review build

This is a conservative modification of the supplied application, not a validated thermographic instrument. Existing PostgreSQL schema, GPS master and dashboards are retained. Use a staging database and back up production before deployment.

## Run
Python 3.12 recommended. Install Tesseract OCR (system package), then `python -m pip install -r requirements.txt`. Configure DATABASE_URL in Streamlit secrets as in the original application. Run `streamlit run app.py`. Run `python -m unittest -v test_thermal_core` for core smoke tests.

## Workflow
Upload image; select location; enable measurement area selection; enter Area01, Area02 and Area03 maxima from the OEM report and confirm. Reference = higher of Area02/03. Delta = Area01 minus reference. Reversed values are rejected. The existing 5°C threshold and two-day rule are retained, not independently validated. NO FAULT means below this configured threshold only, not an asset fitness certificate. Palette estimates are screening only; attempting to save them creates NOT ANALYZED records. Historical OEM lookup data remain visible for comparison but are not used to classify uploads. The arithmetic midpoint is no longer stored as a measured mean.

## Changes and limitations
Module names repaired; per-upload state and batch mapping use content/index rather than filename alone; legacy fixed-range and regression routines removed; automatic swapping removed; ambiguous OCR decimals rejected; palette matching memory reduced, median filtering removed, full palette retained; manual bar bounds and masking improved. Palette matching still assumes a linear hot-to-cold vertical scale and cannot distinguish all overlays, reflections or mixed pixels. No automatic radiometric decoder is included because camera make, model, native files and SDK are missing. No real thermal images were included in the ZIP. Four synthetic core tests and Python compilation passed; Streamlit UI, PostgreSQL integration and camera accuracy have not been tested here. Existing historical records have not been corrected.

## Acceptance before production
Obtain native radiometric files, corresponding OEM reports and camera settings (emissivity, reflected temperature, distance, load, ambient conditions). Compare the same three ROIs across representative images including threshold-adjacent faults, small hotspots, reflective metal, saturated scales and different palettes. Establish approved error tolerances and classification rules with KRCL. Test duplicate filenames, upload failures, database writes and exports in staging. Audit historical lookup-derived and palette-derived records. Do not use screening results to clear an asset or defer inspection.

## ROI validation corrective patch
80% palette coverage is now a warning, not an automatic rejection. At least ten finite matched pixels are still required. Low coverage requires explicit opt-in for provisional comparison; all palette results remain unverified and blocked from fault-decision saving. Each selected area displays its own coverage and status. Clear selected area allows removing an optional reference. Palette matching cannot prove radiometric validity or identify every overlay. Existing OEM report entry and verification remain unchanged. Thresholds are provisional engineering screening rules, not validated accuracy limits. Run `python -m unittest -v` for regression tests. Browser, database and OEM image acceptance testing remain required.
