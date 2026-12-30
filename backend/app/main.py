import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.errors import DomainError
from app.routes.admin_auth import router as admin_auth_router
from app.routes.admin_films import router as admin_films_router
from app.routes.admin_reservations import router as admin_reservations_router
from app.routes.admin_screenings import router as admin_screenings_router
from app.routes.films import router as films_router
from app.routes.reservations import router as reservations_router
from app.routes.screenings import router as screenings_router


def create_app() -> FastAPI:
    origins = ["http://localhost:4321"]
    app = FastAPI(title="Cinema API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=[
            "*",
        ],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.exception_handler(DomainError)
    def domain_error_handler(_: Request, exc: Exception) -> JSONResponse:
        assert isinstance(exc, DomainError)
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.code})

    app.include_router(screenings_router)
    app.include_router(films_router)
    app.include_router(reservations_router)
    app.include_router(admin_auth_router)
    app.include_router(admin_screenings_router)
    app.include_router(admin_films_router)
    app.include_router(admin_reservations_router)
    return app


app = create_app()


def main() -> None:
    uvicorn.run("app.main:app", reload=True)


if __name__ == "__main__":
    main()
