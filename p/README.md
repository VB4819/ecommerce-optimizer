# E-commerce revenue and marketing optimizer
1. `cd ml && pip install -r requirements.txt && python pipeline.py`
2. `cd server && npm install && npm start`
3. `cd web && npm install && npm run dev` (open the printed URL)

Real data: save ml/data/daily.csv with columns date, gmv, units, mrp_value, temp, precip, spend_<channel>.
Money is per day. Curves show association, not proven causal lift.
