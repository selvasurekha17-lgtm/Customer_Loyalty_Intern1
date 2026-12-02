"""Train baseline churn and LTV models on generated member/transaction data.
These are demonstration models; use chronological labels and production-grade validation before deployment.
"""
from pathlib import Path
import pandas as pd, numpy as np, joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score, mean_absolute_error
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
data=Path("sample_data"); out=Path("models");out.mkdir(exist_ok=True)
m=pd.read_csv(data/"members.csv")
rng=np.random.default_rng(21)
m["days_since_last_purchase"]=rng.integers(0,400,len(m))
m["purchase_frequency_90d"]=rng.poisson(3,len(m))
m["engagement_score"]=rng.random(len(m))
m["churn_label"]=((m.days_since_last_purchase>150)&(m.engagement_score<.45)).astype(int)
features=["days_since_last_purchase","purchase_frequency_90d","engagement_score","points_balance","lifetime_value","tier","segment"]
X=m[features]; y=m.churn_label
cat=["tier","segment"]; num=[c for c in features if c not in cat]
prep=ColumnTransformer([("num",SimpleImputer(strategy="median"),num),("cat",OneHotEncoder(handle_unknown="ignore"),cat)])
clf=Pipeline([("prep",prep),("model",RandomForestClassifier(n_estimators=160,class_weight="balanced",random_state=42))])
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=y);clf.fit(Xtr,ytr)
prob=clf.predict_proba(Xte)[:,1];print("Churn ROC-AUC",round(roc_auc_score(yte,prob),3),"PR-AUC",round(average_precision_score(yte,prob),3))
joblib.dump(clf,out/"churn_model.joblib")
# LTV baseline target is a synthetic forward-value proxy; not observed future value.
target=m.lifetime_value*(1+rng.uniform(-.15,.25,len(m)))
reg=Pipeline([("prep",prep),("model",RandomForestRegressor(n_estimators=160,random_state=42))])
reg.fit(X,target);pred=reg.predict(X);print("LTV proxy MAE %",round(mean_absolute_error(target,pred)/np.mean(target)*100,2))
joblib.dump(reg,out/"ltv_model.joblib")
