import streamlit as st
import random
import re
from html import escape
import math
import matplotlib.pyplot as plt
import pandas as pd

st.set_page_config(page_title="Hi-Lo Casino", layout="wide")

# -----------------------
# Constants / helpers
# -----------------------
RANKS = ['A','2','3','4','5','6','7','8','9','10','J','Q','K']
SUITS = ['♠','♥','♦','♣']

PAYOUT_RATIO = 1.0  

def rank_value(rank):
    if rank == 'A': return 1
    if rank == 'J': return 11
    if rank == 'Q': return 12
    if rank == 'K': return 13
    return int(rank)

def new_deck():
    deck = []
    for r in RANKS:
        for s in SUITS:
            deck.append({'rank': r, 'suit': s})
    return deck

# -----------------------
# SVG card rendering
# -----------------------
def svg_card_front(card, width=100, height=180):
    rank = escape(card['rank'])
    suit = escape(card['suit'])
    color = "#d33" if suit in ['♥','♦'] else "#111"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 160 240">
    <defs>
      <style>
        .card {{ fill: white; stroke: #333; stroke-width: 2; rx:12; ry:12; }}
        .rank {{ font-family: "Arial"; font-size:28px; font-weight:700; }}
        .suit {{ font-size:40px; }}
      </style>
    </defs>
    <rect class="card" x="2" y="2" width="156" height="236" rx="12" ry="12"/>
    <text x="14" y="36" fill="{color}" class="rank">{rank}</text>
    <text x="14" y="72" fill="{color}" class="suit">{suit}</text>
    <text x="126" y="204" transform="rotate(180 126 204)" fill="{color}" class="rank">{rank}</text>
    <text x="126" y="168" transform="rotate(180 126 168)" fill="{color}" class="suit">{suit}</text>
    </svg>'''
    return svg

def svg_card_back(width=160, height=240):
    """Return SVG for card back. Prefer external file at `svg_symbols/card_back.svg`.
    Falls back to the inline SVG if file not found or unreadable.
    """
    try:
        from pathlib import Path
        p = Path(__file__).parent / "svg_symbols" / "card_back.svg"
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            m = re.search(r"<svg\b([^>]*)>", txt, flags=re.IGNORECASE)
            if m:
                orig_attrs = m.group(1)
                cleaned = re.sub(r"\s(width|height|viewBox)\s*=\s*(?:\"[^\"]*\"|'[^']*')", "", orig_attrs, flags=re.IGNORECASE)
                new_open = f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid meet"{cleaned}>'
                txt = txt[:m.start()] + new_open + txt[m.end():]
            return txt
    except Exception:
        pass

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
    <defs>
        <linearGradient id="g" x1="0" x2="1" y1="0" y2="1">
            <stop offset="0" stop-color="#0d47a1"/>
            <stop offset="1" stop-color="#1976d2"/>
        </linearGradient>
    </defs>
    <rect x="2" y="2" width="156" height="236" rx="12" ry="12" fill="url(#g)" stroke="#023e8a" stroke-width="2"/>
    <g transform="translate(0,0)">
        <circle cx="80" cy="70" r="34" fill="rgba(255,255,255,0.06)"/>
        <circle cx="80" cy="150" r="34" fill="rgba(255,255,255,0.06)"/>
        <g font-size="26" fill="rgba(255,255,255,0.95)" font-family="Arial" text-anchor="middle">
            <text x="80" y="78">HI</text>
            <text x="80" y="158">LO</text>
        </g>
    </g>
    </svg>'''
    return svg

def svg_to_div(svg_str, extra_class=""):
    return f'<div class="card-wrap {extra_class}">{svg_str}</div>'

# -----------------------
# Rig / bias utilities
# -----------------------
def select_rig_percent(mode_label):
    # rig_percent controls the chance the dealer will force a losing card on a prediction
    mapping = {
        "Fair (0%)": 0,
        "Mild Rig (30%)": 30,
        "Medium Rig (60%)": 60,
        "Heavy Rig (90%)": 90,
        "Guaranteed Lose (100%)": 100,
        "Favored High (10%)": 0,
        "Favored High (30%)": 0,
        "Favored Low (10%)": 0,
        "Favored Low (30%)": 0,
    }
    return mapping.get(mode_label, 0)

def force_loss_from_deck(deck, current_card, guess):
    """Pick a card from deck that makes the player lose relative to current_card."""
    curr_val = rank_value(current_card['rank'])
    if guess == "HIGH":
        losing = [c for c in deck if rank_value(c['rank']) < curr_val]
    else:  
        losing = [c for c in deck if rank_value(c['rank']) > curr_val]

    if losing:
        pick = random.choice(losing)
        deck.remove(pick)
        return pick
    return deck.pop(0)

def draw_fair(deck):
    return deck.pop(0)

# -----------------------
# Monte Carlo simulator
# -----------------------
def monte_carlo_simulate(start_balance, bet_amount, rounds, rig_percent, trials):
    results = []
    for t in range(trials):
        bal = start_balance
        deck = new_deck()
        random.shuffle(deck)
        for r in range(rounds):
            if bal < bet_amount:
                break
            if not deck:
                deck = new_deck()
                random.shuffle(deck)
            current_card = deck.pop(0)
            guess = random.choice(["HIGH","LOW"])
            if not deck:
                deck = new_deck()
                random.shuffle(deck)
            if random.randint(1,100) <= rig_percent:
                next_card = force_loss_from_deck(deck, current_card, guess)
            else:
                next_card = draw_fair(deck)
            v_curr = rank_value(current_card['rank'])
            v_next = rank_value(next_card['rank'])
            if v_next == v_curr:
                bal -= bet_amount
            elif (v_next > v_curr and guess == "HIGH") or (v_next < v_curr and guess == "LOW"):
                bal += bet_amount * PAYOUT_RATIO
            else:
                bal -= bet_amount
        results.append(bal)
    return results

# -----------------------
# Session state init
# -----------------------
if "deck" not in st.session_state:
    d = new_deck()
    random.shuffle(d)
    st.session_state.deck = d

if "facedown" not in st.session_state:
    st.session_state.facedown = None

if "current" not in st.session_state:
    st.session_state.current = None

if "next_card" not in st.session_state:
    st.session_state.next_card = None

if "pending_reveal" not in st.session_state:
    st.session_state.pending_reveal = None
if "pending_guess" not in st.session_state:
    st.session_state.pending_guess = None

if "message" not in st.session_state:
    st.session_state.message = "Welcome! Shuffle and place a card to start."

if "history" not in st.session_state:
    st.session_state.history = [] 

if "balance" not in st.session_state:
    st.session_state.balance = 100.0  

# -----------------------
# Sidebar controls
# -----------------------
st.sidebar.title("Dealer Controls")
rig_mode = st.sidebar.selectbox(
    "Rig Mode",
    [
        "Fair (0%)",
        "Mild Rig (30%)",
        "Medium Rig (60%)",
        "Heavy Rig (90%)",
        "Guaranteed Lose (100%)",
    ],
    help=(
        "Chance the dealer will *force* a losing next-card when you make a prediction. "
        "When the rig triggers, the dealer selects (from remaining cards) a card that makes your prediction lose — "
        "e.g., if you predict HIGH, the dealer prefers a lower card; if you predict LOW, the dealer prefers a higher card. "
        "Ties count as losses. The listed percentages are the per-round probability of forcing a losing card."
    ),
)
st.sidebar.markdown(
    """
**How Rigging Works**

- **Rig probability**: each round there is a X% chance (as shown in the selected Rig Mode) the dealer will force a losing card.
- **Forced-loss selection**: the dealer picks a card from the remaining deck that would make your prediction fail (if such a card exists).
- **Ties**: if the revealed card ties the current card in rank, the player is treated as losing.
- **Payouts**: payouts and tie-handling affect expected value; a small change in payout can also produce a house edge.
""",
    unsafe_allow_html=True,
)
rig_percent = select_rig_percent(rig_mode)

st.sidebar.markdown("---")
shuffle_times = 1

bias_high = 0
bias_low = 0

st.sidebar.caption(
    "Rigging: 'Rig Mode' determines the probability the dealer will force a losing card when you predict."
)

st.sidebar.markdown("---")
st.sidebar.subheader("Bank / Bets")
st.sidebar.write(f"Balance: ₱{st.session_state.balance:,.2f}")
bet = st.sidebar.number_input("Bet amount", min_value=1.0, max_value=10000.0, value=10.0, step=1.0)
topup_amt = st.sidebar.number_input("Top-up amount", min_value=1.0, max_value=100000.0, value=50.0, step=1.0)
if st.sidebar.button("Top-up Balance"):
    st.session_state.balance += float(topup_amt)
    st.session_state.message = f"Balance topped up by ₱{topup_amt:.2f}. New balance ₱{st.session_state.balance:,.2f}"

if st.sidebar.button("Reset Balance to 0"):
    st.session_state.balance = 0.0
    st.session_state.message = "Balance reset to ₱0.00."

st.sidebar.markdown("---")
st.sidebar.subheader("Monte Carlo Simulator")
mc_rounds = st.sidebar.number_input("Rounds per trial", min_value=1, max_value=20000, value=100, step=1)
mc_trials = st.sidebar.number_input("Trials", min_value=10, max_value=5000, value=1000, step=10)
mc_bet = st.sidebar.number_input("Simulation bet", min_value=1.0, max_value=10000.0, value=bet, step=1.0)
mc_compare_mode = st.sidebar.selectbox("Compare", ["Fair vs Tweaked (rig)", "Fair vs Tweaked (payout)"])

if st.sidebar.button("Run Monte Carlo"):
    with st.spinner("Running Monte Carlo... This may take a moment..."):
        start_balance = float(st.session_state.balance)
        rounds = int(mc_rounds)
        trials = int(mc_trials)
        bet_sim = float(mc_bet)

        nets_fair = monte_carlo_simulate(start_balance, bet_sim, rounds, 0, trials)

        if mc_compare_mode == "Fair vs Tweaked (rig)":
            nets_tweak = monte_carlo_simulate(start_balance, bet_sim, rounds, rig_percent, trials)
            tweak_label = f"Rigged ({rig_mode})"
        else:
            original = globals().get('PAYOUT_RATIO', 1.0)
            try:
                globals()['PAYOUT_RATIO'] = max(0.0, original * 0.95)
                nets_tweak = monte_carlo_simulate(start_balance, bet_sim, rounds, 0, trials)
                tweak_label = f"Payout {globals()['PAYOUT_RATIO']:.2f}x"
            finally:
                globals()['PAYOUT_RATIO'] = original

        def summarize(nets):
            arr = pd.Series(nets)
            mean_final = arr.mean()
            median_final = arr.median()
            std_final = arr.std()
            pct_profitable = (arr > start_balance).mean() * 100.0
            ev_per_play = (mean_final - start_balance) / (rounds * bet_sim) if rounds * bet_sim > 0 else float('nan')
            house_edge = -ev_per_play
            return {
                'Mean Final': mean_final,
                'Median Final': median_final,
                'Std Dev': std_final,
                'Pct Profitable': pct_profitable,
                'EV per Play': ev_per_play,
                'House Edge': house_edge,
            }

        s_fair = summarize(nets_fair)
        s_tweak = summarize(nets_tweak)

        summary_df = pd.DataFrame([s_fair, s_tweak], index=["Fair", tweak_label])

        st.sidebar.markdown("**Monte Carlo Summary (final balances)**")
        st.sidebar.dataframe(summary_df.style.format({
            'Mean Final': '₱{:,.2f}', 'Median Final': '₱{:,.2f}', 'Std Dev': '₱{:,.2f}',
            'Pct Profitable': '{:.2f}%', 'EV per Play': '{:.6f}', 'House Edge': '{:.6f}'
        }))

        fig, ax = plt.subplots(figsize=(8, 4))
        bins = 60
        ax.hist(nets_fair, bins=bins, alpha=0.6, label='Fair')
        ax.hist(nets_tweak, bins=bins, alpha=0.6, label=tweak_label)
        ax.set_title('Final Balance Distribution: Fair vs Tweaked')
        ax.set_xlabel('Final Balance')
        ax.set_ylabel('Trials')
        ax.legend()
        st.sidebar.pyplot(fig)

        mean_diff = s_tweak['Mean Final'] - s_fair['Mean Final']
        house_edge_est = s_tweak['House Edge']
        st.session_state.message = (
            f"MC done. Fair mean ₱{s_fair['Mean Final']:,.2f}; Tweaked mean ₱{s_tweak['Mean Final']:,.2f}. "
            f"Difference (Tweaked - Fair): ₱{mean_diff:,.2f}. Estimated house edge (tweaked): {house_edge_est:.6f} per bet."
        )

st.sidebar.markdown("---")
st.sidebar.caption("Tip: Monte Carlo here simulates random 50/50 guesses; results illustrate statistical effect of rig/payout tweaks.")

# -----------------------
# Improved shuffle + CSS
# -----------------------
shuffle_css = """
<style>
.main-area { display:flex; gap:20px; align-items:flex-start; }
.left-col { width: 520px; }
.right-col { flex: 1; }
.card-wrap { width:160px; height:240px; perspective:1000px; display:inline-block; margin:6px; }
.card-inner { width:160px; height:240px; position:relative; transform-style:preserve-3d; transition: transform 0.6s; }
.card-front, .card-back { position:absolute; width:160px; height:240px; left:0; top:0; backface-visibility:hidden; border-radius:12px; }
.card-front { transform: rotateY(180deg); }
.flip .card-inner { transform: rotateY(180deg); }
.shuffle-stack { position:relative; width:220px; height:260px; }
.shuffle-card { position:absolute; left:30px; top:10px; transform-origin:center; opacity:0; }
@keyframes shuffleMove {
    0% { transform: translateX(0) rotate(0); opacity:0.2; }
    25% { transform: translateX(-80px) rotate(-25deg); opacity:1; }
    50% { transform: translateX(90px) rotate(20deg); }
    75% { transform: translateX(-40px) rotate(-8deg); }
    100% { transform: translateX(0) rotate(0); opacity:1; }
}
/* Make message box high-contrast to ensure readability */
.msg { padding:10px; background: #0b3d91; color: #ffffff; border-radius:8px; margin-bottom:8px; font-weight:600; }
.stats { font-size:0.95rem; color:#333; }
.deck-info { font-size:0.95rem; color:#666; }
.button-row { display:flex; gap:8px; margin-top:8px; }
</style>
"""
st.markdown(shuffle_css, unsafe_allow_html=True)

def render_shuffle_animation(times=2):
    back = svg_card_back()
    html = '<div class="shuffle-stack">'
    for i in range(6):
        delay = i * 0.06
        style = f"animation: shuffleMove 0.9s ease-in-out {delay}s both;"
        html += f'<div class="shuffle-card" style="{style}">{back}</div>'
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

# -----------------------
# Main layout
# -----------------------
st.title("🎲 Hi-Lo Casino ")
left, right = st.columns([0.6, 1])

with left:
    st.markdown("### Table")
    st.markdown(f'<div class="msg">{escape(st.session_state.message)}</div>', unsafe_allow_html=True)

    st.markdown("<div class='button-row'>", unsafe_allow_html=True)
    if st.button("🔀 Shuffle Deck"):
        deck = new_deck()
        random.shuffle(deck)
        rig_top_n = int(len(deck)*0.4)
        highs = [c for c in deck if rank_value(c['rank']) >= 8]
        lows  = [c for c in deck if rank_value(c['rank']) <= 3]
        mids  = [c for c in deck if 4 <= rank_value(c['rank']) <= 7]
        random.shuffle(highs); random.shuffle(lows); random.shuffle(mids)
        top_chunk = []
        high_needed = int((bias_high/100)*rig_top_n)
        low_needed  = int((bias_low/100)*rig_top_n)
        mid_needed  = rig_top_n - (high_needed+low_needed)
        top_chunk.extend(highs[:high_needed])
        top_chunk.extend(lows[:low_needed])
        top_chunk.extend(mids[:max(0, mid_needed)])
        rest = [c for c in deck if c not in top_chunk]
        random.shuffle(rest)
        deck = top_chunk + rest
        if len(deck) < 2:
            deck = new_deck(); random.shuffle(deck)
        st.session_state.current = deck.pop(0)
        st.session_state.facedown = deck.pop(0)
        st.session_state.deck = deck
        st.session_state.next_card = None
        st.session_state.message = "Deck shuffled — current card revealed, mystery placed facedown. Predict HIGH or LOW."
        for _ in range(shuffle_times):
            render_shuffle_animation(times=shuffle_times)
    st.markdown("</div>", unsafe_allow_html=True)

    cols_cards = st.columns(2)
    if st.session_state.current:
        cols_cards[0].markdown("**Current card (face-up):**")
        cols_cards[0].markdown(svg_to_div(svg_card_front(st.session_state.current)), unsafe_allow_html=True)
    else:
        cols_cards[0].markdown("**Current card (face-up):**")
        cols_cards[0].write("(none)")

    st.markdown("<div class='button-row'>", unsafe_allow_html=True)
    if st.button("🔼 Predict HIGH"):
        if st.session_state.pending_reveal is not None:
            st.session_state.message = "You already have a pending prediction — press Flip to reveal first."
        elif st.session_state.current is None or st.session_state.facedown is None:
            st.session_state.message = "Need a visible current card and a facedown mystery — shuffle to prepare."
        elif st.session_state.balance < bet:
            st.session_state.message = "Insufficient balance for that bet. Top-up or lower the bet."
        else:
            trigger = random.randint(1,100) <= rig_percent
            if trigger:
                forced = force_loss_from_deck(st.session_state.deck, st.session_state.current, "HIGH")
                st.session_state.pending_reveal = forced
                st.session_state.facedown = forced
                st.session_state.message = f"Prediction recorded. Dealer rig triggered ({rig_mode}) — press Flip to reveal."
            else:
                st.session_state.pending_reveal = st.session_state.facedown
                st.session_state.message = "Prediction recorded (fair). Press Flip to reveal."
            st.session_state.pending_guess = "HIGH"

    if st.button("🔽 Predict LOW"):
        if st.session_state.pending_reveal is not None:
            st.session_state.message = "You already have a pending prediction — press Flip to reveal first."
        elif st.session_state.current is None or st.session_state.facedown is None:
            st.session_state.message = "Need a visible current card and a facedown mystery — shuffle to prepare."
        elif st.session_state.balance < bet:
            st.session_state.message = "Insufficient balance for that bet. Top-up or lower the bet."
        else:
            trigger = random.randint(1,100) <= rig_percent
            if trigger:
                forced = force_loss_from_deck(st.session_state.deck, st.session_state.current, "LOW")
                st.session_state.pending_reveal = forced
                st.session_state.facedown = forced
                st.session_state.message = f"Prediction recorded. Dealer rig triggered ({rig_mode}) — press Flip to reveal."
            else:
                st.session_state.pending_reveal = st.session_state.facedown
                st.session_state.message = "Prediction recorded (fair). Press Flip to reveal."
            st.session_state.pending_guess = "LOW"
            
    if st.button("🃏 Flip"):
        if st.session_state.pending_reveal is None or st.session_state.pending_guess is None:
            st.session_state.message = "No pending prediction — predict HIGH or LOW first."
        else:
            reveal = st.session_state.pending_reveal
            guess = st.session_state.pending_guess
            v_curr = rank_value(st.session_state.current['rank'])
            v_next = rank_value(reveal['rank'])
            if v_next == v_curr:
                st.session_state.balance -= bet
                st.session_state.message = f"Tie! You lose ₱{bet:.2f}."
                outcome = "TIE"
            elif (v_next > v_curr and guess == "HIGH") or (v_next < v_curr and guess == "LOW"):
                st.session_state.balance += bet * PAYOUT_RATIO
                st.session_state.message = f"You WIN! Revealed card {reveal['rank']}{reveal['suit']} — +₱{bet * PAYOUT_RATIO:.2f}"
                outcome = "WIN"
            else:
                st.session_state.balance -= bet
                st.session_state.message = f"You LOSE. Revealed card {reveal['rank']}{reveal['suit']} — -₱{bet:.2f}"
                outcome = "LOSE"
            st.session_state.history.insert(0, {"guess":guess,"curr":st.session_state.current,"next":reveal,"outcome":outcome,"balance":st.session_state.balance})
            st.session_state.next_card = reveal
            st.session_state.current = reveal
            st.session_state.facedown = None
            st.session_state.pending_reveal = None
            st.session_state.pending_guess = None
    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.get('pending_guess'):
        try:
            lbl = escape(st.session_state.get('pending_guess'))
        except Exception:
            lbl = str(st.session_state.get('pending_guess'))
        st.markdown(f"<div style='margin-top:8px; color:#0b3d91; font-weight:700;'>You predicted <b>{lbl}</b>. Now flip the card.</div>", unsafe_allow_html=True)

    st.markdown("<hr/>", unsafe_allow_html=True)

    st.markdown("### Stats")
    st.markdown(f'<div class="stats">Balance: <b>₱{st.session_state.balance:,.2f}</b> </div>', unsafe_allow_html=True)
    st.markdown("Recent rounds:")
    hist = st.session_state.history[:10]
    if hist:
        rows = []
        for h in hist:
            curr = f"{h['curr']['rank']}{h['curr']['suit']}" if h.get('curr') else "-"
            nxt  = f"{h['next']['rank']}{h['next']['suit']}" if h.get('next') else "-"
            rows.append({"guess":h['guess'], "curr":curr, "next":nxt, "outcome":h['outcome'], "balance":f"₱{h['balance']:,.2f}"})
        st.table(pd.DataFrame(rows))
    else:
        st.write("No rounds yet — place a card and predict!")

with right:
    st.markdown("### Dealer / Table View")
    deck_left = len(st.session_state.deck)
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    st.markdown("**Facedown card (mystery):**")
    if st.session_state.facedown:
        st.markdown(svg_to_div(svg_card_back(), extra_class="big"), unsafe_allow_html=True)
    elif st.session_state.current:
        st.markdown(svg_to_div(svg_card_front(st.session_state.current), extra_class="big"), unsafe_allow_html=True)

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    st.markdown("### How to Use/Monte Carlo")
    st.markdown("- Use **Shuffle** to reshuffle the deck (bias controls on the sidebar affect top-of-deck).")
    st.markdown("- Place predictions whether the facedown card will be higher or lower than the current card.")
    st.markdown("- Flip the facedown card to reveal and resolve the bet.")
    st.markdown("- Shuffle the deck then bet again.")
    st.markdown("- Monte Carlo simulates many random-play trials to estimate expected balance outcomes.")
    st.markdown("- Stats of the session is displayed on the bottom of the page.")

    st.markdown("<hr/>", unsafe_allow_html=True)
    st.markdown("### Reset")

    if st.button("Reset Game (deck + history)"):
        st.session_state.deck = new_deck()
        random.shuffle(st.session_state.deck)
        st.session_state.facedown = None
        st.session_state.current = None
        st.session_state.next_card = None
        st.session_state.history = []
        st.session_state.message = "Game reset. Deck reshuffled."

st.markdown("<hr/>", unsafe_allow_html=True)
st.markdown("""
**Notes:**  
- Project In Modeling and Simulation
- Group Members:
    \n-Rigel Parco
    \n-Caren Epres
    \n-Aron Ibias
""")
