import streamlit as st
import json
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="Live Monitor - AgentShield", page_icon="🛡️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Inter:wght@300;400;600&display=swap');
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}
h1, h2, h3 {
    font-family: 'Outfit', sans-serif;
    font-weight: 800;
}
.event-card {
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    border-left: 6px solid #ccc;
    background: rgba(255, 255, 255, 0.05);
}
.event-allow {
    border-left-color: #4CAF50;
    box-shadow: 0 4px 10px rgba(76, 175, 80, 0.05);
}
.event-deny {
    border-left-color: #F44336;
    box-shadow: 0 4px 10px rgba(244, 67, 54, 0.05);
}
.event-escalate {
    border-left-color: #FF9800;
    box-shadow: 0 4px 10px rgba(255, 152, 0, 0.05);
}
.event-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.5rem;
}
.event-badge {
    padding: 0.2rem 0.6rem;
    border-radius: 8px;
    font-size: 0.8rem;
    font-weight: bold;
    text-transform: uppercase;
}
.badge-allow { background-color: rgba(76, 175, 80, 0.2); color: #4CAF50; }
.badge-deny { background-color: rgba(244, 67, 54, 0.2); color: #F44336; }
.badge-escalate { background-color: rgba(255, 152, 0, 0.2); color: #FF9800; }
.detail-label { color: #888888; font-size: 0.85rem; }
.detail-val { color: #FFFFFF; font-size: 0.95rem; font-family: monospace; }
</style>
""", unsafe_allow_html=True)

st.title("🛡️ Real-Time Activity Feed")
st.write("Live stream of agent requests matching baseline governance controls.")

LOG_FILE = Path("logs/audit.jsonl")

def load_data() -> list:
    if not LOG_FILE.exists():
        return []
    events = []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    events.append(json.loads(line))
    except Exception as e:
        st.error(f"Error loading logs: {e}")
    return events

events = load_data()
events.reverse() # Show newest first

if not events:
    st.info("No audit events logged yet.")
else:
    col1, col2 = st.columns([4, 1])
    with col2:
        if st.button("🔄 Refresh Logs"):
            st.rerun()

    for ev in events[:20]:
        request = ev.get("request", {})
        final_decision = ev.get("final_decision", {})
        verdict = final_decision.get("verdict", "UNKNOWN")
        risk = final_decision.get("risk_level", "low")
        timestamp = ev.get("timestamp", "")
        
        # Select card class and badge
        card_class = "event-card event-allow"
        badge_class = "event-badge badge-allow"
        if verdict == "DENY":
            card_class = "event-card event-deny"
            badge_class = "event-badge badge-deny"
        elif verdict == "ESCALATE":
            card_class = "event-card event-escalate"
            badge_class = "event-badge badge-escalate"
            
        st.markdown(f"""
        <div class='{card_class}'>
            <div class='event-header'>
                <div><strong>Agent:</strong> <code>{request.get('agent_id', 'unknown')}</code> | <strong>Action:</strong> <code>{request.get('action_type', 'unknown')}</code></div>
                <div class='{badge_class}'>{verdict}</div>
            </div>
            <div style='margin-bottom: 0.8rem;'>
                <span class='detail-label'>Reason:</span> <span style='font-size: 0.95rem;'>{final_decision.get('reason', 'N/A')}</span>
            </div>
            <div style='display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px;'>
                <div>
                    <span class='detail-label'>Confidence:</span><br/>
                    <span class='detail-val'>{final_decision.get('confidence', 0.0):.2f}</span>
                </div>
                <div>
                    <span class='detail-label'>Risk Level:</span><br/>
                    <span class='detail-val' style='text-transform: uppercase;'>{risk}</span>
                </div>
                <div>
                    <span class='detail-label'>Time Checked:</span><br/>
                    <span class='detail-val'>{timestamp[:19].replace('T', ' ')} UTC</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
