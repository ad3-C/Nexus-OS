import os
import json
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

# --- PERMANENT DATABASE SETUP ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "nexus_real.db")
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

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

class ContentLog(Base):
    __tablename__ = "content_logs"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(String)
    content = Column(String)
    status = Column(String, default="Verified")

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Nexus OS Foundation")

# 1. Frontend Serve
@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

# 2. Dashboard API
@app.get("/api/dashboard")
async def get_dashboard():
    db = SessionLocal()
    settlement = db.query(Settlement).order_by(Settlement.id.desc()).first()
    db.close()
    if not settlement: settlement = Settlement()
    
    # Live simulation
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

# 3. Deposit API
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

# 4. Offline Export API
@app.get("/api/export-offline")
async def export_offline():
    db = SessionLocal()
    logs = db.query(ContentLog).all()
    db.close()
    manifest = {"date": datetime.utcnow().isoformat(), "logs": [{"time": l.timestamp, "content": l.content} for l in logs]}
    filename = "nexus_manifest.json"
    with open(filename, "w") as f: json.dump(manifest, f, indent=2)
    return FileResponse(filename, media_type='application/json', filename=filename)
