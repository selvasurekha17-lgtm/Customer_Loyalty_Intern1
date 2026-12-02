# Customer Loyalty & Rewards Management System

A local web application starter built with FastAPI, HTML/CSS/JavaScript, SQLite and optional OpenAI-powered offer drafting. It uses synthetic demonstration data.

## 1. Requirements
- Python 3.10+
- Windows, macOS or Linux
- Optional OpenAI API key for live offer generation

## 2. Setup (Windows PowerShell)
```powershell
cd Customer_Loyalty_Rewards_System
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs

For macOS/Linux activate with `source .venv/bin/activate`.

## 3. Features included
- Dashboard metrics and charts
- Member directory with search and segment filtering
- Five-tier earn multipliers
- Live purchase simulator and append-only earn ledger
- Reward catalog and affordability/stock-aware recommendations API
- Personalized offer drafting with OpenAI optional and deterministic fallback
- SQLite audit log for purchase and GenAI events
- Synthetic data generator and baseline model training scripts

## 4. Tier and points policy (demo)
Bronze 1.0x, Silver 1.1x, Gold 1.25x, Platinum 1.5x, Diamond 2.0x. Purchase earns `floor(amount × multiplier)` points. The starter does not yet implement production-grade rolling 12-month qualification, downgrade grace, FIFO expiry or redemption settlement. Add and test these before real customer use.

## 5. Data generation
The app seeds 500 demo members, rewards and transactions automatically on first run.
To generate larger CSV datasets:
```bash
python scripts/generate_data.py --members 50000 --transactions 500000
```
The generator creates `members.csv`, `tiers.csv`, `transactions.csv`, and `rewards_catalog.csv`. Extend it for ledger, redemptions, assignments, engagement, referrals and churn labels as your next development milestone.

## 6. Model methodology
`scripts/train_models.py` creates demonstration churn and LTV proxy models from synthetic features. It prints ROC-AUC, PR-AUC and relative MAE. The churn labels and LTV targets are synthetic proxies; these metrics are not evidence of real-world performance. For a valid model, build timestamped features and outcomes, use a chronological train/validation/test split, and evaluate on later unseen periods. Add XGBoost, SHAP, uplift T-learner and ranking recommender validation as separate modules before claiming the project evaluation thresholds.

## 7. RBAC design (implementation roadmap)
| Role | Intended access |
|---|---|
| Member | Own profile, points and offers |
| Marketing | Offers, segments and campaign analytics |
| Loyalty Manager | Members, tiers, points, rewards and redemptions |
| CMO | Aggregate analytics, ROI and reports |
| Admin | Configuration, user roles and model operations |

This starter UI is a local demo and does not yet enforce authentication/RBAC. Do not expose it publicly until authentication, authorization, CSRF/rate limits and data protection are implemented.

## 8. Reward catalog schema
`reward_id, name, category, points_cost, cash_value, partner, is_active, stock`.

## 9. Audit and privacy
Demo names, emails and phone values are synthetic. Never commit `.env`, API keys or real member PII. Audit logs are stored in SQLite in `database/loyalty.db`.

## 10. Troubleshooting
- Missing OpenAI key: app uses a template fallback.
- Missing database: created and seeded automatically.
- Port occupied: run `uvicorn app.main:app --reload --port 8001`.
- Missing dependency: activate the venv and run `pip install -r requirements.txt`.

## 11. Future enhancements
Implement secure RBAC, points redemption and 24-month FIFO expiry, tier grace periods, full event dataset generation, chronological XGBoost/SHAP pipelines, uplift modeling, collaborative filtering, A/B testing, What-If simulation, PDF statements and automated report generation.

## 12. Dataset link
Synthetic datasets are generated locally with `scripts/generate_data.py`; no external dataset URL is required for this synthetic demo. For submission, provide a public dataset URL only if you actually publish the generated CSV files.
