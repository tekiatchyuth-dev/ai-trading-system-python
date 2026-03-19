"""
FastAPI application entry point.
Run: uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router
from config import CONFIG

app = FastAPI(
    title="Multi-Agent AI Trading System",
    description="AI-powered trading signal engine for Indian stock markets",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/")
def root():
    return {
        "message": "Multi-Agent AI Trading System",
        "docs": "/docs",
        "api": "/api",
        "ui": "Run `streamlit run ui/app.py` for the dashboard",
    }
