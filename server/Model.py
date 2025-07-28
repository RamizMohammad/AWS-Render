from pydantic import BaseModel, model_validator
from typing import Optional
from datetime import datetime
from .Databaseconfig import ConfessServer

server = ConfessServer()

class addUserData(BaseModel):
    email: str
    aliasName: str
    about: str
    date: str
    isPassword: bool
    isBiometric: bool
    isPro: bool
    profileLink: str
    password: Optional[str] = None

    @model_validator(mode='after')
    def passwordValidator(self) -> 'addUserData':
        if self.isPassword and not self.password:
            server.send_telegram_log("There is error in setting the password")
            raise ValueError("Password must be provided if isPassword is True")
        return self

class fetchAllPosts(BaseModel):
    date: str
    email: str

class saveFCM(BaseModel):
    email: str
    token: str
    status: str

class fetchMyPosts(BaseModel):
    date: str
    email: str

class updateAboutData(BaseModel):
    email: str
    about: str

class updateProfile(BaseModel):
    email: str
    profileUrl: str

class checkUserEmail(BaseModel):
    email: str

class deleteExistingUser(BaseModel):
    email: str

class requestResetModel(BaseModel):
    email: str

class passwordResetModel(BaseModel):
    token: str
    newPassword: str

class checkUserAndPasswordModel(BaseModel):
    email: str

class checkPassword(BaseModel):
    email: str
    password: str

class updatePassword(BaseModel):
    email: str
    oldPassword: str
    newPassword: str

class addPassword(BaseModel):
    email: str
    password: str
    isBiometric: bool

class postsDataModel(BaseModel):
    email: str
    post: str
    date: datetime
    isComment: bool

class commentsData(BaseModel):
    postId: str
    email: str
    date: datetime
    comment: str

class fetchComment(BaseModel):
    postId: str
    date: str
    
class postStatusModel(BaseModel):
    postId: str
    likeCount: int
    supportCount: int
    usBhaiCount: int

class Like(BaseModel):
    postId: str
    email: str

class updateFcm(BaseModel):
    email: str