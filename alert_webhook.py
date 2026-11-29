import os
import time

import requests

WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")


def send_alert(message):
    payload = {
        "text": message,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if not WEBHOOK_URL:
        print("[ALERT - no WEBHOOK_URL set, printing only]", message)
        return False
    try:
        response = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        response.raise_for_status()
        print("[ALERT SENT]", message)
        return True
    except requests.RequestException as error:
        print("[ALERT FAILED]", error)
        return False
