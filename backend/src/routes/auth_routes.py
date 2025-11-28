from fastapi import APIRouter, Response, Request, Query
from src.controllers import auth_controller

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.get("/login")
def login(response: Response):
    return auth_controller.login(response)

@router.get("/callback")
def callback(request: Request, code: str = Query(None)):
    return auth_controller.callback(request, code)

@router.post("/logout")
def logout(response: Response):
    return auth_controller.logout(response)

@router.get("/status")
def get_auth_status(request: Request):
    return auth_controller.get_auth_status(request)
