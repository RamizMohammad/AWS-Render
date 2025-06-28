import requests, time

def keep_alive():
    while True:
        try:
            requests.get("https://confess-br68.onrender.com/jagte-raho")
        except Exception as e:
            print("KeepAlive Error:", e)
        time.sleep(100)