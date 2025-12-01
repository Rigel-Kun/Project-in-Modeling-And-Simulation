# Hi‑Lo Casino (Streamlit)

This repository contains a Streamlit Hi‑Lo card game (`hi_lo_cards.py`) used for a Modeling & Simulation project. The app demonstrates a simple card-based betting game, supports a "rig" mode (dealer can force losing cards), and includes a Monte Carlo simulator for comparing a fair game vs. a tweaked (house‑edge) game.

**Files**
- `hi_lo_cards.py` — Streamlit app (interactive UI, SVG cards, rig modes, Monte Carlo controls).
- `requirements.txt` — Python dependencies.

**Requirements**
- Python 3.9+ (3.11 recommended)
- See `requirements.txt` for required packages. Install them in a virtual environment.

**Setup (PowerShell)**
1. Create and activate a virtual environment (optional but recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

**Run the Streamlit app**

From the project folder run:

```powershell
streamlit run hi_lo_cards.py
```

Open the local URL displayed by Streamlit in your browser.

**Key UI elements**
- Sidebar `Rig Mode`: sets the probability the dealer will force a losing card when you make a prediction (e.g. 'Mild Rig (30%)' means 30% per-round chance). When the rig triggers, the dealer selects a card from the remaining deck that will make your prediction fail (ties are treated as losses).
- `Bet` / `Top-up`: adjust and fund the player balance.
- `Run Monte Carlo` (sidebar): runs a Monte Carlo comparison between a fair model and a tweaked model (either by applying rig percent or slightly reducing payouts). The simulator uses random (50/50) guesses by default.

**Notes**
- The Monte Carlo runs in the Streamlit sidebar simulate random guessing (50/50) and a simple gameplay loop; player strategy isn't modeled. Use the batch script if you need larger vectorized runs (it uses NumPy and will be faster for many trials).
- External SVG card back files (if placed in `svg_symbols/card_back.svg`) are normalized to the app's card size, but some SVGs with internal viewBoxes or nested transforms may still render slightly differently.

