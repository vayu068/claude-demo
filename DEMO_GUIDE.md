# Claude Code Demo Guide — Fintech Team (10 min)

## Audience
120 Software Engineers · 40 Data Scientists · 20 SREs
Goal: Executive buy-in

---

## Before You Start
1. Run `py app.py` — confirm dashboard loads at http://127.0.0.1:8050
2. Have Claude Code open and ready in terminal
3. Keep this file open on a second monitor or printed

---

## The Opening Line (say this out loud)

> "A portfolio manager needs an interactive dashboard showing how Fed rate decisions
> historically correlate with inflation and unemployment — for a client meeting in
> 48 hours. No front-end engineer is available. Watch what happens."

---

## 10-Minute Script

### Min 0–1 | Frame the problem
State the opening line above. No slides needed.

### Min 1–4 | Reveal the pre-built dashboard
Open http://127.0.0.1:8050 and walk through:
- Fed Funds Rate vs CPI inflation chart (dual-axis, hover to show values)
- Drag the date range slider — zoom into 2020–2024 (COVID + rate hikes)
- Toggle recession bands on/off
- Say: "This is client-ready. It took one conversation with Claude Code."

### Min 4–6 | Show how it was built
Open Claude Code terminal, scroll through the prompts used to build it.
Key prompts to highlight:

**Prompt 1 — data pipeline:**
```
Fetch Federal Funds Rate, CPI, and unemployment data from FRED
using the fredapi Python library. Store the results in a pandas
DataFrame with monthly observations starting from 1990.
```

**Prompt 2 — dashboard:**
```
Build an interactive Plotly Dash dashboard using this data.
Show Fed Funds Rate and CPI inflation (year-over-year) on a
dual-axis chart, and unemployment on a second chart below.
Add a date range slider and a toggle for NBER recession bands.
Use a dark theme.
```

### Min 6–9 | Live modification (the proof it's real)
Type this prompt live in Claude Code:

```
Add a stats panel between the controls and the first chart.
It should show three metrics calculated from the currently
selected date range: the correlation between Fed Funds Rate
and CPI inflation, the average unemployment rate, and the
peak CPI inflation value with its date. Update the stats
dynamically when the date slider changes.
```

- Claude generates the new callback and layout code
- Restart the app: `py app.py`
- Show the stats panel updating live as the date slider moves

### Min 9–10 | Close
> "That feature would normally go into the backlog. It just happened in 90 seconds.
> Imagine what your data science team ships in a week."

---

## Fallback Plan
If the live prompt fails or times out:
- Have a second terminal with a pre-built version that already includes the stats panel
- Switch to it: `py app_with_stats.py`
- Say: "I already ran this earlier — here's the result"

---

## Launch Command
```
py app.py
```
Dashboard: http://127.0.0.1:8050
