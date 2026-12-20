# Install, run, troubleshoot, back up

Python 3.11+ (tested on 3.13 only). Windows scripts were never run by the author.

## Install
Windows: double-click `INSTALL.bat` (creates `venv`, installs `requirements.txt`; needs internet once). Linux/macOS: `./install.sh`.

## Run
`START.bat` / `./start.sh` → open http://127.0.0.1:8000, create the admin account. `STOP`, `HEALTH`, `DIAGNOSTICS`, `TEST` scripts are alongside. Same via `python -m snowfx start|stop|health|doctor|diagnostics|selftest`. Environment: `SNOW_PYTHON`, `SNOW_PORT`, `SNOWFX_DATA`.

## Usage
1. New Image Analysis → upload → check fingerprint → Quick or Comprehensive → results (with Photo facts).
2. Each tool reports separately; there is no combined verdict. "Nothing unusual" does not prove originality; a flag is a lead, not proof.
3. Reports (PDF/JSON) from the Reports section. Arabic/English and Simple/Advanced switches are in the top bar.

## Troubleshooting
* `doctor` prints each check and the reason for any failure; the log is `<data>/logs/snowfx.log`.
* Port busy → `SNOW_PORT=8010`. Fusion refuses → scikit-learn is not 1.9.1 (install the pin). Video upload refused → video is not supported (Video Lab is coming soon).

## Backup / restore
Everything lives in the data folder (`snowfx-data`: database, originals, results, audit log). Stop the server, copy the folder, keep the SHA-256 of the copy. Restore = stop, replace the folder, start; use Evidence → Verify and Audit → Verify chain afterwards. A backup of the pre-final state is delivered as a separate ZIP next to the release ZIP.
