import logging
from typing import Any

import sentry_sdk
from config import get_settings
from core.admin.profile.router import router as admin_profile_router
from core.users.auth.router import router as auth_router
from core.users.profile.router import router as user_profile_router
from core.webhooks.workos.router import router as workos_webhook_router
from core.test_levels.router import router as test_levels_router
from core.passages.router import router as passages_router
from core.questions.router import router as questions_passage_router, questions_router
from core.contact_form.router import router as contact_form_router
from core.analytics.router import router as analytics_router
from core.setup.router import router as setup_router
from fastapi import FastAPI, APIRouter, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

sentry_sdk.init(
    dsn="https://17f55def21f7af1e101cdbcd842c1d6f@o4510211785490432.ingest.us.sentry.io/4510211786407936",
    send_default_pii=True,
    enable_logs=True,
    traces_sample_rate=1.0,
    profile_session_sample_rate=1.0,
    profile_lifecycle="trace",
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

environment = get_settings().environment
_root = "" if environment == "development" else "/Prod"
_openapi_url = f"{_root}/openapi.json" if _root else "/openapi.json"
_redoc_url = f"{_root}/redoc" if _root else "/redoc"
_docs_path = f"{_root}/apidocs" if _root else "/apidocs"

app = FastAPI(
  root_path=_root,
  title="EnglishScholars API",
  version="1.0.0",
  docs_url=_docs_path,
  openapi_url=_openapi_url,
  redoc_url=_redoc_url,
)

from fastapi.responses import JSONResponse

@app.get("/openapi.json", include_in_schema=False)
def openapi_unprefixed():
    return JSONResponse(app.openapi())

if _openapi_url != "/openapi.json":
    @app.get(f"{_openapi_url}", include_in_schema=False)
    def openapi_prefixed():
        return JSONResponse(app.openapi())


#CORS and mounting routers
logger.info("Configuring CORS middleware")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
logger.info("CORS middleware configured")

app.include_router(user_profile_router)
app.include_router(admin_profile_router)
app.include_router(workos_webhook_router)
app.include_router(auth_router)
app.include_router(test_levels_router, prefix="/api")
app.include_router(passages_router, prefix="/api")
app.include_router(questions_passage_router, prefix="/api")
app.include_router(questions_router, prefix="/api")
app.include_router(contact_form_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(setup_router, prefix="/api")

@app.on_event("startup")
async def startup_event() -> None:
    settings = get_settings()
    logger.info(
        "EnglishScholars API starting in %s environment with region %s",
        settings.environment,
        settings.aws_region,
    )

@app.on_event("shutdown")
async def shutdown_event() -> None:
    logger.info("EnglishScholars API shutdown sequence completed")

@app.get("/docs", include_in_schema=False)
async def spotlight_docs() -> HTMLResponse:
    openapi_url = "/openapi.json"
    logger.info("Serving Stoplight Elements documentation")
    html_content = f"""
<!doctype html>
<html lang=\"en\">
  <head>
    <meta charset=\"utf-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
    <title>EnglishScholars API Docs</title>
    <script src="https://unpkg.com/@stoplight/elements/web-components.min.js"></script>
    <link rel=\"stylesheet\" href=\"https://unpkg.com/@stoplight/elements/styles.min.css\">
  </head>
  <body>
    <elements-api apiDescriptionUrl=\"{openapi_url}\" router=\"hash\" />
  </body>
</html>
"""
    return HTMLResponse(content=html_content)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root() -> HTMLResponse:
    logger.info("Serving landing page")
    _root = app.root_path.rstrip("/") if app.root_path else ""
    _docs_href = f"{_root}/apidocs" if _root else "/apidocs"
    _redoc_href = f"{_root}/redoc" if _root else "/redoc"
    html_content = f"""
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>EnglishScholars API</title>
    <style>
      body {{ font-family: Arial, sans-serif; margin: 40px; }}
      h1 {{ color: #1f2937; }}
      ul {{ list-style-type: none; padding: 0; }}
      li {{ margin: 8px 0; }}
      a {{ color: #2563eb; text-decoration: none; }}
      a:hover {{ text-decoration: underline; }}
    </style>
  </head>
  <body>
    <h1>EnglishScholars API</h1>
    <p>Welcome to the EnglishScholars backend.</p>
    <ul>
      <li><a href="/docs">Stoplight Docs</a></li>
      <li><a href="{_docs_href}">Swagger UI</a></li>
      <li><a href="{_redoc_href}">Redoc</a></li>
      <li><a href="/health">Health Check</a></li>
    </ul>
  </body>
</html>
"""
    return HTMLResponse(content=html_content)

@app.get("/health")
async def health_check() -> dict[str, Any]:
    logger.info("Health check requested")
    return {"status": "healthy"}
