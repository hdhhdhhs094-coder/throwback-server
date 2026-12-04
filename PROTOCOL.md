# Pixel Gun 3D 7.1.0 — backend protocol (reconstructed from the client)

Reverse-engineered statically from Assembly-CSharp.dll. **No encryption.**
Transport: HTTP POST (Unity `WWWForm`) to a single endpoint; responses are
plain text, and structured ones are **JSON** (MiniJSON `Deserialize`).

- Main endpoint:  `http://pixelgunserver.com/~rilisoft/action.php`
- Helpers (HTTPS): `getBanList.php`, `promo_actions.php`, `uploadimg.php`
- Multiplayer:    Photon PUN (cloud) with custom auth — separate, phase 2.

Every request has an `action` field (+ usually `app_version`, often empty).
Sentinels seen in the client: a response of `"fail"` = retry/failed;
`check_version` returns `"no"` to mean the version is supported.

## Startup flow (what gets the game to the menu)
1. **check_version**  (app_version) → reply **`no`**  (version supported → lets you in)
2. **start_check**    (id, platform, app_version) → the player's **id** as text if the
   account exists; `fail` makes the client call create_player. On success the client
   stores the id and starts UpdatePlayer / GetFriendData / GetClanData loops.
3. **create_player**  (platform, app_version) → a brand-new **player id** string; the
   client saves it as the account and becomes "ready to operate".
4. **update_player**  (id, nick, coins, rank, skin, wins, id_clan, id_fb, game, type) →
   server stores it; reply ok.
5. **get_info_by_id** (id) → **JSON** profile object (keys mirror update_player:
   id, nick, coins, rank, skin, wins, id_clan, ...). Parsed by FriendsController.ParseInfo.

## Full action list (request fields)
See actions-and-fields.txt — ~30 actions: players, clans, friends, messages,
leaderboards, presence (update_player_online: room_name, map, game_mode, protocol).

## What's left to pin down (via the capture loop, on device)
- Exact JSON keys/shape for get_info_by_id and the list responses
  (friends, clans, online, leaderboards, inbox).
- update_player's exact reply.
- Photon custom-auth: the client authenticates to Photon, which calls back to a
  web endpoint to validate — phase 2, after the menu works.
