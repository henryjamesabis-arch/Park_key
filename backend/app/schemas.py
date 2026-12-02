"""Request bodies. Fields have defaults so OUR messages (in the routers) are shown, not generic ones."""
from pydantic import BaseModel


class SendCodeIn(BaseModel):
    email: str = ""


class RegisterIn(BaseModel):
    first_name: str = ""
    middle_name: str = ""
    family_name: str = ""
    username: str = ""
    email: str = ""
    password: str = ""
    role: str = "user"
    plate_number: str | None = None
    route_id: int | None = None
    code: str = ""
    accepted_privacy: bool = False


class LoginIn(BaseModel):
    username: str = ""
    password: str = ""
    remember_me: bool = False
    trusted_token: str | None = None


class VerifyIn(BaseModel):
    challenge: str = ""
    code: str = ""
    remember_me: bool = False


class ResendIn(BaseModel):
    challenge: str = ""


class ForgotIn(BaseModel):
    identifier: str = ""


class ResetIn(BaseModel):
    identifier: str = ""
    code: str = ""
    new_password: str = ""


class FavoriteIn(BaseModel):
    route_id: int | None = None


class RouteIn(BaseModel):
    name: str = ""


class DriverRouteIn(BaseModel):
    route_id: int | None = None
