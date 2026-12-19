"""Veröffentlicht den fälligen Instagram-Karussell-Post aus schedule.json.
Läuft in GitHub Actions. Braucht das Secret IG_ACCESS_TOKEN (Instagram-User-Token,
Instagram API with Instagram Login, Berechtigung instagram_business_content_publish)."""
import json, os, sys, time, urllib.parse, urllib.request, datetime, zoneinfo

API = "https://graph.instagram.com/v25.0"
TOKEN = os.environ["IG_ACCESS_TOKEN"]
BASE = os.environ.get("SITE_URL", "https://tobiasrotter1-ui.github.io/pfoten-tipps/")
FORCE = os.environ.get("FORCE_ID", "").strip()
DRY = os.environ.get("DRY_RUN", "") == "true"

def call(method, path, params=None):
    data = urllib.parse.urlencode(params or {}).encode() if method == "POST" else None
    url = f"{API}/{path}" + ("" if method == "POST" or not params else "?" + urllib.parse.urlencode(params))
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": f"Bearer {TOKEN}"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit(f"API-Fehler {e.code} bei {method} {path}: {e.read().decode(errors='replace')}")

def wait_ready(cid):
    for _ in range(30):
        st = call("GET", cid, {"fields": "status_code"}).get("status_code")
        if st == "FINISHED": return
        if st in ("ERROR", "EXPIRED"): sys.exit(f"Container {cid} Status {st}")
        time.sleep(5)
    sys.exit(f"Container {cid} nicht fertig geworden")

schedule = json.load(open("schedule.json"))
published = json.load(open("published.json"))
done = {p["id"] for p in published}
today = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Berlin")).date().isoformat()
if FORCE:
    due = [p for p in schedule if p["id"] == FORCE]
else:
    due = [p for p in schedule if p["date"] <= today and p["id"] not in done]
if not due:
    print(f"{today}: nichts fällig."); sys.exit(0)
post = due[0]
print("Veröffentliche", post["id"], "mit", len(post["slides"]), "Folien")
me = call("GET", "me", {"fields": "user_id,username"})
ig = me["user_id"]; print("Konto:", me.get("username"))
if DRY:
    for s in post["slides"]: print("  ", BASE + s)
    print("Testlauf, nichts veröffentlicht."); sys.exit(0)
children = []
for s in post["slides"]:
    c = call("POST", f"{ig}/media", {"image_url": BASE + s, "is_carousel_item": "true"})["id"]
    children.append(c)
for c in children: wait_ready(c)
car = call("POST", f"{ig}/media", {"media_type": "CAROUSEL", "children": ",".join(children), "caption": post["caption"]})["id"]
wait_ready(car)
res = call("POST", f"{ig}/media_publish", {"creation_id": car})
print("Veröffentlicht, Media-ID", res.get("id"))
published.append({"id": post["id"], "media_id": res.get("id"), "at": datetime.datetime.now(datetime.timezone.utc).isoformat()})
json.dump(published, open("published.json", "w"), indent=1)
