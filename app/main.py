from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path
import sqlite3, json, uuid, os
from datetime import datetime, timedelta
from typing import Optional
from app.services import init_db, dashboard_metrics, list_members, get_member, purchase, recommend_rewards, draft_offer, segment_summary

ROOT=Path(__file__).resolve().parent.parent
DB=ROOT/"database"/"loyalty.db"
init_db(DB)
app=FastAPI(title="Customer Loyalty & Rewards API", version="1.0.0")
app.mount("/static", StaticFiles(directory=ROOT/"frontend"), name="static")

@app.get("/")
def home(): return FileResponse(ROOT/"frontend"/"index.html")

@app.get("/api/health")
def health(): return {"status":"ok","database":str(DB.name)}

@app.get("/api/dashboard")
def dashboard(): return dashboard_metrics(DB)

@app.get("/api/members")
def members(search: str="", segment: str=""):
    return list_members(DB, search, segment)

@app.get("/api/members/{member_id}")
def member(member_id: str):
    row=get_member(DB,member_id)
    if not row: raise HTTPException(404,"Member not found")
    return row

class PurchaseRequest(BaseModel):
    member_id: str
    amount: float = Field(gt=0)
    category: str="General"
    channel: str="Online"

@app.post("/api/purchase")
def make_purchase(req: PurchaseRequest):
    try: return purchase(DB, req.member_id, req.amount, req.category, req.channel)
    except ValueError as e: raise HTTPException(400,str(e))

@app.get("/api/recommendations/{member_id}")
def recommendations(member_id: str): return recommend_rewards(DB,member_id)

@app.get("/api/segments")
def segments(): return segment_summary(DB)

@app.get("/api/genai/offer/{member_id}")
def genai_offer(member_id: str):
    member=get_member(DB,member_id)
    if not member: raise HTTPException(404,"Member not found")
    return draft_offer(member)

@app.get("/api/rewards")
def rewards():
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row
    rows=[dict(r) for r in con.execute("SELECT * FROM rewards WHERE active=1 ORDER BY points_cost")]
    con.close(); return rows

@app.get("/api/ledger/{member_id}")
def ledger(member_id: str):
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row
    rows=[dict(r) for r in con.execute("SELECT * FROM ledger WHERE member_id=? ORDER BY created_at DESC LIMIT 100",(member_id,))]
    con.close(); return rows

@app.post("/api/redeem")
def redeem_reward(payload: dict):
    member_id = payload.get("member_id")
    reward_id = payload.get("reward_id")

    if not member_id or not reward_id:
        raise HTTPException(status_code=400, detail="Member ID and Reward ID are required")

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row

    try:
        con.execute("BEGIN IMMEDIATE")

        member = con.execute(
            "SELECT * FROM members WHERE member_id = ?", (member_id,)
        ).fetchone()

        reward = con.execute(
            "SELECT * FROM rewards WHERE reward_id = ? AND active = 1",
            (reward_id,)
        ).fetchone()

        if not member:
            raise HTTPException(status_code=404, detail="Member not found")

        if not reward:
            raise HTTPException(status_code=404, detail="Reward not found or inactive")

        if reward["stock"] <= 0:
            raise HTTPException(status_code=400, detail="Reward is out of stock")

        if member["points"] < reward["points_cost"]:
            raise HTTPException(status_code=400, detail="Insufficient points")

        con.execute(
            "UPDATE members SET points = points - ? WHERE member_id = ?",
            (reward["points_cost"], member_id)
        )

        con.execute(
            "UPDATE rewards SET stock = stock - 1 WHERE reward_id = ?",
            (reward_id,)
        )

        con.execute(
            """INSERT INTO ledger
            (entry_id, member_id, event_type, points, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                "R" + __import__("uuid").uuid4().hex[:10].upper(),
                member_id,
                "Redeem",
                -reward["points_cost"],
                "Redeemed reward: " + reward["name"],
                datetime.now().isoformat()
            )
        )

        con.commit()

        return {
            "message": "Reward redeemed successfully",
            "member_id": member_id,
            "reward": reward["name"],
            "points_redeemed": reward["points_cost"],
            "remaining_points": member["points"] - reward["points_cost"]
        }

    except HTTPException:
        con.rollback()
        raise
    except Exception:
        con.rollback()
        raise HTTPException(status_code=500, detail="Redemption failed")
    finally:
        con.close()
