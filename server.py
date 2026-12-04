#!/usr/bin/env python3
"""
Pixel Gun 3D 7.1.0 private server — backend (HTTP/action.php).

Clean-room: written from the protocol reconstructed from the client, not from
Cubic Games' code. Transport is plain HTTP form in / plain text or JSON out —
there is NO encryption in this game's backend.

Implements the startup flow (check_version, create_player, start_check,
update_player, get_info_by_id) and logs every other action to capture.log so
the rest can be filled in by watching the real game (the "capture loop").

The game is patched to point at this server, and the patch rewrites the backend
URLs to equal-length ones (e.g. .../aaaaaaaaa), so this server answers on ANY
path, not just /action.php.

Run:  pip install flask && python3 server.py      (local, port 8080)
Multiplayer (Photon) is a separate phase 2 and is not here yet.
"""
from flask import Flask, request, Response
import json, os, threading

app = Flask(__name__)
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "capture.log")
DB  = os.path.join(HERE, "players.json")
_lock = threading.Lock()

def load_db():
    try:
        with open(DB) as f: return json.load(f)
    except Exception:
        return {"next_id": 1000001, "players": {}}

def save_db(db):
    tmp = DB + ".tmp"
    with open(tmp, "w") as f: json.dump(db, f, indent=2)
    os.replace(tmp, DB)

def record(tag, fields):
    try:
        entry = {"tag": tag, "path": request.path,
                 "fields": {k: v for k, v in fields.items()}}
        with open(LOG, "a") as f: f.write(json.dumps(entry) + "\n")
    except Exception:
        pass
    print(f"{request.path:16} action={tag!r}")

def text(s):   return Response(str(s), mimetype="text/plain")
def jarr(obj): return Response(json.dumps(obj), mimetype="application/json")

def handle_action(f):
    act = (f.get("action") or "").strip()
    record(act or "(no-action)", f)

    # Helper endpoints (ban list, promos, image upload) carry no 'action'.
    if not act:
        return jarr([])

    with _lock:
        db = load_db()

        # Version gate. The client stores the result in a bool literally named
        # `currentVersionIsSupported`: it sets it FALSE only when the reply is
        # exactly the string "no" (`www.text.Equals("no")`), and TRUE for any
        # other reply. When it is FALSE the game refuses to launch multiplayer
        # and shows the "NEW VERSION AVAILABLE — UPDATE RIGHT NOW!" banner on
        # Battle. So "no" means "your version is NOT supported" — the opposite
        # of what you'd guess. Reply with anything else to mark the client
        # supported and unlock Battle. ("yes" is fine; the client only tests
        # for equality with "no" and never parses this string further.)
        if act == "check_version":
            return text("yes")
        # The shop's own version check: leave it saying "no update" (the menu
        # and shop already work with this); it does not gate multiplayer.
        if act == "check_shop_version":
            return text("no")

        if act == "create_player":
            pid = str(db["next_id"]); db["next_id"] += 1
            db["players"][pid] = {
                "id": pid, "nick": "Player" + pid, "coins": 0, "rank": 1,
                "skin": 0, "wins": 0, "id_clan": "null", "id_fb": "null",
                "game": 0, "type": 0,
            }
            save_db(db)
            return text(pid)                 # client stores this as its account

        if act == "start_check":
            pid = (f.get("id") or "").strip()
            if pid and pid in db["players"]:
                return text(pid)             # account exists -> game proceeds
            return text("fail")              # unknown -> client calls create_player

        if act == "update_player":
            pid = (f.get("id") or "").strip()
            if pid:
                p = db["players"].setdefault(pid, {"id": pid})
                for k in ("nick","coins","rank","skin","wins",
                          "id_clan","id_fb","game","type"):
                    if f.get(k) is not None: p[k] = f.get(k)
                save_db(db)
            return text("ok")

        if act == "get_info_by_id":
            pid = (f.get("id") or "").strip()
            p = db["players"].get(pid)
            return jarr([p] if p else [])    # ParseInfo reads element [0]

        # lists -> safe empty until the capture loop fills them in
        if act in ("get_all_players_online","get_all_players_online_with_clan_info",
                   "get_all_short_info_by_id","get_info_by_facebook_ids",
                   "get_leaderboards","get_menu_leaderboards","best_players",
                   "get_all_messages","get_inbox_data","clans_invites",
                   "get_player_online","get_clan_info"):
            return jarr([])

        # writes / presence / social -> acknowledge
        return text("ok")

@app.route("/", methods=["GET", "POST"])
@app.route("/<path:p>", methods=["GET", "POST"])
def any_path(p=""):
    # The game's backend URLs are patched to equal-length ones, so the path can
    # be anything (e.g. /aaaaaaaaa). All of them route here.
    return handle_action(request.values)

if __name__ == "__main__":
    print("PG3D backend on http://0.0.0.0:8080 — log: capture.log, players: players.json")
    app.run(host="0.0.0.0", port=8080)
