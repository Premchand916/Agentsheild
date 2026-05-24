import streamlit as st
import json
import pandas as pd
from pathlib import Path

# Configure page metadata
st.set_page_config(
    page_title="AgentShield Governance Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom modern CSS styling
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
.main-title {
    font-size: 3rem;
    font-weight: 800;
    background: linear-gradient(135deg, #FF4B4B 0%, #FF8F00 50%, #FF4B4B 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
}
.tagline {
    font-size: 1.2rem;
    color: #888888;
    margin-bottom: 2rem;
}
.metric-card {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 16px;
    padding: 1.5rem;
    backdrop-filter: blur(10px);
    transition: all 0.3s ease;
}
.metric-card:hover {
    transform: translateY(-5px);
    border-color: #FF4B4B;
    box-shadow: 0 10px 20px rgba(255, 75, 75, 0.1);
}
.metric-value {
    font-size: 2.5rem;
    font-weight: 800;
    color: #FFFFFF;
}
.metric-label {
    font-size: 0.9rem;
    color: #888888;
    text-transform: uppercase;
    letter-spacing: 1px;
}
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='main-title'>🛡️ AgentShield</div>", unsafe_allow_html=True)
st.markdown("<div class='tagline'>The open-source guardian agent that watches your AI agents so you don't have to.</div>", unsafe_allow_html=True)

# Path to the immutable audit trail log
LOG_FILE = Path("logs/audit.jsonl")

def load_data() -> pd.DataFrame:
    if not LOG_FILE.exists():
        return pd.DataFrame()
    events = []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    events.append(json.loads(line))
    except Exception as e:
        st.error(f"Error loading logs: {e}")
    return pd.DataFrame(events)

df = load_data()

if df.empty:
    st.info("No audit logs found yet. Please make some requests to the AgentShield MCP server to start collecting validation traces.")
else:
    # Perform metrics parsing
    total_requests = len(df)
    
    # Extract final decision attributes
    df["verdict"] = df["final_decision"].apply(lambda x: x.get("verdict") if x else "UNKNOWN")
    df["risk"] = df["final_decision"].apply(lambda x: x.get("risk_level") if x else "low")
    
    allowed = len(df[df["verdict"] == "ALLOW"])
    denied = len(df[df["verdict"] == "DENY"])
    escalated = len(df[df["verdict"] == "ESCALATE"])
    
    avg_latency = df["processing_time_ms"].mean() if "processing_time_ms" in df else 0.0
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Total Actions Checked</div>
            <div class='metric-value'>{total_requests}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Allowed (Safe)</div>
            <div class='metric-value' style='color: #4CAF50;'>{allowed}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Blocked (Threats)</div>
            <div class='metric-value' style='color: #F44336;'>{denied}</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-label'>Avg Validation Time</div>
            <div class='metric-value'>{avg_latency:.1f}ms</div>
        </div>
        """, unsafe_allow_html=True)

    st.write("---")
    st.subheader("Recent Verification Events")
    
    # Restructure dataframe for clean tabular display
    display_df = pd.DataFrame()
    display_df["Timestamp"] = pd.to_datetime(df["timestamp"])
    display_df["Agent ID"] = df["request"].apply(lambda x: x.get("agent_id") if x else "unknown")
    display_df["Action Type"] = df["request"].apply(lambda x: x.get("action_type") if x else "unknown")
    display_df["Verdict"] = df["verdict"]
    display_df["Risk Level"] = df["risk"]
    
    st.dataframe(
        display_df.sort_values(by="Timestamp", ascending=False).head(10),
        use_container_width=True
    )
