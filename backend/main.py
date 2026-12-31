"""Application FastAPI. Enregistre tous les routeurs, même encore vides."""

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.auth import router as auth_router
from backend.routes.administration import router as administration_router
from backend.routes.conversations import router as conversations_router
from backend.routes.documents import router as documents_router
from backend.routes.parc import router as parc_router
from backend.routes.tickets import router as tickets_router
from core.erreurs import ErreurMetier

app = FastAPI(title="ResolvIT")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api")
app.include_router(parc_router, prefix="/api")
app.include_router(tickets_router, prefix="/api")
app.include_router(conversations_router, prefix="/api")
app.include_router(documents_router, prefix="/api")
app.include_router(administration_router, prefix="/api")

_STATUTS = {
    "ACCES_REFUSE": 401,
    "TICKET_INTROUVABLE": 404,
    "EQUIPEMENT_INCONNU": 404,
    "EQUIPEMENT_NON_ATTRIBUE": 403,
}


@app.exception_handler(ErreurMetier)
async def erreur_metier(_request: Request, exc: ErreurMetier) -> JSONResponse:
    return JSONResponse(
        status_code=_STATUTS.get(exc.code, 400),
        content={"code": exc.code, "message": exc.message, "details": exc.details},
    )


@app.exception_handler(RequestValidationError)
async def erreur_validation(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "code": "DONNEES_INVALIDES",
            "message": "Les données envoyées sont invalides.",
            "details": {"erreurs": jsonable_encoder(exc.errors())},
        },
    )


@app.get("/api/sante")
def sante() -> dict:
    return {"statut": "ok"}
