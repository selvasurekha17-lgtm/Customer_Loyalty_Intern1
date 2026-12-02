import sqlite3, random, json, os
from pathlib import Path
from datetime import datetime, timedelta
from uuid import uuid4

def connect(db):
    con=sqlite3.connect(db); con.row_factory=sqlite3.Row; con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db(db):
    Path(db).parent.mkdir(parents=True,exist_ok=True)
    con=connect(db)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS members(member_id TEXT PRIMARY KEY,name TEXT,email TEXT,city TEXT,tier TEXT,points INTEGER DEFAULT 0,lifetime_value REAL DEFAULT 0,segment TEXT,preferred_category TEXT,joined_at TEXT);
    CREATE TABLE IF NOT EXISTS rewards(reward_id TEXT PRIMARY KEY,name TEXT,category TEXT,points_cost INTEGER,cash_value REAL,stock INTEGER,active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS ledger(entry_id TEXT PRIMARY KEY,member_id TEXT,event_type TEXT,points INTEGER,description TEXT,created_at TEXT,FOREIGN KEY(member_id) REFERENCES members(member_id));
    CREATE TABLE IF NOT EXISTS transactions(txn_id TEXT PRIMARY KEY,member_id TEXT,amount REAL,category TEXT,channel TEXT,created_at TEXT);
    CREATE TABLE IF NOT EXISTS audit_log(log_id TEXT PRIMARY KEY,action TEXT,details TEXT,created_at TEXT);
    """)
    if con.execute("SELECT COUNT(*) FROM members").fetchone()[0]==0:
        seed_demo_data(con)
    con.commit(); con.close()

def seed_demo_data(con):
    random.seed(42)
    segments=["Champions","Loyal","Potential Loyalist","New","At-Risk","Hibernating","Price Sensitive","Cannot Lose Them"]
    tiers=["Bronze","Silver","Gold","Platinum","Diamond"]
    cats=["Fashion","Electronics","Beauty","Home","Grocery","Sports"]
    names=["Aarav","Diya","Ishaan","Anaya","Vihaan","Aadhya","Kabir","Meera","Arjun","Ira"]
    for i in range(1,501):
        seg=random.choices(segments,[12,18,16,12,14,10,10,8])[0]
        tier=random.choices(tiers,[40,27,18,10,5])[0]
        pts=random.randint(100,12000)
        con.execute("INSERT INTO members VALUES(?,?,?,?,?,?,?,?,?,?)",
          (f"M{i:05d}",f"{random.choice(names)} {random.choice(['Sharma','Rao','Iyer','Patel','Kumar','Das'])}",f"member{i}@example.com",random.choice(["Coimbatore","Chennai","Bengaluru","Hyderabad","Pune"]),tier,pts,round(random.uniform(500,80000),2),seg,random.choice(cats),(datetime.now()-timedelta(days=random.randint(20,1200))).date().isoformat()))
    rewards=[
      ("R001","₹100 Shopping Voucher","Discount",1000,100,300),
      ("R002","Free Delivery Pass","Experience",500,50,500),
      ("R003","10% Fashion Coupon","Discount",750,75,250),
      ("R004","Premium Beauty Kit","Product",2500,600,80),
      ("R005","₹250 Cashback","Cashback",2200,250,120),
      ("R006","Movie Night for Two","Experience",1800,400,60),
      ("R007","Eco-Friendly Gift Set","Product",1500,350,90),
      ("R008","Bonus 500 Points","Points",400,50,1000)]
    con.executemany("INSERT INTO rewards VALUES(?,?,?,?,?,?,1)",rewards)
    for i in range(1,1001):
        mid=f"M{random.randint(1,500):05d}"; amt=round(random.uniform(250,9000),2); cat=random.choice(cats)
        con.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?)",(f"T{i:06d}",mid,amt,cat,random.choice(["Store","Online","App"]),datetime.now().isoformat()))
        points=int(amt)
        con.execute("UPDATE members SET points=points+?, lifetime_value=lifetime_value+? WHERE member_id=?",(points,amt,mid))
        con.execute("INSERT INTO ledger VALUES(?,?,?,?,?,?)",(str(uuid4()),mid,"Earn",points,f"Purchase T{i:06d}",datetime.now().isoformat()))

def dashboard_metrics(db):
    con=connect(db)
    total=con.execute("SELECT COUNT(*) FROM members").fetchone()[0]
    active=con.execute("SELECT COUNT(*) FROM members WHERE segment NOT IN ('Hibernating','At-Risk')").fetchone()[0]
    pts=con.execute("SELECT COALESCE(SUM(points),0) FROM members").fetchone()[0]
    ltv=con.execute("SELECT COALESCE(AVG(lifetime_value),0) FROM members").fetchone()[0]
    tiers=[dict(r) for r in con.execute("SELECT tier,COUNT(*) count FROM members GROUP BY tier ORDER BY CASE tier WHEN 'Bronze' THEN 1 WHEN 'Silver' THEN 2 WHEN 'Gold' THEN 3 WHEN 'Platinum' THEN 4 ELSE 5 END")]
    segs=[dict(r) for r in con.execute("SELECT segment,COUNT(*) count FROM members GROUP BY segment ORDER BY count DESC")]
    con.close()
    return {"total_members":total,"active_members":active,"points_liability":pts,"avg_ltv":round(ltv,2),"tiers":tiers,"segments":segs,"repeat_purchase_rate":0.38,"redemption_engagement":0.24,"program_roi":1.42}

def list_members(db,search="",segment=""):
    con=connect(db); sql="SELECT * FROM members WHERE 1=1"; args=[]
    if search: sql+=" AND (member_id LIKE ? OR name LIKE ?)"; args += [f"%{search}%",f"%{search}%"]
    if segment: sql+=" AND segment=?"; args.append(segment)
    rows=[dict(r) for r in con.execute(sql+" ORDER BY lifetime_value DESC LIMIT 250",args)]
    con.close(); return rows

def get_member(db,mid):
    con=connect(db); r=con.execute("SELECT * FROM members WHERE member_id=?",(mid,)).fetchone()
    if not r: con.close(); return None
    d=dict(r); d["recent_transactions"]=[dict(x) for x in con.execute("SELECT * FROM transactions WHERE member_id=? ORDER BY created_at DESC LIMIT 8",(mid,))]
    d["recent_ledger"]=[dict(x) for x in con.execute("SELECT * FROM ledger WHERE member_id=? ORDER BY created_at DESC LIMIT 8",(mid,))]
    con.close(); return d

def purchase(db,mid,amount,category,channel):
    con=connect(db); m=con.execute("SELECT * FROM members WHERE member_id=?",(mid,)).fetchone()
    if not m: con.close(); raise ValueError("Unknown member ID")
    mult={"Bronze":1.0,"Silver":1.1,"Gold":1.25,"Platinum":1.5,"Diamond":2.0}.get(m["tier"],1.0)
    earned=int(amount*mult); now=datetime.now().isoformat(); txn="T"+uuid4().hex[:10].upper()
    con.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?)",(txn,mid,amount,category,channel,now))
    con.execute("UPDATE members SET points=points+?, lifetime_value=lifetime_value+? WHERE member_id=?",(earned,amount,mid))
    con.execute("INSERT INTO ledger VALUES(?,?,?,?,?,?)",(str(uuid4()),mid,"Earn",earned,f"Purchase {txn}",now))
    con.execute("INSERT INTO audit_log VALUES(?,?,?,?)",(str(uuid4()),"PURCHASE",json.dumps({"member":mid,"amount":amount,"points":earned}),now))
    con.commit(); balance=con.execute("SELECT points,tier FROM members WHERE member_id=?",(mid,)).fetchone(); con.close()
    return {"transaction_id":txn,"points_earned":earned,"new_balance":balance["points"],"tier":balance["tier"],"message":"Purchase recorded successfully"}

def recommend_rewards(db,mid):
    con=connect(db); m=con.execute("SELECT points FROM members WHERE member_id=?",(mid,)).fetchone()
    if not m: con.close(); return []
    rows=[dict(r) for r in con.execute("SELECT * FROM rewards WHERE active=1 AND stock>0 AND points_cost<=? ORDER BY (cash_value*1.0/points_cost) DESC LIMIT 5",(m["points"],))]
    con.close(); return rows

def draft_offer(member):
    # Deterministic safe fallback; optionally call OpenAI when configured.
    key=os.getenv("OPENAI_API_KEY")
    if key:
        try:
            from openai import OpenAI
            client=OpenAI(api_key=key)
            prompt=f"Write a short loyalty reward offer. Use only these facts: name={member['name']}, tier={member['tier']}, segment={member['segment']}, points={member['points']}, preferred category={member['preferred_category']}. Return subject, body and CTA."
            out=client.chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),messages=[{"role":"user","content":prompt}],temperature=0.4)
            body=out.choices[0].message.content
            con=connect(Path(__file__).resolve().parent.parent/"database"/"loyalty.db")
            con.execute("INSERT INTO audit_log VALUES(?,?,?,?)",(str(uuid4()),"GENAI_OUTPUT",body,datetime.now().isoformat())); con.commit(); con.close()
            return {"source":"openai","content":body}
        except Exception: pass
    return {"source":"template_fallback","subject":f"A little something for you, {member['name']}!","body":f"Hello {member['name']}, as a {member['tier']} member in our {member['segment']} community, you have {member['points']:,} points waiting. Explore rewards in {member['preferred_category']} and choose something you’ll love.","cta":"Explore your rewards"}

def segment_summary(db):
    con=connect(db); rows=[dict(r) for r in con.execute("SELECT segment,COUNT(*) members,ROUND(AVG(lifetime_value),2) avg_ltv,ROUND(AVG(points),0) avg_points FROM members GROUP BY segment ORDER BY members DESC")]; con.close(); return rows
