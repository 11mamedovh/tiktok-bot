from datetime import datetime, time
import os
import re
import time as time_module
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
import requests

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "7281885209").strip()
EULER_API_KEY = os.getenv(
    "EULER_API_KEY",
    "Euler_VPRWa4jUHDzyfvalou1560k2mLUW8pH0pae6M3CfNr",
).strip()
PORT = int(os.getenv("PORT", "10000"))

TARGETS = [
    "https://vt.tiktok.com/ZS9arWKLdaPnk-SNMgR/",
    "https://vt.tiktok.com/ZS9ar716cRCYV-eMYUb/",
    "https://vt.tiktok.com/ZS9ar7JA1pMVH-A1i1Y/",
    "https://vt.tiktok.com/ZS9ar7ecJsXwf-8xNoU/",
    "https://vt.tiktok.com/ZS9ar72FsV5FQ-TP4cG/",
    "https://vt.tiktok.com/ZS9ar72EbtThC-zUbKv/",
    "https://vt.tiktok.com/ZS9ar7rEB1x1v-aO8d3/",
    "https://vt.tiktok.com/ZS9ar7DKyfWdj-Ozgur/",
    "https://vt.tiktok.com/ZS9ar7D52hrEM-YrIi7/",
    "https://vt.tiktok.com/ZS9ar7UKBHspS-bgjpz/",
    "https://vt.tiktok.com/ZS9ar7aPCA8ER-4KAjC/",
    "https://vt.tiktok.com/ZS9ar7CV2PQ57-KQehX/",
    "https://vt.tiktok.com/ZS9ar7VWMH5FD-ebhPd/",
    "https://vt.tiktok.com/ZS9ar7qUQPe9u-n8Cri/",
    "https://vt.tiktok.com/ZS9ar7qSFmJoH-IDTSg/",
    "https://vt.tiktok.com/ZS9ar7neQUyUL-yS67k/",
    "https://vt.tiktok.com/ZS9ar7GcmPRDf-Zvl4D/",
    "https://vt.tiktok.com/ZS9ar7KfEJxtw-BJdLP/",
    "https://vt.tiktok.com/ZS9arv1bFW5uh-McegA/",
    "https://vt.tiktok.com/ZS9arvdV1No9W-2BrVk/",
    "https://vt.tiktok.com/ZS9arvFR3j4KK-mgfG0/",
    "https://vt.tiktok.com/ZS9arvLK1GTxb-RPS96/",
    "https://vt.tiktok.com/ZS9arvFc1bYdM-S2wcw/",
    "https://vt.tiktok.com/ZS9arvjSbDK8f-8eeOY/",
]

SCAN_STEP_SECONDS = 10
MAX_DAILY_REQUESTS = 1440
START_HOUR = time(8, 0)
END_HOUR = time(23, 0)

TARGET_SECONDS_LEFT = 50
WINDOW_SECONDS = 5

EULER_BASE_URL = os.getenv("EULER_BASE_URL", "https://www.eulerstream.com").rstrip("/")


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        return


def start_web_server():
    server = HTTPServer(("0.0.0.0", PORT), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def send_telegram(text: str):
    if not BOT_TOKEN or not CHAT_ID:
        print("[WARN] BOT_TOKEN və ya CHAT_ID boşdur, mesaj göndərilmədi.", flush=True)
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={
                "chat_id": CHAT_ID,
                "text": text,
                "disable_web_page_preview": False,
            },
            timeout=15,
        )
        if resp.status_code != 200:
            print(f"[TG ERROR] Status {resp.status_code}: {resp.text}", flush=True)
    except Exception as e:
        print("Telegram xətası:", e, flush=True)


def extract_username_from_url(url: str) -> str:
    match = re.search(r"/@([A-Za-z0-9._]+)", url)
    if match:
        return match.group(1)
    path_parts = [p for p in urlparse(url).path.split("/") if p]
    for part in path_parts:
        if part.startswith("@"):
            return part[1:]
    return ""


def resolve_target(raw_target: str, cache: dict) -> tuple[str, str]:
    cleaned = raw_target.strip()
    if cleaned in cache:
        return cache[cleaned]

    if not cleaned.startswith(("http://", "https://")):
        uname = cleaned.lstrip("@").strip()
        live_url = f"https://www.tiktok.com/@{uname}/live" if uname else ""
        cache[cleaned] = (uname, live_url)
        return cache[cleaned]

    final_url = cleaned
    try:
        resp = requests.get(cleaned, allow_redirects=True, timeout=10)
        final_url = resp.url or cleaned
    except Exception:
        pass

    uname = extract_username_from_url(final_url)
    live_url = f"https://www.tiktok.com/@{uname}/live" if uname else final_url
    cache[cleaned] = (uname, live_url)
    return cache[cleaned]


def parse_seconds_left(item: dict) -> float | None:
    for key in ("seconds_left", "time_left", "remaining_seconds", "duration"):
        val = item.get(key)
        if isinstance(val, (int, float)):
            return float(val)

    now_ts = time_module.time()
    for ts_key in ("expires_at", "end_time", "expire_at", "expiry"):
        ts_val = item.get(ts_key)
        if isinstance(ts_val, (int, float)):
            if ts_val > 1e12:
                ts_val = ts_val / 1000.0
            diff = ts_val - now_ts
            if diff >= 0:
                return float(diff)
    return None


def extract_chest_from_payload(payload: dict, username: str, fallback_url: str):
    if not isinstance(payload, dict):
        return None

    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    is_live = data.get("is_live")
    if is_live is False:
        return None

    candidates = []
    for list_key in ("envelopes", "chests", "treasure_chests", "events", "items"):
        raw_list = data.get(list_key)
        if isinstance(raw_list, list):
            candidates.extend([x for x in raw_list if isinstance(x, dict)])

    for single_key in ("envelope", "chest", "treasure_chest", "active_envelope"):
        raw_single = data.get(single_key)
        if isinstance(raw_single, dict):
            candidates.append(raw_single)

    for item in candidates:
        sec_left = parse_seconds_left(item)
        if sec_left is None:
            continue

        chest_id = (
            item.get("id")
            or item.get("envelope_id")
            or item.get("chest_id")
            or f"{username}_{int(sec_left)}"
        )
        coins = (
            item.get("coins")
            or item.get("diamond_count")
            or item.get("value")
            or item.get("amount")
            or "Bilinmir"
        )
        participants = (
            item.get("participants")
            or item.get("participant_count")
            or item.get("max_users")
            or item.get("users_count")
            or "Bilinmir"
        )
        link = item.get("url") or item.get("live_url") or fallback_url

        return {
            "id": str(chest_id),
            "live": True,
            "coins": coins,
            "participants": participants,
            "seconds_left": sec_left,
            "url": link,
        }

    return None


def check_room_for_chest(username: str, fallback_url: str):
    target_label = f"@{username}" if username else fallback_url
    if not EULER_API_KEY:
        print(f"[WARN] {target_label}: EULER_API_KEY təyin edilməyib", flush=True)
        return None

    if not username:
        print(f"[SKIP] {fallback_url}: İstifadəçi adı çıxarıla bilmədi", flush=True)
        return None

    endpoint = f"{EULER_BASE_URL}/api/tiktok/live/room"
    headers = {
        "x-api-key": EULER_API_KEY,
        "Authorization": f"Bearer {EULER_API_KEY}",
        "Accept": "application/json",
    }
    params = {"uniqueId": username, "username": username}

    try:
        resp = requests.get(endpoint, headers=headers, params=params, timeout=12)
        if resp.status_code == 404:
            print(f"[OFFLINE] @{username}: Canlı yayım bağlıdır", flush=True)
            return None
        if resp.status_code != 200:
            print(f"[API WARN] @{username}: HTTP {resp.status_code}", flush=True)
            return None

        payload = resp.json()
        chest = extract_chest_from_payload(payload, username, fallback_url)
        if not chest:
            print(f"[LIVE/NO_CHEST] @{username}: Aktiv sandıq yoxdur", flush=True)
            return None
        return chest
    except Exception as e:
        print(f"[ERR] @{username}: Sorğu xətası - {e}", flush=True)
        return None


def is_within_active_hours() -> bool:
    now_time = datetime.utcnow().time()
    return START_HOUR <= now_time < END_HOUR


def format_chest_message(username: str, fallback_url: str, chest: dict) -> str:
    sec_left = int(round(float(chest.get("seconds_left", 0))))
    mins_left = sec_left // 60
    rem_secs = sec_left % 60
    coins = chest.get("coins", "Bilinmir")
    participants = chest.get("participants", "Bilinmir")
    link = chest.get("url") or fallback_url or f"https://www.tiktok.com/@{username}/live"
    account_text = f"@{username}" if username else link

    return (
        "🎁 Sandıq tapıldı!\n"
        f"👤 Hesab: {account_text}\n"
        f"💎 Dəyəri: {coins}\n"
        f"👥 İştirakçı sayı: {participants}\n"
        f"⏳ Qalan vaxt: {mins_left} dəq {rem_secs} san (~{sec_left} san)\n"
        f"🔗 Qoşulma linki: {link}"
    )


def rotation_loop():
    sent_ids = set()
    resolved_cache = {}
    idx = 0

    current_day = datetime.utcnow().date()
    daily_requests = 0

    while True:
        now = datetime.utcnow()

        if now.date() != current_day:
            current_day = now.date()
            daily_requests = 0

        if (
            TARGETS
            and is_within_active_hours()
            and daily_requests < MAX_DAILY_REQUESTS
        ):
            raw_target = TARGETS[idx % len(TARGETS)]
            idx += 1

            username, fallback_url = resolve_target(raw_target, resolved_cache)
            daily_requests += 1
            print(
                f"[REQ {daily_requests}/{MAX_DAILY_REQUESTS}] Yoxlanılır: {username or raw_target}",
                flush=True,
            )

            chest = check_room_for_chest(username, fallback_url)

            if chest and chest.get("live", True):
                chest_id = str(chest.get("id", "")).strip()
                sec_left = chest.get("seconds_left")

                if (
                    chest_id
                    and chest_id not in sent_ids
                    and isinstance(sec_left, (int, float))
                    and (TARGET_SECONDS_LEFT - WINDOW_SECONDS) <= sec_left <= TARGET_SECONDS_LEFT
                ):
                    sent_ids.add(chest_id)
                    send_telegram(format_chest_message(username, fallback_url, chest))

            if len(sent_ids) > 5000:
                sent_ids.clear()

        time_module.sleep(SCAN_STEP_SECONDS)


if __name__ == "__main__":
    start_web_server()
    rotation_loop()
                
