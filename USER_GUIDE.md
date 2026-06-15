# AgroIntel — User Guide

## 1. What AgroIntel Is

AgroIntel is a market-intelligence dashboard for the Indian pesticide (agrochemical) industry, built on publicly available agricultural data. It helps sales heads, regulatory teams and strategy planners at pesticide companies make three kinds of decisions, fast:

1. **Stock placement** — which districts should get how much of which molecule, this season.
2. **Pest → molecule recommendations** — given an outbreak, which molecules to push, ranked by efficacy *and* ESG safety.
3. **ESG & regulatory pre-check** — given a molecule and an export market, will it pass compliance? Green, Amber, or Red — with the exact rules that fired.

> **A note on data.** This is a working MVP built on **demonstration data**. Molecule names, regulatory facts and district boundaries are real; consumption volumes, pest scores and stock priorities are illustrative values that reflect realistic Punjab patterns. The platform is designed so the same screens work unchanged when real live data feeds are plugged in.

---

## 2. Logging In

Open the app URL in a desktop browser (Chrome / Edge / Safari — desktop-first design).

### Demo credentials

| Role | Email | Password |
|---|---|---|
| Analyst (recommended for the tour) | `analyst@agrointel.in` | `Analyst@123` |
| Admin (can reseed demo data) | `admin@agrointel.in` | `Admin@123` |

You will land on the **Dashboard** — a live operational map of Punjab. The left sidebar lets you move between the six main views; the top-right "Ask AgroIntel" button opens the natural-language chat panel from any screen.

---

## 3. Screen-by-Screen Guide

### 3.1 Dashboard / Map

**What you see.** A dark map of Punjab with all 12 districts coloured according to whichever metric is active. Four summary cards along the bottom: Total Punjab Market (₹ crore), Molecules Tracked, Districts, and the district with the highest pest risk right now.

**How to switch the map metric** (top-right toggle):
- **Pesticide Consumption** — districts colour from teal (low) to lime/yellow (high). Sangrur, Ludhiana and Bathinda will pop. Useful when you want to see "where is the money already flowing".
- **Pest Risk** — colours go green / lime / amber / red based on the worst pest pressure that district faces in the next 12 weeks. Use this to find the *opportunity* — districts where pressure is building.
- **Stock Priority** — districts colour by ACT NOW (red) / MONITOR (amber) / HOLD (green) for the currently-selected molecule. A second selector appears in the top-right where you can pick the molecule.

**Drill in.** Click any district. A panel slides in from the right with:
- The top 5 molecules in that district by value (₹ crore).
- The top pest risks for the next 4 weeks, colour-tagged by severity.

**Business decision this helps with.** "Where should my field force be on Monday morning, and what should they be talking about?"

### 3.2 Molecules

**What you see.** A searchable, filterable table of all 35 active ingredients tracked in the system.

**How to use it.**
- Type any part of a molecule name in the search box (e.g. "imida").
- Filter by **category** (Insecticide / Fungicide / Herbicide / PGR / Bio).
- Filter by **India status** (registered / restricted / banned).
- Each row has a small coloured **ESG dot** on the left:
  - Green = registered in the EU
  - Amber = restricted in the EU
  - Red = banned in the EU
  This is a quick visual cue for export defensibility.
- The **WHO** column shows the World Health Organisation hazard class (Ia / Ib = most hazardous; U = unclassified, generally safest).

**Click any row** to open that molecule's detail page.

**Business decision this helps with.** "Show me only the ESG-safe insecticides that are still registered in India" — three filter clicks and a colour scan does it.

### 3.3 Molecule Detail

A six-tab page for one molecule.

- **Overview** — description, ESG flags (WHO, PAN HHP, Stockholm POP, India status), and quick-links to "Run ESG check" and "View stock priorities" for this molecule.
- **Consumption** — two bar charts: the molecule's value (₹ crore) broken down by district, and by crop. Sorted high to low. Tells you where this molecule is *already* moving.
- **Regulatory** — four cards, one per jurisdiction (India / EU / US / Japan), each showing the molecule's status (Registered / Restricted / Banned) with a one-line explanation and an effective date.
- **Forecast** — a 12-month demand forecast curve with a confidence band. A dropdown lets you switch from Punjab-total to any single district.
- **Products** — list of branded formulations of this molecule (e.g. "Imidacloprid 17.8% SL" by Bayer at ₹982/L).
- **Pests** — which pests this molecule is recommended against, with affected crops.

**Business decision this helps with.** "Before I commit to pushing this molecule in our basmati territories, I need its EU status, its forecast curve, and the products I can actually sell."

### 3.4 ESG Compliance

This is the audit screen.

**Single-molecule check.**
1. Select a molecule from the dropdown.
2. Select a target market (EU / US / Japan / India).
3. Click **Check Compliance**.

You get a big result card with:
- A **GREEN / AMBER / RED** verdict and a **score out of 100**.
- A **list of every rule that fired**, each with its severity (red dot or amber dot), description, and an extra detail line where relevant.
- A **regulatory status grid** showing the molecule's standing in all four major markets.
- An **MRL comparison table** for the target market.

How the score works (so you can defend it):
- Start at 100.
- Subtract 40 for every RED rule that fires.
- Subtract 15 for every AMBER rule that fires.
- Floor at 0.

Decision logic:
- Any RED rule firing → verdict is **RED**.
- Otherwise, any AMBER firing → **AMBER**.
- Otherwise → **GREEN**.

Every check you run is **logged** with your user ID, the molecule, the market and the verdict. This is the audit trail.

**Portfolio Audit.** Below the single-check section.
1. Tap molecules from the picker to build a portfolio (any number).
2. Click **Run Portfolio Audit**.
3. You get a donut chart (% green / amber / red across the whole portfolio), a percentage breakdown, and a table of the riskiest molecules with the rules they failed on, sorted worst-first.

**Business decision this helps with.** "Before my regulatory committee meets on Friday, I need to know which 10 % of our top-30 molecules will block our EU expansion."

### 3.5 Pest Intelligence

The forecast-to-action screen.

**How to use it.**
1. Pick a **district** (or leave on "All districts (avg)").
2. Pick a **pest** — Brown Plant Hopper, Whitefly, Pink Bollworm, etc.
3. Pick a **crop** (auto-filled from the pest's typical hosts).

You then see:
- An **alert callout** at the top if the peak risk for the next 12 weeks is HIGH or SEVERE.
- A **risk curve** for the next 12 weeks, with dashed reference lines at the "High" (5.0) and "Severe" (7.5) thresholds.
- Below the chart, a row of **ranked molecule recommendation cards** — each one shows:
  - The rank (#1 is the top pick and is highlighted in lime green).
  - The molecule name and MoA class.
  - **Efficacy %** (how effective it is on this pest).
  - **ESG score** (how defensible it is for export — high is good).
  - A **rationale** sentence that includes a **resistance-rotation reminder** (always rotate MoA every 2–3 sprays).

**Business decision this helps with.** "There's a Whitefly buildup forecast in Bathinda cotton. What should we be telling distributors to position, and which option keeps us defensible for export-bound output?"

### 3.6 Stock Placement

A ranked district-by-district playbook for one molecule.

**How to use it.**
1. Pick a molecule.
2. Pick a horizon (4 / 8 / 12 weeks).

You then see:
- A summary line at the top: "*N districts need action this week*."
- A list of all 12 districts, sorted by priority score. Each row shows:
  - District name + priority score (0–100) with a colour bar.
  - **Action badge** — ACT NOW (red) / MONITOR (amber) / HOLD (green).
  - Recommended units.
  - A **per-district reasoning sentence** that pulls together the district's actual top pest pressure, the molecule's forecast demand index there, and the molecule's ESG positioning. Example:
    > "ACT NOW — Bathinda is in the top tier this horizon. Whitefly pressure SEVERE (10.0/10). forecast demand index HIGH. EU restricted — favour domestic placement."

**Business decision this helps with.** "Give me a ranked weekly call sheet for my territory managers, with a one-line reason per stop that they can actually use in conversation."

### 3.7 Ask AgroIntel

A natural-language chat panel that slides out from the right. Click the lime "Ask AgroIntel" button in the top bar from any screen.

**How to use it.** Type a question in plain English and hit send. The answer comes back as a sentence plus (often) a small table you can scan. Tap "How I interpreted this" to see exactly what the system thought you were asking.

**Eight prompts that work well today:**
1. *"Top 5 molecules in Bathinda by value"*
2. *"Top 10 molecules in Ludhiana by volume"*
3. *"Which districts have the highest BPH risk?"*
4. *"Highest Whitefly risk districts"*
5. *"Forecast Imidacloprid demand in Ludhiana"*
6. *"Forecast Tricyclazole demand for the next 12 months"*
7. *"Is Chlorpyrifos safe for EU export?"* — runs the ESG check.
8. *"Recommend molecules for Whitefly on cotton"*

**What it can't do today (be honest with yourself):**
- It is single-turn. It doesn't remember the previous question.
- It only routes to six fixed kinds of look-up. If your question is outside those six (e.g. "compare Imidacloprid and Acetamiprid"), it will gracefully tell you it didn't understand.
- It cannot change any data. It is read-only by design.

### 3.8 Settings

- **Profile** card — your name, email, company, role.
- If your role is **admin**, you also see a **Data** section with record counts per collection and a **Reseed demo data** button. Reseeding rebuilds all of the demo content (consumption, forecasts, pest risk, recommendations, stock) but **does not touch user accounts**.

---

## 4. Recommended Workflow — "A Monday Morning with AgroIntel"

Imagine you run sales for North India at a top-5 pesticide company. It's Monday, 9:00 a.m. You have a 10:00 call with your territory managers. Here is how you'd use AgroIntel in the next 45 minutes:

**9:00 — The map.** Open the **Dashboard** and switch the toggle to **Pest Risk**. Three districts light up red. Sangrur, Ludhiana and Jalandhar all show severe pressure this week — that's BPH territory.

**9:05 — Drill in.** Click **Sangrur**. The slide-in panel shows your top-selling molecules in Sangrur, and confirms Brown Plant Hopper is the top risk at 10/10 SEVERE. Click "Explore molecules" or jump to Pest Intelligence directly.

**9:10 — Get the recommendation.** Open **Pest Intelligence**, pick district = Sangrur, pest = Brown Plant Hopper. The alert at the top says: *"BPH outbreak building in Sangrur — peak 10.0/10 (SEVERE)."* The recommendation cards are ranked: **Pymetrozine #1 (TOP PICK)**, efficacy 90 %, ESG 85 — with a rationale that calls out its anti-feedant MoA, low bee toxicity, and the rotation note.

**9:15 — Sanity-check ESG.** This is BPH on rice. Some of the crop will be sold as basmati to EU buyers. Open **ESG Compliance**. Pick Pymetrozine, market = EU. You get **GREEN, 100/100**, no rules fired. Defensible. Pick Imidacloprid in comparison — **AMBER**, EU restricted, score 85. You know which one to lead with.

**9:25 — Plan the placement.** Open **Stock Placement**, pick Pymetrozine. Look at the top three rows: which districts are ACT NOW, what are the recommended units, and what's the per-district reasoning? Copy the top-3 into your call agenda.

**9:35 — Run the portfolio check.** Your CMO is preparing the quarterly board deck on ESG. Back to **ESG Compliance**, scroll down to **Portfolio Audit**. Tap the 10 molecules that make up 70 % of your North India revenue. Click **Run Portfolio Audit**. The donut tells you what % of your revenue is GREEN / AMBER / RED for the EU market. You forward a screenshot to your CMO.

**9:45 — Phrase it in plain English.** Open **Ask AgroIntel**. Type *"Top 5 molecules in Bathinda by value"*. Use the answer table in your call.

**10:00.** You start the call with a ranked playbook per district, an ESG-defensible top pick, and a portfolio-level audit number. Total time: 45 minutes. You used five screens.

---

## 5. Tips for Getting the Most Value

1. **Always run an ESG check before pushing a molecule into a basmati territory** — basmati buyers in the EU and Japan apply very low MRLs. Tricyclazole, Carbendazim and the neonicotinoids are the usual surprises.
2. **Use the Portfolio Audit before any regulatory review.** It takes 30 seconds and gives you a defensible "% of revenue exposed" number.
3. **Switch the dashboard map between metrics in order.** Consumption shows *where the money already is*. Pest Risk shows *where it's about to be*. Stock Priority shows *what you should actually do this week*. The story is in the transition between them.
4. **The #1 ranked molecule on Pest Intelligence isn't always the top seller — and that's the point.** ESG-favourable molecules will rank higher than higher-volume neonicotinoids. That's the company's defensible offer.
5. **Watch the resistance-rotation note** at the end of every recommendation card. If you're recommending a Diamide for the third spray window in a row, rotate.
6. **Verify a forecast by district before you act on it.** The Punjab-total view smooths the swings. Switch to Bathinda / Ludhiana / Sangrur individually to see the real seasonal shape.
7. **Use "Ask AgroIntel" for quick lookups, not for analysis.** It's fast for "top 5 in X" or "ESG of Y in Z". For comparisons across molecules, use the Molecules table side-by-side.
8. **Re-run ESG checks periodically.** EU restrictions change. Today's AMBER can become tomorrow's RED. Every check you run is logged for your audit trail.

---

## 6. FAQ

**Q. Is this real-time data?**
Honestly, no — not yet. The current MVP runs on **demonstration data** built from publicly known facts (molecule registries, EU/US/JP regulatory positions, Punjab agronomic patterns) combined with procedurally-generated illustrative values for consumption volumes, forecast curves, pest risk scores and stock priorities. The molecule names, regulatory facts, district boundaries and ESG rules are real. The volumes, forecast numbers and pest scores are illustrative. Plugging in live data feeds from CIBRC, the EU Pesticides Database, IMD weather and the National Pest Surveillance System is the next phase.

**Q. Is the ESG score a machine-learning model?**
No, and it shouldn't be. The ESG engine is a **deterministic rules engine**. It evaluates 8 named rules in a fixed order and returns the exact list of rules that fired. The score is `100 − 40 × (RED rules) − 15 × (AMBER rules)`, floored at zero. This is by design — compliance verdicts need to be 100 % auditable, and a "probability of being safe" is not something a regulator will accept.

**Q. How accurate are the forecasts?**
The forecasts in the MVP follow a realistic seasonal pattern (insecticides peak with kharif, fungicides with monsoon, herbicides at land preparation) but the numeric levels are not derived from a trained model. The ±20 % confidence band shown around the curve is a fixed band, not a statistical interval. A production deployment would replace this with a trained Prophet / SARIMAX model on historical district-month consumption.

**Q. Where do the pest risk scores come from?**
From a hand-tuned bias map — the locations of the hot zones (BPH in Sangrur and Ludhiana, Whitefly in Bathinda) reflect real Punjab agronomic patterns. The numeric scores themselves are not from a live surveillance system. A production deployment would compute risk from temperature, rainfall, humidity and NCIPM surveillance counts.

**Q. Can the "Ask AgroIntel" chat make changes or run any query I type?**
No. The language model only **classifies the intent** of your question (one of six pre-defined categories) and extracts parameters. The actual database query is one of six fixed, read-only code paths. The model can't write data, can't compose its own query, and can't access anything outside those six look-ups.

**Q. Why is my company's name "Demo Agrochem Co"?**
Because you're logged in with the seeded demo analyst account. Register a new account from the login screen and you can set your own name and company.

**Q. Is there a mobile app?**
No, and not on the roadmap for the MVP. AgroIntel is designed desktop-first — it's the kind of tool a sales planner uses on Monday morning at their laptop. The layout adapts gracefully to a tablet but the dashboard map experience is best at 1280 px and above.

**Q. What happens if I click "Reseed demo data" in Settings?**
If you're logged in as the **admin** user, it drops the seeded reference and market collections and rebuilds them with fresh randomised values (still deterministic — same seed, same values). It does **not** delete user accounts or the ESG decision log. Useful between presentations.
