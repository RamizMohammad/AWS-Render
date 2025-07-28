from fastapi import FastAPI, Request, BackgroundTasks, Query, Header, Depends
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from .Databaseconfig import ConfessServer
from .Model import *
from .Awake import keep_alive
from .Validator import ApiValidator
from .emailUtils import EmailManager
from .Modreator import ModeratorServer
from pathlib import Path
from uuid import uuid4
import datetime
import os
import time
import psutil
import socket
import json
import httpx

app = FastAPI()
server = ConfessServer()
validate = ApiValidator()
emailServer = EmailManager()
modratorServer = ModeratorServer()

#* Health datas
serverId = socket.gethostname()
process = psutil.Process(os.getpid())
startTime = time.time()

#* Directory setup
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

baseUrl = os.environ["BASE_URL"]
noti_url = os.environ["NOTI_URL"]
notiAPI = os.environ["NOTI_API_KEY"]

#! ----------- RESET PASSWORD ROUTES -----------

#* Primary HTML page (JS handles the token)
@app.get('/reset-password', response_class=HTMLResponse)
async def show_reset_form(request: Request, token: str = Query(default=None)):
    return templates.TemplateResponse("reset.html", {
        "request": request,
        "base_url": baseUrl
        }
    )

#* Redirect route: /reset-password/{token} → /reset-password?token=...
@app.get('/reset-password/{token}', response_class=HTMLResponse)
async def redirect_to_query_param(request: Request, token: str):
    return RedirectResponse(url=f"/reset-password?token={token}")

#* Token validation endpoint used by JS
@app.get('/validate-token/{token}')
async def validate_token(token: str):
    valid, msg = server.validateResetLink(token)
    return {"valid": valid, "message": msg if not valid else "Token is valid"}

#* Reset password endpoint called by JS
@app.post('/reset-password')
async def resetPassword(data: passwordResetModel):
    valid, result = server.validateResetLink(data.token)
    if not valid:
        return JSONResponse(status_code=400, content={"message": result})

    server.markTokenUsed(data.token)
    if server.updateUserPassword(result, data.newPassword):
        return {"message": "Password reset successful"}
    else:
        return JSONResponse(status_code=500, content={"message": "Failed to update password"})

#! ----------- USER MANAGEMENT ROUTES -----------

#* Route to create a new user
@app.post('/add-user')
async def addUser(data: addUserData, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False
        }
    alias = server.checkExistingAlaisName(data.aliasName)
    if(alias):
        return{
            "isAliasName": alias,
            "isUserCreated": False
        }
    else:
        result = server.createUser(data.model_dump(exclude_none=True))
        return {
            "isAliasName": False,
            "isUserCreated": result
        }

#* Route to check if the user availabel or not
@app.post('/check-user')
async def checkExistingUser(data: checkUserEmail, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False
        }
    result = server.checkUser(data.email)
    return {"message": result}

#* Route to delete the user
@app.post('/delete-user')
async def deleteTheUser(data: deleteExistingUser, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False
        }
    result = server.deleteExistingUser(data.email)
    return {"message": result}

#* Route to check if user available and pass enabled or not
@app.post('/check-userpass')
def checkUserAndPassword(data: checkUserAndPasswordModel, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False
        }
    isUser, isPassword, isBiometric = server.checkUserAndPassword(data.email)
    return{
        "isUser": isUser,
        "isPassword": isPassword,
        "isBiometric": isBiometric
    }

#* Route to check the correct password
@app.post('/check-password')
def checkPassword(data: checkPassword, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False
        }
    status = server.checkForCorrectPassword(
        data.email,
        data.password
    )
    return{
        "message": status
    }

#* Update biometrics status of users
@app.post('/biometric')
def changeBiometricStatus(data: checkUserEmail, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False
        }
    status = server.updateBiometricStatus(data.email)
    return{
        "message": status
    }

#* Add Password of user
@app.post('/add-password')
def UpdatePasswordState(data: addPassword, request:Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False
        }
    status = server.updateBioandPass(email=data.email, password=data.password, isBiometric=data.isBiometric)
    return{
        "message": status
    }

#* Password Change of the user
@app.post('/change-password')
def updateUserCurrentPassword(data: updatePassword, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False,
            "label": None
        }
    return server.updateUserCurrentPassword(
        email=data.email, 
        oldPassword=data.oldPassword, 
        newPassword=data.newPassword
        )

#* Update the profile
@app.post('/update-profile')
def updateProfile(data: updateProfile, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "status": False
        }
    return server.updateProfilePicture(email=data.email, profileLink=data.profileUrl)

#! ----------- PASSWORD RESET REQUEST FLOW -----------

#* Route to forgot the password
@app.post('/forgot-password')
async def requestUserPasswordReset(data: requestResetModel, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return { "message": False }

    if not server.checkUser(data.email):
        return JSONResponse(status_code=404, content={"success": False})

    token = server.passwordReset(data.email)
    if token:
        reset_link = f"{baseUrl}/reset-password/{token}"
        server.send_telegram_log(f"[Password Reset Link Generated]\nEmail: {data.email}\nLink: {reset_link}")

        # Email sending
        success = emailServer.send(
            to=data.email,
            subject="Reset Your Password",
            templateName="forgot.html",  # in /templates
            context={
                "name": data.email.split('@')[0].capitalize(),
                "reset_link": reset_link
            }
        )

        if success:
            return {"message": True}
        else:
            return {"message": False, "error": "Email failed to send"}

    return {"message": False, "error": "Token generation failed"}

#! ------------ Create Post -------------------------

#* Route to create the post
@app.post('/create-post')
async def addPost(data: postsDataModel, request: Request, background: BackgroundTasks):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False,
            "label": None
        }

    isStatus, Label = modratorServer.checkModration(data.post)
    if isStatus is True and Label is not None:
        if Label == "safe":
            aliasName, profileLink = server.aliasNameFinder(data.email)
            postData = {
                "postId": str(uuid4()),
                "email": data.email,
                "aliasName": aliasName,
                "profileLink": profileLink,
                "date": data.date,
                "post": data.post,
                "isComments": data.isComment
            }
            if server.addPost(postData):
                background.add_task(callNotiServer, data.email, aliasName)
                return{
                    "message": True,
                    "label": Label
                }
            else:
                return{
                    "message": False,
                    "label": Label
                }
        else:
            readable_label = Label.replace("_", " ")
            return{
                "message": False,
                "label": readable_label
            }
    if isStatus is not True or Label is None:
        return{
            "message": False,
            "label": None
        }

@app.post('/add-comments')
def addCommnets(data: commentsData, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "message": False,
            "label": None
        }

    isStatus, Label = modratorServer.checkModration(data.comment)
    if isStatus is True and Label is not None:
        if Label == "safe":
            aliasName, profileLink = server.aliasNameFinder(data.email)
            postData = {
                "commentId": str(uuid4()),
                "email": data.email,
                "aliasName": aliasName,
                "profileLink": profileLink,
                "date": data.date,
                "comment": data.comment,
            }
            if server.addComment(postId=data.postId, data=postData):
                # background.add_task(callNotiServer, data.email, aliasName)
                return{
                    "message": True,
                    "label": Label
                }
            else:
                return{
                    "message": False,
                    "label": Label
                }
        else:
            readable_label = Label.replace("_", " ")
            return{
                "message": False,
                "label": readable_label
            }
    if isStatus is not True or Label is None:
        return{
            "message": False,
            "label": None
        }

#!---------Post Fetch-----------------------------

@app.post('/fetch-allPosts')
def fetchAllPosts(data: fetchAllPosts, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return {
            "status": "error",
            "posts": []
        }
    return server.fetchAllPost(date=data.date, email=data.email)

#!----------------fetch my post---------------------

@app.post('/fetch-myPosts')
def fetchMyPosts(data: fetchMyPosts, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "status": "error",
            "posts": []
        }
    return server.fetchMyPosts(date=data.date, email=data.email)

#!----------------fetch comments--------------------

@app.post('/all-comments')
def fetchAllCommnets(data: fetchComment, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "status": "error",
            "comments": []
        }
    return server.allComments(postId=data.postId, date=data.date)

@app.post("/add-like")
def addLike(data: Like, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "message": False
        }
    return server.addLike(data=data.model_dump(exclude_none=True))

@app.post("/add-unlike")
def addUnlike(data: Like, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "message": False
        }
    return server.removeLike(data=data.model_dump(exclude_none=True))

#! ------------Profile Details----------------------

@app.post('/get-profile')
def getProfileDetails(data: checkUserEmail, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "message" : False,
            "email": None,
            "aliasName": None,
            "about": None,
            "profileLink": None
        }
    if not server.checkUser(data.email):
        return{
            "message" : False,
            "email": None,
            "aliasName": None,
            "about": None,
            "profileLink": None
        }
    profileLink, aliasName, about = server.getProfileDetails(data.email)
    if aliasName is not None and about is not None and profileLink is not None:
        return{
            "message": True,
            "email": data.email,
            "aliasName": aliasName,
            "about": about,
            "profileLink": profileLink
        }
    else:
        return{
            "message": False,
            "email": None,
            "aliasName": None,
            "about": None,
            "profileLink": None
        }

@app.post('/update-about')
def updateAbout(data: updateAboutData,request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "message": False,
            "label": None
        }
    isStatus, label = modratorServer.checkModration(post=data.about)
    if(isStatus):
        if(label == "safe"):
            result = server.updateAboutData(about=data.about, email=data.email)
            if(result):
                return{
                    "message": result,
                    "label": label
                }
            else:
                return{
                    "message": result,
                    "label": label
                }
        else:
            readable_label = label.replace("_", " ")
            return{
                "message": False,
                "label": readable_label
            }
    else:
        return{
            "message": False,
            "label": None
        }

#!---------------FCM-------------------------

@app.post('/fcm-token')
def saveFcmToken(data: saveFCM, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "message": False
        }
    return server.saveTheFcm(data.model_dump(exclude_none=True))

@app.post('/update-fcm')
def updateFcm(data: updateFcm, request: Request):
    if not validate.validate(request.headers.get("x-api-key")):
        return{
            "message": False
        }
    return

#! ----------- SYSTEM STATUS + KEEP ALIVE -----------

#* Home Route
@app.get('/')
async def homeRoute():
    return {"message": server.status}

#* Awake Route
@app.get('/jagte-raho')
async def serverInvoker():
    return JSONResponse(status_code=200, content={
        "message": "Abhi Hum Jinda Hai"
    })

#! ----------- BACKGROUND TASK (keep_alive thread) -----------

@app.on_event("startup")
def start_keep_alive():
    import threading
    threading.Thread(target=keep_alive, daemon=True).start()

#!--------------------Server Health-------------------

async def cors_health_preflight(
    request: Request,
    origin: str = Header(default="*"),
    access_control_request_method: str = Header(default=""),
    access_control_request_headers: str = Header(default="*"),
):
    if request.method == "OPTIONS":
        return JSONResponse(
            status_code=200,
            content={},
            headers={
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Methods": "GET, OPTIONS",
                "Access-Control-Allow-Headers": access_control_request_headers,
                "Access-Control-Max-Age": "86400"
            }
        )

def collect_health_data():
    cpu = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent
    load_avg = os.getloadavg() if hasattr(os, 'getloadavg') else (0.0, 0.0, 0.0)
    uptime = round(time.time() - startTime, 2)
    threads = process.num_threads()
    process_memory = round(process.memory_info().rss / (1024 ** 2), 2)

    return {
        "serverId": serverId,
        "cpu": cpu,
        "memory": memory,
        "disk": disk,
        "uptime": uptime,
        "loadAvg": {
            "1m": round(load_avg[0], 2),
            "5m": round(load_avg[1], 2),
            "15m": round(load_avg[2], 2)
        },
        "threads": threads,
        "processMemoryMB": process_memory,
        "active": True
    }

@app.api_route("/health", methods=["GET", "OPTIONS"])
async def get_health_route(
    request: Request,
    cors_response=Depends(cors_health_preflight)
):
    # Handle preflight CORS
    if request.method == "OPTIONS":
        return cors_response

    # Validate API key
    api_key = request.headers.get("x-api-key")
    if not validate.validate(api_key):
        return JSONResponse(
            status_code=401,
            content={"message": False, "error": "Invalid API key"}
        )

    # Collect and return health stats
    health_data = await run_in_threadpool(collect_health_data)

    return JSONResponse(
        status_code=200,
        content=health_data,
        headers={
            "X-Server-ID": serverId,
            "X-Response-Time": str(round(time.time(), 2)),
            "Access-Control-Allow-Origin": "*",  # for GET response
        }
    )

async def callNotiServer(sender_email: str, aliasName: str):
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                noti_url,
                json = {
                    "email": sender_email,
                    "aliasName": aliasName
                },
                headers={"x-api-key": notiAPI}
            )
    except Exception as e:
        server.send_telegram_log(e)