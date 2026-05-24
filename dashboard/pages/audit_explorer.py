import streamlit as st
import json
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="Audit Explorer - AgentShield", page_icon="🛡️", layout="wide")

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
</style>
""", unsafe_allow_html=True)

st.title("🔎 Audit Trail Explorer")
st.write("Search and drill down into the historical audit trail of agent evaluations.")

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
    st.info("No audit logs found yet.")
else:
    # Extract fields
    df["verdict"] = df["final_decision"].apply(lambda x: x.get("verdict") if x else "UNKNOWN")
    df["risk"] = df["final_decision"].apply(lambda x: x.get("risk_level") if x else "low")
    df["agent_id"] = df["request"].apply(lambda x: x.get("agent_id") if x else "unknown")
    df["action_type"] = df["request"].apply(lambda x: x.get("action_type") if x else "unknown")
    df["reason"] = df["final_decision"].apply(lambda x: x.get("reason") if x else "")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        search_query = st.text_input("🔍 Search by Agent ID or Action Details", "")
        
    with col2:
        verdict_filter = st.multiselect("Verdict", options=["ALLOW", "DENY", "ESCALATE"], default=["ALLOW", "DENY", "ESCALATE"])
        
    with col3:
        risk_filter = st.multiselect("Risk Level", options=["low", "medium", "high", "critical"], default=["low", "medium", "high", "critical"])

    # Apply filters
    filtered_df = df[df["verdict"].isin(verdict_filter) & df["risk"].isin(risk_filter)]
    
    if search_query:
        # Search match
        mask = (filtered_df["agent_id"].str.contains(search_query, case=False) |
                filtered_df["action_type"].str.contains(search_query, case=False) |
                filtered_df["reason"].str.contains(search_query, case=False))
        filtered_df = filtered_df[mask]
        
    st.write(f"Showing **{len(filtered_df)}** records matching query.")
    
    # Table representation
    display_df = pd.DataFrame()
    display_df["Timestamp"] = pd.to_datetime(filtered_df["timestamp"])
    display_df["Agent ID"] = filtered_df["agent_id"]
    display_df["Action Type"] = filtered_df["action_type"]
    display_df["Verdict"] = filtered_df["verdict"]
    display_df["Risk Level"] = filtered_df["risk"]
    display_df["Reasoning"] = filtered_df["reason"]
    display_df["Latency"] = filtered_df["processing_time_ms"].round(1).astype(str) + "ms"
    
    st.dataframe(
        display_df.sort_values(by="Timestamp", ascending=False),
        use_container_width=True
    )
