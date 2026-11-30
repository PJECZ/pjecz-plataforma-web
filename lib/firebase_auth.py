"""
Firebase Auth, verificación estricta de ID tokens

Sin audience, google-auth solo valida la firma de Google y la caducidad,
por lo que acepta tokens de CUALQUIER proyecto de Firebase. Aquí se valida:

- La firma, la caducidad y el audience (nuestro proyecto de Firebase)
- El emisor (iss) de nuestro proyecto
- El proveedor de identidad (sign_in_provider) permitido
- El email_verified para google.com (NO para microsoft.com, las cuentas
  de @coahuila.gob.mx llegan con email_verified=false)

El ID del proyecto se toma de la variable de entorno FIREBASE_PROJECT_ID,
si no está definida, de FIREBASE_PROJECTID. Si ninguno está
definido se rechazan TODOS los tokens.
"""

import os
from typing import Optional

import google.auth.transport.requests
import google.oauth2.id_token
from flask import current_app

HTTP_REQUEST = google.auth.transport.requests.Request()

PROVEEDORES_PERMITIDOS = {"google.com", "microsoft.com", "github.com"}

firebase_auth = {
    "apiKey": os.environ.get("FIREBASE_APIKEY", ""),
    "authDomain": os.environ.get("FIREBASE_AUTHDOMAIN", ""),
    "databaseURL": os.environ.get("FIREBASE_DATABASEURL", ""),
    "projectId": os.environ.get("FIREBASE_PROJECTID", ""),
    "storageBucket": os.environ.get("FIREBASE_STORAGEBUCKET", ""),
    "messagingSenderId": os.environ.get("FIREBASE_MESSAGINGSENDERID", ""),
    "appId": os.environ.get("FIREBASE_APPID", ""),
    "measurementId": os.environ.get("FIREBASE_MEASUREMENTID", ""),
}


def get_firebase_project_id() -> str:
    """Obtener el ID del proyecto de Firebase"""
    project_id = os.getenv("FIREBASE_PROJECT_ID", "").strip()
    if project_id == "":
        project_id = os.getenv("FIREBASE_PROJECTID", "").strip()
    return project_id


def verificar_token_firebase(token: str) -> Optional[dict]:
    """Verificar el ID token de Firebase, entrega los claims o None si se rechaza"""
    project_id = get_firebase_project_id()
    if project_id == "":
        current_app.logger.error("LOGIN_TOKEN_RECHAZADO motivo=FIREBASE_PROJECT_ID no está definido")
        return None
    try:
        claims = google.oauth2.id_token.verify_firebase_token(token, HTTP_REQUEST, audience=project_id)
    except Exception as error:
        current_app.logger.warning("LOGIN_TOKEN_RECHAZADO motivo=%s", error)
        return None
    if not claims:
        return None
    if claims.get("iss") != f"https://securetoken.google.com/{project_id}":
        current_app.logger.warning("LOGIN_TOKEN_RECHAZADO iss=%s", claims.get("iss"))
        return None
    proveedor = claims.get("firebase", {}).get("sign_in_provider")
    if proveedor not in PROVEEDORES_PERMITIDOS:
        current_app.logger.warning("LOGIN_TOKEN_RECHAZADO proveedor=%s email=%s", proveedor, claims.get("email"))
        return None
    if proveedor == "google.com" and not claims.get("email_verified"):
        current_app.logger.warning("LOGIN_TOKEN_RECHAZADO email_verified=false email=%s", claims.get("email"))
        return None
    return claims
