import firebase_admin
from firebase_admin import credentials, firestore, storage
import json, os, time, requests
import datetime
import uuid
from typing import Tuple
from fastapi import UploadFile
from .emailUtils import EmailManager
from .FormatMaker import formatMaker

class ConfessServer():
    def __init__(self):
        #* Initialize Firebase and Telegram credentials
        self.botToken = os.environ["BOT_TOKEN"]
        self.chatId = os.environ["CHAT_ID"]
        self.BUCKET_NAME = os.environ["BUCKET_NAME"]
        self.emailServer = EmailManager()
        self.formator = formatMaker()

        try:
            #* Initialize Firebase App only once
            if not firebase_admin._apps:
                cred_json = json.loads(os.environ["FIREBASE_CREDENTIALS"])
                cred = credentials.Certificate(cred_json)
                firebase_admin.initialize_app(
                    cred,
                    {'storageBucket': self.BUCKET_NAME}
                )
            self.db = firestore.client()
            self.bucket = storage.bucket()
            self.status = True
        except Exception as e:
            self.send_telegram_log(f"Firestore Connection failed:\n{e}")
            self.status = False

    #! ---------------------------------------------
    #! POST ALGORITHMS
    #! ---------------------------------------------

    #* Algorithm to add a new post
    def addPost(self, data: dict) -> bool:
        try:
            self.db.collection("Confession-Posts").add(data)
            return True
        except Exception as e:
            self.send_telegram_log(f"Error in post saving\n{e}")
            return False

    def aliasNameFinder(self, email: str):
        try:
            if(self.checkUser(email)):
                users = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
                for user in users:
                    detail = user.to_dict()
                    return detail.get("aliasName")
                return None
            return None
        except Exception as e:
            return None
    #! ──────────────────────────────────────────────
    #! 🧑‍💼 User Account Management
    #! ──────────────────────────────────────────────

    #* Algorithm to create a new user
    def createUser(self, data: dict) -> bool:
        try:
            self.db.collection("Confession-UserData").add(data)
            self.send_telegram_log(f"🎉 New user joined:\n{data}")
            name = data.get("name", "User")
            email = data.get("email")
            joined = data.get("date")

            if email:
                success = self.emailServer.send(
                    to=email,
                    subject="Welcome to Our Platform",
                    templateName="welcome.html",
                    context={
                        "name": name,
                        "email": email,
                        "date": joined
                    }
                )
                if success:
                    self.send_telegram_log(f"✅ Welcome email sent to {email}")
                else:
                    self.send_telegram_log(f"❌ Failed to send welcome email to {email}")
            return True
        except Exception as e:
            self.send_telegram_log(f"❌ CreateUser Error:\n{e}")
            return False

    #* Algorithm to check the available user
    def checkUser(self, email: str) -> bool:
        #! Check if a user exists in Firestore by email.
        try:
            user = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for _ in user:
                return True
            return False
        except Exception as e:
            self.send_telegram_log(f"CheckUser Error:\n{e}")
            return False

    #* Algorithm to delete the user
    def deleteExistingUser(self, email: str) -> bool:
        try:
            posts = self.db.collection("Confession-Posts").where("email", "==", email).stream()
            for post in posts:
                self.db.collection("Confession-Posts").document(post.id).delete()

            users = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            userErased = False
            for user in users:
                self.db.collection("Confession-UserData").document(user.id).delete()
                userErased = True

            if userErased:
                emailManager = EmailManager(log_func=self.send_telegram_log)
                emailSent = emailManager.send(
                    to=email,
                    subject="Your Confess Account Has Been Deleted",
                    templateName="delete.html",
                    context={
                        "name": email.split('@')[0].capitalize()
                    }
                )
                if not emailSent:
                    self.send_telegram_log(f"⚠️ User deleted but failed to send deletion email to {email}")
                return True
            return False

        except Exception as e:
            self.send_telegram_log(f"❌ Error deleting user {email}:\n{e}")
            return False

    #* Algoritm to update the password
    def updateUserPassword(self, email: str, new_password: str):
        #! Update a user's password.
        try:
            users = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for user in users:
                self.db.collection("Confession-UserData").document(user.id).update({
                    "password": new_password
                })
                return True
            return False
        except Exception as e:
            self.send_telegram_log(f"Error updating password:\n{e}")
            return False
        
    def checkExistingAlaisName(self, alais: str) -> bool:
        try:
            alaisCheck = self.db.collection("Confession-UserData").where("aliasName", "==", alais).limit(1).stream()
            for  _ in alaisCheck:
                return True
            return False
        except Exception as e:
            self.send_telegram_log(f"We got an error:\n{e}")

    #! ----------------------------------------------
    #! Details Fetcher
    #! ----------------------------------------------

    def getProfileDetails(self, email: str):
        try:
            data = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for doc in data:
                details = doc.to_dict()
                aliasName = details.get("aliasName")
                about = details.get("about")
                return aliasName,about
            return None, None
        except Exception as e:
            self.send_telegram_log(f"Found error in fetching details\n{e}")
            return None, None

    def updateAboutData(self, about: str, email: str) -> bool:
        try:
            data = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for docs in data:
                docs.reference.update({"about": about})
                return True
            self.send_telegram_log(f"No User found on email:\n{email}")
            return False
        except Exception as e:
            self.send_telegram_log(f"Got an error over server:\n{e}")
            return False

    #! ──────────────────────────────────────────────
    #!🔐 Password Reset Workflow
    #! ──────────────────────────────────────────────

    def passwordReset(self, email: str):
        #! Generate and store a password reset token.
        token = str(uuid.uuid4())
        now = datetime.datetime.utcnow().isoformat()
        data = {
            "email": email,
            "token": token,
            "createdAt": now,
            "used": False,
            "usedAt": None
        }

        try:
            self.db.collection("PasswordResetToken").document(token).set(data)
            return token
        except Exception as e:
            self.send_telegram_log(f"Error creating a link:\n{e}")
            return None

    def validateResetLink(self, token: str):
        #! Validate reset token and check expiry (10 mins) and usage.
        try:
            doc = self.db.collection("PasswordResetToken").document(token).get()
            if not doc.exists:
                return False, "Invalid Token"

            data = doc.to_dict()
            now = datetime.datetime.utcnow()
            created = datetime.datetime.fromisoformat(data["createdAt"])

            if not data["used"]:
                if (now - created).total_seconds() > 600:
                    return False, "Token expired (10 mins)"
                return True, data["email"]
            else:
                return False, "Token already used"

        except Exception as e:
            self.send_telegram_log(f"Error in validating token:\n{e}")
            return False, "Validation Error"

    def markTokenUsed(self, token: str):
        #! Mark a password reset token as used.
        try:
            self.db.collection("PasswordResetToken").document(token).update({
                "used": True,
                "usedAt": datetime.datetime.utcnow().isoformat()
            })
        except Exception as e:
            self.send_telegram_log(f"Error marking token:\n{e}")

    def updateUserCurrentPassword(self, email: str, oldPassword: str, newPassword: str):
        try:
            if(self.checkForCorrectPassword(email=email, password=oldPassword)):
                docs = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
                for doc in docs:
                    doc.reference.update({"password": newPassword})
                    return{
                        "message": True,
                        "label": "done"
                    }
                return{
                    "message": False,
                    "label": None
                }
            else:
                return{
                    "message": True,
                    "label": "wrong"
                }
        except Exception as e:
            self.send_telegram_log(f"There is an error:\n{e}")
            return{
                "message": False,
                "label": None
            }

    #!--------------------------------------------
    #! Post Fetch
    #!--------------------------------------------

    def fetchAllPost(self, date: str = "", isNewer: bool = False, postLimit: int = 10):
        debug_logs = []
        try:
            debug_logs.append(f"[fetchAllPost] Called with date={date}, isNewer={isNewer}, postLimit={postLimit}")
            postFetchReference = self.db.collection("Confession-Posts")
            posts = []

            if not date or date.lower() == "empty":
                debug_logs.append("[fetchAllPost] First load. Fetching latest posts...")
                query = postFetchReference.order_by("date", direction=firestore.Query.DESCENDING).limit(postLimit)
            else:
                try:
                    last_dt = datetime.datetime.fromisoformat(date)
                    debug_logs.append(f"[fetchAllPost] Parsed date: {last_dt}")
                except Exception as e:
                    debug_msg = f"[fetchAllPost] Invalid date format: {e}"
                    self.send_telegram_log("\n".join(debug_logs + [debug_msg]))
                    return {"status": "error", "posts": [], "message": debug_msg}

                if isNewer:
                    debug_logs.append("[fetchAllPost] Fetching newer posts...")
                    query = postFetchReference \
                        .where("date", ">", last_dt) \
                        .order_by("date", direction=firestore.Query.ASCENDING) \
                        .limit(postLimit)
                else:
                    debug_logs.append("[fetchAllPost] Fetching older posts...")
                    query = postFetchReference \
                        .where("date", "<", last_dt) \
                        .order_by("date", direction=firestore.Query.DESCENDING) \
                        .limit(postLimit)

            docs = list(query.stream())
            debug_logs.append(f"[fetchAllPost] Fetched {len(docs)} documents")

            if isNewer:
                docs.reverse()

            for doc in docs:
                data = doc.to_dict()
                post_date = data.get("date")
                debug_logs.append(f"[fetchAllPost] Post ID: {data.get('postId')} | Date: {post_date}")
                formatted_post = {
                    "aliasName": data.get("aliasName", "Anonymous"),
                    "post": data.get("post", ""),
                    "email": data.get("email", ""),
                    "postId": data.get("postId", ""),
                    "date": post_date,
                    "formatDate": self.formator.dateFormatMaker(post_date) if post_date else "Unknown",
                }
                posts.append(formatted_post)

            status = "done" if posts else "empty"
            debug_logs.append(f"[fetchAllPost] Final status: {status}")
            self.send_telegram_log("\n".join(debug_logs))
            return {"status": status, "posts": posts}

        except Exception as e:
            debug_msg = f"[fetchAllPost] Error: {e}"
            self.send_telegram_log("\n".join(debug_logs + [debug_msg]))
            return {"status": "error", "posts": [], "message": str(e)}


    #!----------------------------------------------
    #! Fetch my posts
    #!----------------------------------------------

    def fetchMyPosts(self, date: str, topDate: bool, endDate: bool, email: str, postLimit: int = 10):
        try:
            postFetchReference = self.db.collection("Confession-Posts")
            posts = []

            if email:
                postFetchReference = postFetchReference.where("email", "==", email)

            if not date or date.lower() == "empty":
                query = postFetchReference.order_by("date", direction=firestore.Query.DESCENDING).limit(postLimit)
                docs = list(query.stream())

            else:
                try:
                    last_dt = datetime.datetime.fromisoformat(date)
                except Exception:
                    return {"status": "error", "posts": [], "message": "Invalid date format"}

                if endDate:
                    # Fetch newer posts (ASCENDING)
                    query = postFetchReference\
                        .order_by("date", direction=firestore.Query.ASCENDING)\
                        .start_after([last_dt])\
                        .limit(postLimit)
                    docs = list(query.stream())[::-1]  # Reverse to maintain descending UI order

                elif topDate:
                    # Fetch older posts (DESCENDING)
                    query = postFetchReference\
                        .order_by("date", direction=firestore.Query.DESCENDING)\
                        .start_after([last_dt])\
                        .limit(postLimit)
                    docs = list(query.stream())

                else:
                    return {
                        "status": "error",
                        "message": "Either topDate or endDate must be true",
                        "posts": []
                    }

            for doc in docs:
                data = doc.to_dict()
                raw_date = data.get("date", "")
                iso_date = raw_date.isoformat() if hasattr(raw_date, "isoformat") else str(raw_date)

                formatted_post = {
                    "aliasName": data.get("aliasName", "Anonymous"),
                    "post": data.get("post", ""),
                    "email": data.get("email", ""),
                    "postId": data.get("postId", ""),
                    "date": iso_date,
                    "formatDate": self.formator.dateFormatMaker(raw_date)
                }

                posts.append(formatted_post)

            return {
                "status": "done" if posts else "empty",
                "posts": posts
            }

        except Exception as e:
            return {
                "status": "error",
                "posts": [],
                "message": str(e)
            }

    #! ---------------------------------------------
    #! Chech for password protection
    #! ---------------------------------------------

    def checkUserAndPassword(self, email: str) -> Tuple[bool, bool, bool]:
        try:
            docs = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for doc in docs:
                userData = doc.to_dict()
                return True, userData.get('isPassword', False), userData.get("isBiometric")
            return False, False, False
        except Exception as e:
            self.send_telegram_log(f"Error in checking password:\n{e}")
            return False, False, False
        
    def checkForCorrectPassword(self, email:str, password: str) -> bool:
        if not self.checkUser(email):
            return False
        
        try:
            users = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for user in users:
                data = user.to_dict()
                if(data.get("password") == password):
                    return True
            return False
        except Exception as e:
            self.send_telegram_log(f"Error in checking password:\n{e}")
            return False

    def updateBiometricStatus(self, email: str):
        try:
            docs = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for doc in docs:
                doc_ref = self.db.collection("Confession-UserData").document(doc.id)
                userdata = doc.to_dict()
                if "isBiometric" not in userdata or not isinstance(userdata["isBiometric"], bool):
                    return False  # Field missing or not boolean
                new_status = not userdata["isBiometric"]
                doc_ref.update({"isBiometric": new_status})
                return True
            return False
        except Exception as e:
            self.send_telegram_log("There is an error: " + str(e))
            return False

    def updateBioandPass(self, email: str, password: str, isBiometric: bool) -> bool:
        try:
            docs = self.db.collection("Confession-UserData").where("email", "==", email).limit(1).stream()
            for doc in docs:
                doc.reference.update({
                    "isPassword": True,
                    "isBiometric": isBiometric,
                    "password": password
                })
                return True
            return False  # No matching document found
        except Exception as e:
            self.send_telegram_log("There is an error in updateBioandPass: " + str(e))
            return False

    #!-----------------------------------------------
    #! Logs Saver
    #!-----------------------------------------------

    def saveTheServerLogs(self, logs:str):
        self.db.collection("Logs-Data").add({
            "log": logs,
            "timestamp": datetime.datetime.utcnow().isoformat()
        })
        
    #! ──────────────────────────────────────────────
    #! 📢 Telegram Bot Logging
    #! ──────────────────────────────────────────────

    def send_telegram_log(self, message: str):
        #! Send logs or errors to the configured Telegram bot.
        self.saveTheServerLogs(f"Confess Server Errors\n{message}")
        try:
            if self.botToken and self.chatId:
                url = f"https://api.telegram.org/bot{self.botToken}/sendMessage"
                payload = {
                    "chat_id": self.chatId,
                    "text": f"[ConfessBot Error Server]\n{message}"
                }
                requests.post(url, data=payload)
        except Exception as e:
            print("Telegram Logging Failed:", e)
