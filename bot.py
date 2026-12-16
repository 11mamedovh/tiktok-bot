import os
import time
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHAT_ID = os.environ.get("CHAT_ID", "").strip()
PORT = int(os.environ.get("PORT", "10000"))
INTERVAL_SECONDS = 50


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, format, *args):
        return


def start_http_server():
    server = HTTPServer(("0.0.0.0", PORT), HealthHandler)
    print(f"HTTP server {PORT} portunda basladi.", flush=True)
    server.serve_forever()


def send_telegram(text: str):
    print(f"Token uzunlugu: {len(BOT_TOKEN)} | Chat ID: '{CHAT_ID}'", flush=True)
    if not BOT_TOKEN or not CHAT_ID:
        print("XETA: BOT_TOKEN ve ya CHAT_ID bosdur!", flush=True)
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": text},
            timeout=15,
        )
        print(f"TG cavab: {r.status_code} | {r.text}", flush=True)
    except Exception as e:
        print(f"TG xeta: {e}", flush=True)


def check_tiktok_chests():
    # Bura daha sonra TikTok canlı yayın / sandıq yoxlama məntiqini əlavə edəcəyik
    return None


def main():
    threading.Thread(target=start_http_server, daemon=True).start()
    send_telegram("Bot işə düşdü və 50 saniyəlik dövr başladı.")

    say = 0
    while True:
        say += 1
        print(f"50 saniyelik dovr isleyir... (#{say})", flush=True)
        chest_info = check_tiktok_chests()
        if chest_info:
            send_telegram(chest_info)
        else:
            send_telegram(f"Dövr #{say} aktivdir (50 san).")
        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
    
