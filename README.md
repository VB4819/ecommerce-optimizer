1. cd ml && pip install -r requirements.txt && python pipeline.py
2. cd server && npm install && npm start
3. cd web && npm install && npm run dev

Real data: ml/data/daily.csv with date,gmv,units,mrp_value,temp,precip,spend_<channel>.
Spend and forecasts are per day. Curves show association, not proven causal lift.
