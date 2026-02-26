from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from database import engine, SessionLocal
import models
from datasets.service import seed_datasets
from auth.router import router as auth_router
from datasets.router import router as datasets_router
from agent.pricing import router as pricing_router
from agent.task_generator import router as task_router
from agent.vision import router as vision_router
from agent.chat import router as chat_router

# Create all tables
models.Base.metadata.create_all(bind=engine)

# Seed initial data
with SessionLocal() as session:
    seed_datasets(session)

app = FastAPI(
    title="DataChain Marketplace API",
    description="Decentralized AI-powered data marketplace backend",
    version="1.0.0",
)

# CORS — allow the frontend to call from file:// and localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router)
app.include_router(datasets_router)
app.include_router(pricing_router)
app.include_router(task_router)
app.include_router(vision_router)
app.include_router(chat_router)


@app.get("/", tags=["health"])
def health():
    return {
        "status": "online",
        "service": "DataChain Marketplace API",
        "version": "1.0.0",
    }
