import streamlit as st
import random
import time
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(page_title="High-Low Dice Game", page_icon="🎲")
st.title("🎲 High-Low Dice Game")

# ---------- SESSION STATE ----------
if "balance" not in st.session_state:
    st.session_state.balance = 100
if "history" not in st.session_state:
    st.session_state.history = pd.DataFrame(columns=["Roll", "Choice", "Result", "Amount", "Balance"])
if "last_bet" not in st.session_state:
    st.session_state.last_bet = 10

# ---------- SIDEBAR: Rigging ----------
st.sidebar.header("🎛️ Rigging Controls")
rig_win_prob = st.sidebar.slider("Player Win Chance (%)", 0, 100, 45)
animation_speed = st.sidebar.slider("Dice Animation Speed (ms)", 50, 200, 100)

# ---------- WALLET TOP-UP ----------
st.sidebar.header("💰 Wallet")
top_up = st.sidebar.number_input("Top-up amount", min_value=0, value=0)
if st.sidebar.button("Top-Up"):
    st.session_state.balance += top_up
    st.success(f"Wallet topped up by ${top_up}! New balance: ${st.session_state.balance}")

# ---------- RESET GRAPHS ----------
if st.sidebar.button("Reset History & Graphs"):
    st.session_state.history = pd.DataFrame(columns=["Roll", "Choice", "Result", "Amount", "Balance"])
    st.success("History and graphs have been reset!")

# ---------- USER INPUT ----------
st.write(f"💵 Current Balance: ${st.session_state.balance}")
choice = st.radio("Bet on:", ["Low (1-3)", "High (4-6)"])
bet = st.number_input(
    "Bet amount", min_value=1, max_value=st.session_state.balance,
    value=st.session_state.last_bet
)

# Save last bet amount
st.session_state.last_bet = bet

# Multi-roll option
multi = st.checkbox("Multi-roll", value=False)
if multi:
    # keep rolls in session state so we can safely update it via callback
    if 'rolls' not in st.session_state:
        st.session_state['rolls'] = 5

    def _cap_rolls():
        # callback: enforce max 20
        if st.session_state['rolls'] > 20:
            st.session_state['rolls'] = 20

    rolls = st.number_input(
        "Number of rolls",
        min_value=2,
        max_value=20,
        value=st.session_state.get('rolls', 5),
        key='rolls',
        on_change=_cap_rolls,
    )
    if st.session_state.get('rolls', 0) > 20:
        st.warning("Number of rolls capped at 20")
    st.caption("Bet amount is applied per roll.")
else:
    rolls = 1

# ---------- SVG Dice Faces  ----------
DICE_SVGS = {
    1: """<div style="display:flex; justify-content:center; margin:10px;">
<svg width="120" height="120" viewBox="0 0 100 100" style="border-radius:20px; box-shadow: 4px 4px 12px rgba(0,0,0,0.3); background: linear-gradient(135deg,#fff,#eee);">
    <rect width="100" height="100" rx="20" ry="20" fill="transparent"/>
    <circle cx="50" cy="50" r="12" fill="#222"/>
</svg></div>""",
    2: """<div style="display:flex; justify-content:center; margin:10px;">
<svg width="120" height="120" viewBox="0 0 100 100" style="border-radius:20px; box-shadow: 4px 4px 12px rgba(0,0,0,0.3); background: linear-gradient(135deg,#fff,#eee);">
    <rect width="100" height="100" rx="20" ry="20" fill="transparent"/>
    <circle cx="30" cy="30" r="12" fill="#222"/>
    <circle cx="70" cy="70" r="12" fill="#222"/>
</svg></div>""",
    3: """<div style="display:flex; justify-content:center; margin:10px;">
<svg width="120" height="120" viewBox="0 0 100 100" style="border-radius:20px; box-shadow: 4px 4px 12px rgba(0,0,0,0.3); background: linear-gradient(135deg,#fff,#eee);">
    <rect width="100" height="100" rx="20" ry="20" fill="transparent"/>
    <circle cx="30" cy="30" r="12" fill="#222"/>
    <circle cx="50" cy="50" r="12" fill="#222"/>
    <circle cx="70" cy="70" r="12" fill="#222"/>
</svg></div>""",
    4: """<div style="display:flex; justify-content:center; margin:10px;">
<svg width="120" height="120" viewBox="0 0 100 100" style="border-radius:20px; box-shadow: 4px 4px 12px rgba(0,0,0,0.3); background: linear-gradient(135deg,#fff,#eee);">
    <rect width="100" height="100" rx="20" ry="20" fill="transparent"/>
    <circle cx="30" cy="30" r="12" fill="#222"/>
    <circle cx="30" cy="70" r="12" fill="#222"/>
    <circle cx="70" cy="30" r="12" fill="#222"/>
    <circle cx="70" cy="70" r="12" fill="#222"/>
</svg></div>""",
    5: """<div style="display:flex; justify-content:center; margin:10px;">
<svg width="120" height="120" viewBox="0 0 100 100" style="border-radius:20px; box-shadow: 4px 4px 12px rgba(0,0,0,0.3); background: linear-gradient(135deg,#fff,#eee);">
    <rect width="100" height="100" rx="20" ry="20" fill="transparent"/>
    <circle cx="30" cy="30" r="12" fill="#222"/>
    <circle cx="30" cy="70" r="12" fill="#222"/>
    <circle cx="70" cy="30" r="12" fill="#222"/>
    <circle cx="70" cy="70" r="12" fill="#222"/>
    <circle cx="50" cy="50" r="12" fill="#222"/>
</svg></div>""",
    6: """<div style="display:flex; justify-content:center; margin:10px;">
<svg width="120" height="120" viewBox="0 0 100 100" style="border-radius:20px; box-shadow: 4px 4px 12px rgba(0,0,0,0.3); background: linear-gradient(135deg,#fff,#eee);">
    <rect width="100" height="100" rx="20" ry="20" fill="transparent"/>
    <circle cx="30" cy="20" r="12" fill="#222"/>
    <circle cx="30" cy="50" r="12" fill="#222"/>
    <circle cx="30" cy="80" r="12" fill="#222"/>
    <circle cx="70" cy="20" r="12" fill="#222"/>
    <circle cx="70" cy="50" r="12" fill="#222"/>
    <circle cx="70" cy="80" r="12" fill="#222"/>
</svg></div>""",
}


# Placeholder for dice animation
dice_placeholder = st.empty()

# ---------- GAME LOGIC ----------
# Block the roll button if the number of rolls exceeds 20
roll_disabled = rolls > 20
if roll_disabled:
    st.warning("Number of rolls exceeds the maximum of 20 — reduce to enable ROLL")

btn = st.button("ROLL", disabled=roll_disabled)
if btn:
    # Ensure sufficient balance (bet applied per roll)
    total_required = bet * rolls
    if st.session_state.balance < total_required:
        ph = st.empty()
        ph.error("Not enough balance — top up")
        time.sleep(2)
        ph.empty()
    else:
        total_wins = 0
        total_losses = 0
        net_change = 0

        if rolls == 1:
            # Single roll logic (unchanged)
            for _ in range(10):
                temp_roll = random.randint(1, 6)
                dice_placeholder.markdown(DICE_SVGS[temp_roll], unsafe_allow_html=True)
                time.sleep(animation_speed / 1000)

            chance = random.randint(1, 100)
            rig_chosen = rig_win_prob
            if chance <= rig_chosen:
                dice = random.randint(1, 3) if choice.startswith("Low") else random.randint(4, 6)
                result = "WIN"
                st.session_state.balance += bet
                total_wins = 1
                net_change = bet
            else:
                dice = random.randint(4, 6) if choice.startswith("Low") else random.randint(1, 3)
                result = "LOSE"
                st.session_state.balance -= bet
                total_losses = 1
                net_change = -bet

            dice_placeholder.markdown(DICE_SVGS[dice], unsafe_allow_html=True)

            st.session_state.history = pd.concat([
                st.session_state.history,
                pd.DataFrame([{
                    "Roll": dice,
                    "Choice": choice,
                    "Result": result,
                    "Amount": bet,
                    "Balance": st.session_state.balance
                }])
            ], ignore_index=True)

            if result == "WIN":
                st.success(f"🎉 You rolled {dice} → WIN! +${bet}")
            else:
                st.error(f"🎲 You rolled {dice} → LOSE! -${bet}")

        else:
            # Multi-roll logic (unchanged)
            placeholders = []
            remaining = rolls
            while remaining > 0:
                this_row = min(5, remaining)
                cols = st.columns(this_row)
                for c in cols:
                    placeholders.append(c.empty())
                remaining -= this_row

            for r in range(rolls):
                for _ in range(6):
                    temp_roll = random.randint(1, 6)
                    placeholders[r].markdown(DICE_SVGS[temp_roll], unsafe_allow_html=True)
                    time.sleep(animation_speed / 1000)

                chance = random.randint(1, 100)
                rig_chosen = rig_win_prob
                if chance <= rig_chosen:
                    dice = random.randint(1, 3) if choice.startswith("Low") else random.randint(4, 6)
                    result = "WIN"
                    st.session_state.balance += bet
                    total_wins += 1
                    net_change += bet
                else:
                    dice = random.randint(4, 6) if choice.startswith("Low") else random.randint(1, 3)
                    result = "LOSE"
                    st.session_state.balance -= bet
                    total_losses += 1
                    net_change -= bet

                placeholders[r].markdown(DICE_SVGS[dice], unsafe_allow_html=True)

                st.session_state.history = pd.concat([
                    st.session_state.history,
                    pd.DataFrame([{
                        "Roll": dice,
                        "Choice": choice,
                        "Result": result,
                        "Amount": bet,
                        "Balance": st.session_state.balance
                    }])
                ], ignore_index=True)

            st.info(f"Multi-roll complete: {total_wins} wins, {total_losses} losses. Net change: ${net_change}")


# ---------- PLOTS ----------
if not st.session_state.history.empty:
    st.subheader("📊 Win/Loss History")
    fig, ax = plt.subplots()
    colors = ["green" if r == "WIN" else "red" for r in st.session_state.history["Result"]]
    ax.bar(st.session_state.history.index, st.session_state.history["Amount"], color=colors)
    ax.set_xlabel("Round")
    ax.set_ylabel("Bet Amount")
    st.pyplot(fig)

    st.subheader("🎲 Monte Carlo Simulation (Balance over Time)")
    fig2, ax2 = plt.subplots()
    ax2.plot(st.session_state.history["Balance"], marker='o')
    ax2.set_xlabel("Round")
    ax2.set_ylabel("Balance")
    st.pyplot(fig2)

st.write("---")
st.write("Use the sidebar to rig odds, top-up wallet, reset graphs, and see the Monte Carlo simulation of your balance over time.")
