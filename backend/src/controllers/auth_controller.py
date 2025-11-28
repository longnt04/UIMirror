import requests
from fastapi import HTTPException, Response, Request
from urllib.parse import urlencode
from src.config.settings import settings
from itsdangerous import URLSafeSerializer

serializer = URLSafeSerializer(settings.SESSION_SECRET, salt="figma-session")

def login(response: Response):
    scopes = [
        "file_content:read",
        "file_metadata:read",
        "current_user:read",
        "projects:read",
    ]
    scope_str = "%20".join(scopes)
    auth_url = (
        f"https://www.figma.com/oauth?"
        f"client_id={settings.FIGMA_CLIENT_ID}"
        f"&redirect_uri={settings.FIGMA_REDIRECT_URI}"
        f"&scope={scope_str}"
        f"&state=123&response_type=code"
    )
    response.status_code = 302
    response.headers["Location"] = auth_url
    return response

def callback(request: Request, code: str = None):
    if not code:
        raise HTTPException(status_code=400, detail="Authorization code is required")

    token_url = "https://api.figma.com/v1/oauth/token"
    params = {
        "client_id": settings.FIGMA_CLIENT_ID,
        "client_secret": settings.FIGMA_CLIENT_SECRET,
        "redirect_uri": settings.FIGMA_REDIRECT_URI,
        "code": code,
        "grant_type": "authorization_code",
    }

    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    resp = requests.post(token_url, data=urlencode(params), headers=headers)

    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail="Authentication failed")

    data = resp.json()
    session_token = serializer.dumps(data)
    response = Response(status_code=302)
    response.set_cookie("figma_session", session_token, httponly=True, samesite="lax")
    response.headers["Location"] = f"{settings.FRONTEND_URL}/dashboard"
    return response

def logout(response: Response):
    response.delete_cookie("figma_session")
    return {"success": True}

def get_auth_status(request: Request):
    token_cookie = request.cookies.get("figma_session")
    if not token_cookie:
        return {"isAuthenticated": False}

    try:
        data = serializer.loads(token_cookie)
        return {
            "isAuthenticated": True,
            "figmaToken": data,
            "user": {"id": data.get("user_id", "unknown")},
        }
    except Exception:
        return {"isAuthenticated": False}
