#!/usr/bin/env python3
"""
Pixel Gun 3D 7.1.0 private server — backend (HTTP/action.php).

Clean-room: written from the protocol reconstructed from the client, not from
Cubic Games' code. Transport is plain HTTP form in / plain text or JSON out —
there is NO encryption in this game's backend.

This implements the startup flow (check_version, create_player, start_check,
update_player, get_info_by_id) well enough to aim at reaching the main menu,
and logs every other action to capture.log so the remaining responses can be
filled in by watching the real game (the "capture loop").

Run:  pip install flask && python3 server.py
Then redirect the game's host  pixelgunserver.com  to this machine.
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

def record(act, fields):
    entry = {"action": act, "fields": {k: v for k, v in fields.items()},
             "path": request.path}
    with open(LOG, "a") as f: f.write(json.dumps(entry) + "\n")
    print(f"action={act!r:28} fields={list(fields)}")

def text(s):  return Response(str(s), mimetype="text/plain")
def jarr(obj): return Response(json.dumps(obj), mimetype="application/json")

@app.route("/~rilisoft/action.php", methods=["GET", "POST"])
@app.route("/action.php", methods=["GET", "POST"])
def action():
    f = request.values  # form + query
    act = (f.get("action") or "").strip()
    record(act, f)

    with _lock:
        db = load_db()

        # ---- version gates --------------------------------------------------
        if act in ("check_version",):
            return text("no")             # "no" => version supported, let the player in
        if act in ("check_shop_version",):
            return text("no")

        # ---- account bootstrap ---------------------------------------------
        if act == "create_player":
            pid = str(db["next_id"]); db["next_id"] += 1
            db["players"][pid] = {
                "id": pid, "nick": "Player" + pid, "coins": 0, "rank": 1,
                "skin": 0, "wins": 0, "id_clan": "null", "id_fb": "null",
                "game": 0, "type": 0,
            }
            save_db(db)
            return text(pid)              # client stores this as its account id

        if act == "start_check":
            pid = (f.get("id") or "").strip()
            if pid and pid in db["players"]:
                return text(pid)          # account exists -> game proceeds
            return text("fail")           # unknown -> client will create_player

        if act == "update_player":
            pid = (f.get("id") or "").strip()
            if pid:
                p = db["players"].setdefault(pid, {"id": pid})
                for k in ("nick","coins","rank","skin","wins","id_clan","id_fb","game","type"):
                    if f.get(k) is not None: p[k] = f.get(k)
                save_db(db)
            return text("ok")

        if act in ("get_info_by_id",):
            pid = (f.get("id") or "").strip()
            p = db["players"].get(pid)
            # ParseInfo deserializes JSON and reads [0] -> return a one-element array
            return jarr([p] if p else [])

        # ---- lists: safe empty responses until the capture loop fills them --
        if act in ("get_all_players_online", "get_all_players_online_with_clan_info",
                   "get_all_short_info_by_id", "get_info_by_facebook_ids",
                   "get_leaderboards", "get_menu_leaderboards", "best_players",
                   "get_all_messages", "get_inbox_data", "clans_invites"):
            return jarr([])
        if act in ("get_player_online", "get_clan_info", "get_ban_list"):
            return jarr([])

        # friends / clans / messaging writes: acknowledge
        if act in ("friend_request","accept_friend","reject_friend","send_message",
                   "create_clan","delete_clan","exit_clan","invite_to_clan",
                   "accept_invite","reject_invite","delete_clan_member",
                   "change_clan_name","change_logo","update_player_online","start_check"):
            return text("ok")

    # anything new: logged above, answered empty so the client keeps going
    return text("")

@app.route("/getBanList.php", methods=["GET","POST"])
def banlist(): record("getBanList", request.values); return jarr([])

@app.route("/promo_actions.php", methods=["GET","POST"])
def promo(): record("promo_actions", request.values); return text("")

@app.route("/uploadimg.php", methods=["GET","POST"])
def uploadimg(): record("uploadimg", request.values); return text("OK")

@app.route("/", defaults={"p": ""}, methods=["GET","POST"])
@app.route("/<path:p>", methods=["GET","POST"])
def catch_all(p):
    record("UNHANDLED:"+request.path, request.values); return text("")

if __name__ == "__main__":
    print("PG3D backend on http://0.0.0.0:8080 — log: capture.log, players: players.json")
    app.run(host="0.0.0.0", port=8080)
