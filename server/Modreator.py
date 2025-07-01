import requests
from .Model import postsDataModel
import os
from .Databaseconfig import ConfessServer

class ModeratorServer:
    def __init__(self):
        self.modalBaseUrl = os.environ["MODAL_URL"]
        self.modalKey = os.environ["MODEL_CLIENT_API"]
        self.logsServer = ConfessServer()

    def checkModration(self, post: str):
        try:
            response = requests.post(
                self.modalBaseUrl,
                headers={
                    "Content-Type": "application/json",
                    "client-api-key": self.modalKey
                },
                json={
                    "post": post
                }
            )

            if(response.status_code == 200):
                result = response.json()
                label = result.get("label")
                return True,label
            else:
                self.logsServer.send_telegram_log(f"modration error")
                return False, None
        except Exception as e:
            self.logsServer.send_telegram_log("modration error not connected to server")
            return False, None
