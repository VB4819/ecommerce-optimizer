import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";
const money = v => "C$" + Intl.NumberFormat("en-CA", { notation: "compact", maximumFractionDigits: 2 }).format(v);
function App() {
  const [d, setD] = useState(), [spend, setSpend] = useState(), [sim, setSim] = useState(), [err, setErr] = useState();
  const fail = () => setErr("Can't reach the API. Run npm start in server/.");
  useEffect(() => { fetch("/api/summary").then(r => r.json()).then(x => { setD(x); setSpend(x.current); }).catch(fail); }, []);
  useEffect(() => {
    if (spend) fetch("/api/simulate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ spend }) })
      .then(r => r.json()).then(setSim).catch(fail);
  }, [spend]);
  if (err) return <main>{err}</main>;
  if (!d || !sim) return <main>Loading</main>;
  const best = d.plans.reduce((a, b) => Math.abs(b.budget - sim.total) < Math.abs(a.budget - sim.total) ? b : a);
  const peak = Math.max(...d.monthly.map(m => m.gmv));
  return <main>
    <h1>Marketing budget desk</h1>
    {d.synthetic && <p><b>Showing synthetic demo data.</b></p>}
    <p className="big">{money(sim.gmv)} <small>forecast GMV per day</small></p>
    <p>Spend {money(sim.total)} a day. Each marketing dollar returns {sim.roi.toFixed(2)} in GMV.</p>
    <h2>Budget simulator</h2>
    {d.channels.map((c, i) => <label key={c}><span>{c}</span>
      <input type="range" min="0" max={d.current[i] * 2.5} value={spend[i]} onChange={e => setSpend(spend.map((v, j) => j === i ? +e.target.value : v))} />
      <span>{money(spend[i])}</span></label>)}
    <button onClick={() => setSpend(best.spend)}>Apply optimised mix for {money(best.budget)}</button>
    <button onClick={() => setSpend(d.current)}>Reset to current mix</button>
    <h2>Monthly GMV ({money(d.total)} total)</h2>
    <div className="bars">{d.monthly.map(m => <i key={m.month} title={`${m.month}: ${money(m.gmv)}`} style={{ height: `${100 * m.gmv / peak}%` }} />)}</div>
    <h2>Fit on held-out days</h2>
    <p>{d.model}: GMV R² {d.r2.gmv}, units R² {d.r2.units}. Budget curve R² {d.r2.mmm}.</p>
    <h2>Unusual days</h2><p>{d.regime}</p>
    <table><tbody>{d.anomalies.map(a => <tr key={a.date}><td>{a.date}</td><td>{money(a.gmv)}</td><td>regime {a.state + 1}</td></tr>)}</tbody></table>
  </main>;
}
createRoot(document.getElementById("root")).render(<App />);
