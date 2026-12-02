"""Generate reproducible synthetic CSV datasets. Usage: python scripts/generate_data.py --members 50000"""
import argparse, random
from pathlib import Path
from datetime import datetime,timedelta
import pandas as pd
p=argparse.ArgumentParser();p.add_argument("--members",type=int,default=50000);p.add_argument("--transactions",type=int,default=500000);p.add_argument("--out",default="sample_data");a=p.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True);random.seed(17)
tiers=["Bronze","Silver","Gold","Platinum","Diamond"];segments=["Champions","Loyal","At-Risk","Hibernating","New","Potential Loyalist","Cannot Lose Them","Price Sensitive"];cats=["Fashion","Electronics","Beauty","Home","Grocery","Sports"];channels=["Email","SMS","Push","App"]
members=[]
for i in range(a.members):
    members.append({"member_id":f"M{i+1:06d}","name":f"Member {i+1}","email":f"member{i+1}@example.com","phone":f"+910000{i+1:06d}","join_date":(datetime.now()-timedelta(days=random.randint(1,1800))).date(),"tier":random.choices(tiers,[42,27,17,10,4])[0],"points_balance":random.randint(0,15000),"lifetime_value":round(random.lognormvariate(7,0.8),2),"birthday":f"{random.randint(1,12):02d}-{random.randint(1,28):02d}","preferred_channel":random.choice(channels),"preferred_category":random.choice(cats),"city":random.choice(["Coimbatore","Chennai","Bengaluru","Mumbai","Pune"]),"is_active":random.random()>.15,"segment":random.choice(segments)})
pd.DataFrame(members).to_csv(out/"members.csv",index=False)
pd.DataFrame([{"tier_id":i+1,"name":t,"min_points_12m":[0,5000,15000,35000,75000][i],"min_spend_12m":[0,5000,15000,35000,75000][i],"benefits":f"{t} benefits","earn_multiplier":[1,1.1,1.25,1.5,2][i]} for i,t in enumerate(tiers)]).to_csv(out/"tiers.csv",index=False)
tx=[]
for i in range(a.transactions):
    tx.append({"txn_id":f"T{i+1:08d}","member_id":f"M{random.randint(1,a.members):06d}","timestamp":datetime.now()-timedelta(days=random.randint(0,730)),"amount":round(random.uniform(100,15000),2),"category":random.choice(cats),"channel":random.choice(["Store","Online","App"]),"store_id":f"S{random.randint(1,50):03d}"})
pd.DataFrame(tx).to_csv(out/"transactions.csv",index=False)
pd.DataFrame([{"reward_id":f"R{i+1:04d}","name":f"Reward {i+1}","category":random.choice(["Discount","Product","Experience","Cashback","Charity"]),"points_cost":random.randrange(300,10000,100),"cash_value":round(random.uniform(20,1000),2),"partner":f"Partner {random.randint(1,40)}","is_active":True,"stock":random.randint(0,500)} for i in range(500)]).to_csv(out/"rewards_catalog.csv",index=False)
print(f"Generated {a.members:,} members and {a.transactions:,} transactions in {out.resolve()}")
