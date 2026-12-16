def send_telegram(text: str):
    print(f"Token uzunlugu: {len(BOT_TOKEN)} | Chat ID: '{CHAT_ID}'", flush=True)
    if not BOT_TOKEN or not CHAT_ID:
        print("XETA: BOT_TOKEN ve ya CHAT_ID bosdur!", flush=True)
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": CHAT_ID, "text": text}, timeout=15)
        print(f"TG yaniti: {r.status_code} | {r.text}", flush=True)
    except Exception as e:
        print(f"TG xeta: {e}", flush=True)
        
