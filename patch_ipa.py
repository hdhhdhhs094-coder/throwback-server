#!/usr/bin/env python3
"""
Throwback patcher — point a Pixel Gun 3D 7.1.0 IPA at your own server.

It rewrites the game's three backend URLs, in place, to equal-length URLs on
your host, so the game talks to your server instead of the dead official one.
No game code is added or redistributed; it only edits URL strings in YOUR copy.

Usage (on your PC, needs Python 3):
    python3 patch_ipa.py "Pixel Gun 3D.ipa" turki72737.pythonanywhere.com

It writes a new file next to the input, e.g. "Pixel Gun 3D-throwback.ipa",
which you install with lloader's "Import IPA" (then run it in LiveContainer).
"""
import sys, zipfile

ORIGINALS = [
    "http://pixelgunserver.com/~rilisoft/action.php",
    "https://secure.pixelgunserver.com/getBanList.php",
    "https://secure.pixelgunserver.com/promo_actions.php",
]

def replacement(orig, host):
    scheme = "https://" if orig.startswith("https://") else "http://"
    base = scheme + host
    pathlen = len(orig) - len(base)
    if pathlen < 1:
        raise SystemExit(
            f"Host '{host}' is too long for {orig!r} "
            f"(max {len(orig) - len(scheme) - 1} chars).")
    new = base + "/" + "a" * (pathlen - 1)
    assert len(new) == len(orig), (new, orig)
    return new

def patch_dll(data, host):
    count = 0
    for orig in ORIGINALS:
        new = replacement(orig, host)
        for enc in ("utf-16-le", "utf-8"):
            ob, nb = orig.encode(enc), new.encode(enc)
            n = data.count(ob)
            if n:
                data = data.replace(ob, nb)
                count += n
    return data, count

def main():
    if len(sys.argv) < 3:
        print("usage: python3 patch_ipa.py <input.ipa> <host> [output.ipa]")
        print("example: python3 patch_ipa.py game.ipa turki72737.pythonanywhere.com")
        return
    ipa = sys.argv[1]
    host = sys.argv[2].strip().rstrip("/")
    out = sys.argv[3] if len(sys.argv) > 3 else \
        (ipa[:-4] if ipa.lower().endswith(".ipa") else ipa) + "-throwback.ipa"

    with zipfile.ZipFile(ipa) as z:
        dlls = [n for n in z.namelist() if n.endswith("Assembly-CSharp.dll")]
        if not dlls:
            raise SystemExit("Assembly-CSharp.dll not found — is this a PG3D IPA?")
        dll = dlls[0]
        total = 0
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
            for info in z.infolist():
                data = z.read(info.filename)
                if info.filename == dll:
                    data, total = patch_dll(data, host)
                    if total == 0:
                        raise SystemExit(
                            "No backend URLs found to patch — wrong game version?")
                zo.writestr(info, data)

    print(f"Patched {total} URL reference(s).")
    print(f"Wrote: {out}")
    print(f"Server: http://{host}/  — install the new IPA with lloader > Import IPA.")

if __name__ == "__main__":
    main()
