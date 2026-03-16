from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from app.database import Base, engine, get_db
from app.config import settings
from app.routers import auth_router, clients_router, invoices_router, payments_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(clients_router)
app.include_router(invoices_router)
app.include_router(payments_router)

# Startup event to create tables
@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)