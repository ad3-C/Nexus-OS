import os
import json
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# 1. ABSOLUTE PATH (PythonAnywhere ke liye sabse zaruri)
BASE_DIR = "/home/Adrpy/nexus-final"
DB_PATH = os.path.join(BASE_DIR, "nexus.db")

# 2. PURELY SYNCHRONOUS SQLite (No aiosqlite, No MissingGreenlet error)
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Settlement(Base):
    __tablename__ = "settlements"
    id = Column(Integer, primary_key=True, index=True)
    total_generated = Column(Float, default=42891.45)
    deposited = Column(Float, default=15000.00)
    remaining = Column(Float, default=27891.45)
    last_updated = Column(DateTime, default=datetime.utcnow)

# Database tables create karein
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Nexus OS Final")

# 3. Frontend Serve karein
@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    with open(os.path.join(BASE_DIR, "index.html"), "r", encoding="utf-8") as f:
        return f.read()

# 4. Dashboard API
@app.get("/api/dashboard")
def get_dashboard():
    db = SessionLocal()
    settlement = db.query(Settlement).order_by(Settlement.id.desc()).first()
    db.close()
    
    if not settlement:
        settlement = Settlement()
    
    current_total = settlement.total_generated + 12.50
    current_remaining = current_total - settlement.deposited
    
    return {
        "total_generated": current_total, 
        "deposited": settlement.deposited, 
        "remaining": current_remaining,
        "platforms": [
            {"name": "YouTube", "icon": "fa-youtube", "color": "text-red-500", "revenue": 18500.20},
            {"name": "TikTok", "icon": "fa-tiktok", "color": "text-pink-500", "revenue": 12300.50}
        ]
    }

# 5. Deposit API
@app.post("/api/deposit")
async def process_deposit(request: Request):
    data = await request.json()
    amount = float(data.get("amount", 0))
    
    db = SessionLocal()
    last = db.query(Settlement).order_by(Settlement.id.desc()).first()
    
    new_deposited = last.deposited + amount
    new_remaining = max(0, last.total_generated - new_deposited)
    
    new_record = Settlement(
        total_generated=last.total_generated, 
        deposited=new_deposited, 
        remaining=new_remaining, 
        last_updated=datetime.utcnow()
    )
    db.add(new_record)
    db.commit()
    db.close()
    
    return {"status": "success", "new_deposited": new_deposited, "new_remaining": new_remaining}
