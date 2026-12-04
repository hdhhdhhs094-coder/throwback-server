# Throwback Server

A clean-room private **backend server** for an old 32-bit mobile shooter
(Pixel Gun 3D 7.1.0), reconstructed from the client's own network calls.
It lets a patched copy of the game talk to *your* server instead of the
original, which has shut old versions out.

- The backend protocol is plain **HTTP form in / JSON out — no encryption.**
- This server implements the **account flow** (version check, registration,
  login, profile save/load) and logs every other request so the rest can be
  filled in by watching the real game.
- Live **multiplayer** (Photon) is a separate future phase and is **not** here yet.

See `PROTOCOL.md` for the decoded protocol and `actions-and-fields.txt` for
every action the game sends.

## Run it locally (to test on your own Wi-Fi)

```bash
pip install -r requirements.txt
python3 server.py
```

It listens on port **8080** and writes `capture.log` (every request) and
`players.json` (the accounts). Your phone must be on the **same Wi-Fi**, and
you point the game at your PC's local IP (see "Patch the game").

## Permanent hosting (so it's always online)

Pick one:

### A. Free, easiest — Render.com
1. Push this repo to GitHub (already done).
2. On render.com: **New + → Blueprint → pick this repo.** It reads
   `render.yaml` and deploys automatically. You get a public URL.
   - Caveat: the free plan **sleeps after ~15 min idle** and wakes on the next
     request (~30–50 s). Fine for testing, laggy for a public server.

### B. Always-on, best for a real public server — a small VPS
A cheap VPS ($4–5/month, e.g. Hetzner, RackNerd, DigitalOcean) runs 24/7 and
gives you a **raw IP on port 80**, which is also the easiest thing to patch
into the game (see below). On the VPS:

```bash
sudo apt update && sudo apt install -y python3-pip
pip install -r requirements.txt
# serve on port 80 so the game's http:// URL works with no extra config
sudo gunicorn server:app --workers 1 --bind 0.0.0.0:80
```

(Use a process manager like `systemd` or `pm2` so it restarts on reboot.)

### C. Free and truly always-on — Oracle Cloud "Always Free" VM
Same as B but $0 forever. More setup; worth it once things work.

## Patch the game to use your server

The game has its backend host baked in as the string `pixelgunserver.com`.
You redirect it to your server. Easiest methods:

- **Raw IP (recommended):** replace `pixelgunserver.com` in the app binary with
  your server's IP. An IPv4 (≤15 chars) fits inside the old hostname
  (18 chars), so it's a clean in-place swap any patcher can do. The game then
  calls `http://<your-ip>/~rilisoft/action.php` — which this server answers.
- Keep the server on **port 80** so the original `http://` URL needs no change
  beyond the host.

## Legal

Written from scratch, no original server code. Hand out the **server + these
instructions only** — never the game itself. Neutral project name on purpose.
