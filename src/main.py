import logging
import sys
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from src.config import settings
from src.api.endpoints import router as nba_router

# Setup Logging Configuration
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("NBAEngine")

# Initialize FastAPI App
app = FastAPI(
    title="AI-Powered Collections Next Best Action (NBA) Engine",
    description="Production-grade decision-making agent pipeline for recovery, compliance, and fraud check.",
    version="1.0.0",
)

# Enable CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Root Endpoint to serve UI Dashboard
@app.get("/")
def read_root():
    return FileResponse("src/static/index.html")

# Register Endpoints
app.include_router(nba_router)

# Mount Static Directory
app.mount("/static", StaticFiles(directory="src/static"), name="static")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception caught: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": f"An internal system error occurred: {str(exc)}"}
    )

if __name__ == "__main__":
    import uvicorn
    logger.info(f"Starting NBA Engine on {settings.HOST}:{settings.PORT}")
    uvicorn.run(
        "src.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
