"""python pipeline.py. Uses data/daily.csv if present, else synthetic data.
Columns: date,gmv,units,mrp_value,temp,precip,spend_<channel>..."""
import json, os
import numpy as np, pandas as pd
from scipy.optimize import minimize, nnls
from sklearn.metrics import r2_score
from sklearn.ensemble import GradientBoostingRegressor
HERE = os.path.dirname(os.path.abspath(__file__))
PAYDAYS = list(range(1,8))+list(range(15,22))
path = os.path.join(HERE,"data","daily.csv")
real = os.path.exists(path)
if real:
    d = pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
else:
    r, n = np.random.default_rng(7), 730
    d = pd.DataFrame({"date": pd.date_range("2015-01-01", periods=n)})
    d["temp"] = 7-15*np.cos(2*np.pi*(d.date.dt.dayofyear-20)/365)+r.normal(0,3,n)
    d["precip"] = r.gamma(.6,4,n)
    disc = r.uniform(.05,.35,n)
    lift = 0
    for c,mean,b in [("tv",9e4,9e5),("digital",6e4,8e5),("search",4e4,6e5),("sponsorship",7e4,3e5)]:
        d["spend_"+c] = r.gamma(4,mean/4,n)
        lift += b*d["spend_"+c]/(d["spend_"+c]+mean)
    d["gmv"] = (2e6+lift)*(1+1.2*disc)*(1+.15*d.date.dt.day.isin(PAYDAYS))*(1-.004*d.temp)*r.lognormal(0,.07,n)
    d["units"] = d.gmv/(1500*(1-disc))
    d["mrp_value"] = d.units*1500
ch = [c for c in d if c.startswith("spend_")]
d["discount"] = 1-d.gmv/d.mrp_value  # sale price vs MRP, treated as a planned promo
d["payday"] = d.date.dt.day.isin(PAYDAYS).astype(int)
d["dow"], d["month"] = d.date.dt.dayofweek, d.date.dt.month
for c in ch: d["ad_"+c] = d[c].ewm(alpha=.6,adjust=False).mean()  # adstock
ads = ["ad_"+c for c in ch]
X = d[["discount","payday","dow","month","temp","precip"]+ads]
cut = int(len(d)*.8)  # time-ordered holdout
try:
    from xgboost import XGBRegressor as Model
    name = "XGBoost"
except ImportError:
    Model, name = GradientBoostingRegressor, "sklearn GBM (xgboost missing)"
scores = {}
for t in ["gmv","units"]:
    m = Model(n_estimators=400,max_depth=3,learning_rate=.03,subsample=.8).fit(X[:cut],d[t][:cut])
    scores[t] = round(float(r2_score(d[t][cut:],m.predict(X[cut:]))),3)
# Saturating MMM curves: smooth, so SLSQP can optimise them
half = d[ads][:cut].mean().values
S = d[ads].values/(d[ads].values+half)
C = d[["discount","payday","temp"]].values.astype(float)
C = C-C[:cut].mean(0)
Z = np.c_[np.ones(len(d)),-np.ones(len(d)),C,-C,S]  # NNLS; channels stay >= 0
coef,_ = nnls(Z[:cut],d.gmv[:cut])
beta, base = coef[-len(ch):], float(coef[0]-coef[1])
scores["mmm"] = round(float(r2_score(d.gmv[cut:],Z[cut:]@coef)),3)
current = d[ch].mean().values
plans = []
for B in current.sum()*np.linspace(.5,1.5,21):
    res = minimize(lambda w: -np.sum(beta*w*B/(w*B+half))/1e5, current/current.sum(), method="SLSQP",
        bounds=[(.05,.7)]*len(ch), constraints={"type":"eq","fun":lambda w:w.sum()-1})
    plans.append({"budget":B,"spend":(res.x*B).tolist()})
obs = d[["gmv","units","temp","precip"]].values
obs = (obs-obs.mean(0))/obs.std(0)
try:
    from hmmlearn.hmm import GaussianHMM
    h = GaussianHMM(3,covariance_type="diag",n_iter=200,random_state=0).fit(obs)
    state, regime = h.predict(obs), "Gaussian HMM"
    var = np.array([np.diag(c) for c in h.covars_])[state]
    ll = -.5*np.sum((obs-h.means_[state])**2/var+np.log(var),1)
except ImportError:
    from sklearn.mixture import GaussianMixture
    g = GaussianMixture(3,random_state=0).fit(obs)
    state, ll, regime = g.predict(obs), g.score_samples(obs), "Gaussian mixture (hmmlearn missing)"
mon = d.groupby(d.date.dt.strftime("%Y-%m")).gmv.sum()
json.dump({"synthetic":not real,"model":name,"regime":regime,"r2":scores,"total":float(d.gmv.sum()),
 "monthly":[{"month":k,"gmv":float(v)} for k,v in mon.items()],
 "channels":[c[6:] for c in ch],"current":current.tolist(),"half":half.tolist(),"beta":beta.tolist(),"base":base,"plans":plans,
 "anomalies":[{"date":str(d.date[i].date()),"gmv":float(d.gmv[i]),"state":int(state[i])} for i in np.argsort(ll)[:10]]},
 open(os.path.join(HERE,"..","server","results.json"),"w"))
print(name,scores)
