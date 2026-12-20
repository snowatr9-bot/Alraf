# Deployment (optional; local-first is the default)

The program is designed to run on your own computer. Hosting is optional and **not tested on any host** (status IMPLEMENTED, not TESTED).

## Free-tier hosting recipe (any container host)
1. Build: `docker build -t snowfx .` (the Dockerfile has never been built in the authoring environment).
2. Run with a volume: `docker run -p 8000:8000 -v snow-data:/data -e SNOWFX_DATA=/data snowfx`.
3. Put it behind HTTPS (the host's proxy). The server only binds to what you tell it; the default launcher binds to loopback.
4. Create the administrator account on first visit, use a long password.

## Limits you must know
* **Ephemeral storage is not evidence storage.** Free tiers usually wipe disk on restart or sleep. Evidence, the audit log and reports would be lost. Never rely on such a host as the record of custody; export reports and keep originals elsewhere.
* Free CPU is small: Fusion and large images are slow; large uploads may hit host limits (default upload cap 512 MB, see Settings).
* Uploading pictures to a hosted server sends them off your computer. Do it only with explicit consent of the data owner.
* No paid API or external service is used by the program.
