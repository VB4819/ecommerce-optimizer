const express = require("express");
const r = require("./results.json");
const app = express();
app.use(express.json());
app.get("/api/summary", (_, res) => res.json(r));
app.post("/api/simulate", (req, res) => {
  const s = req.body.spend;
  if (!Array.isArray(s) || s.length !== r.channels.length || !s.every(v => Number.isFinite(v) && v >= 0))
    return res.status(400).json({ error: "spend needs one non-negative number per channel" });
  const lift = s.reduce((a, x, i) => a + (r.beta[i] * x) / (x + r.half[i]), 0);
  const total = s.reduce((a, b) => a + b, 0);
  res.json({ gmv: r.base + lift, total, roi: total ? lift / total : 0 });
});
app.listen(4000, () => console.log("API on http://localhost:4000"));
