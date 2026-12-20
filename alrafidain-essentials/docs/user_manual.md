# User manual (short)
**Roles** viewer (read), analyst (upload/analyse/report), admin (+create users, Settings).
**Evidence** originals are never modified; "Original" downloads exact bytes (logged). **Verify** recomputes both hashes and logs the result.
**Labs** choose evidence, tick engines, edit parameters (defaults are documented per engine), *Run analysis*. Every engine lists its limitations.
**Reading a finding** Observation = what was measured. Interpretation = hedged possibilities. Open *Measurements* for raw numbers, methodology
and reproducibility (engine version, parameters, evidence hash). Anomaly ≠ forgery; No Anomaly ≠ authentic; Inconclusive = not informative.
**Viewer** wheel zoom, drag pan, Shift+drag region statistics, overlays from stored findings. **Camera lab** needs ≥5 same-resolution reference
images from the candidate camera; otherwise nothing is computed. **Comparison lab** choose B at the top, A in the engine panel for stored measurements.
**Machine learning** The `fusion` engine is a trained model (experimental), labelled "machine learning (experimental)" in engine lists and given its own section in reports. Its score is not a probability, it is not independent of the classical engines, and it has no map. It is API/queue only for now (not in the lab pages). See `docs/FUSION.md`.
**Reports** PDF/JSON for the active investigation; analyst notes are included verbatim; exports are hashed and audit-logged.

## Using the interface (v2.1.0)
The sidebar has 12 sections; sections with several tools show tabs. **Simple mode** (default) explains each tool's result in plain language; **Advanced mode** (top bar or Settings) adds raw measurements, scores and parameters from the same stored results. Start with **New Image Analysis**: upload, check the fingerprint, choose Quick or Comprehensive, run, read each tool's result. There is never a single "fake or real" verdict. AI Image Detection, Provenance (C2PA) and AI Assistant are placeholders that state they are not available in this version. The experimental `fusion` tool needs scikit-learn 1.9.1 (see Model Center).
