import argparse
import ctypes
import socket
import time

import requests


EnumWindows = ctypes.windll.user32.EnumWindows
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
GetWindowText = ctypes.windll.user32.GetWindowTextW
GetWindowTextLength = ctypes.windll.user32.GetWindowTextLengthW
IsWindowVisible = ctypes.windll.user32.IsWindowVisible


def get_window_titles():
    titles = []

    def callback(hwnd, _):
        if not IsWindowVisible(hwnd):
            return True
        length = GetWindowTextLength(hwnd)
        if length == 0:
            return True
        buffer = ctypes.create_unicode_buffer(length + 1)
        GetWindowText(hwnd, buffer, length + 1)
        title = buffer.value.strip()
        if title:
            titles.append(title)
        return True

    EnumWindows(EnumWindowsProc(callback), 0)
    return titles


def detect_alerts(titles):
    text = " | ".join(title.lower() for title in titles)
    alerts = []

    if "youtube" in text:
        alerts.append("YouTube")

    if "chatgpt" in text or "chat gpt" in text:
        alerts.append("ChatGPT")

    return alerts


def post_status(server_url, system_name, alerts):
    response = requests.post(
        f"{server_url.rstrip('/')}/data",
        json={"system": system_name, "alerts": alerts},
        timeout=5,
    )
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser(description="Lab browser activity monitor")
    parser.add_argument("--server", default="http://127.0.0.1:5000", help="Flask server URL")
    parser.add_argument("--system", default=socket.gethostname(), help="System name to show in dashboard")
    parser.add_argument("--interval", type=int, default=5, help="Polling interval in seconds")
    args = parser.parse_args()

    print(f"Monitoring started for {args.system}")
    print(f"Sending updates to {args.server}")

    while True:
        titles = get_window_titles()
        alerts = detect_alerts(titles)

        try:
            result = post_status(args.server, args.system, alerts)
            print(f"[{time.strftime('%I:%M:%S %p')}] Sent: {result}")
        except requests.RequestException as exc:
            print(f"[{time.strftime('%I:%M:%S %p')}] Failed to send update: {exc}")

        time.sleep(args.interval)


if __name__ == "__main__":
    main()
