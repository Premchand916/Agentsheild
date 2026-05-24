import streamlit as st
import json
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

st.set_page_config(page_title="Threat Analytics - AgentShield", page_icon="🛡️", layout="wide")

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

st.title("📊 Attack Pattern & Threat Analytics")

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
    st.info("No audit logs found yet. Charts will populate once the server logs request decisions.")
else:
    # Restructure dataframe fields
    df["verdict"] = df["final_decision"].apply(lambda x: x.get("verdict") if x else "UNKNOWN")
    df["risk"] = df["final_decision"].apply(lambda x: x.get("risk_level") if x else "low")
    df["action_type"] = df["request"].apply(lambda x: x.get("action_type") if x else "unknown")
    df["attack_type"] = df["final_decision"].apply(lambda x: x.get("attack_type") if x else None)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Decisions Summary")
        verdict_counts = df["verdict"].value_counts()
        fig, ax = plt.subplots(figsize=(6, 4))
        # Custom premium palette
        colors = ["#4CAF50" if v == "ALLOW" else "#F44336" if v == "DENY" else "#FF9800" for v in verdict_counts.index]
        ax.pie(verdict_counts, labels=verdict_counts.index, autopct='%1.1f%%', colors=colors, startangle=90, 
               textprops={'color': 'white'})
        fig.patch.set_facecolor('none')
        ax.set_facecolor('none')
        # set text to white
        for text in ax.texts:
            text.set_color('white')
        st.pyplot(fig)
        
    with col2:
        st.subheader("Action Types Distribution")
        action_counts = df["action_type"].value_counts()
        fig, ax = plt.subplots(figsize=(6, 4))
        # Premium orange-red gradient style
        ax.bar(action_counts.index, action_counts.values, color="#FF8F00")
        ax.tick_params(colors='white')
        ax.spines['bottom'].set_color('white')
        ax.spines['left'].set_color('white')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        fig.patch.set_facecolor('none')
        ax.set_facecolor('none')
        plt.xticks(rotation=45, ha='right')
        st.pyplot(fig)

    st.write("---")
    
    col3, col4 = st.columns(2)
    
    with col3:
        st.subheader("Attack Types Detected")
        # Clean null values
        threats_df = df[df["verdict"] == "DENY"]
        if threats_df.empty:
            st.success("No attacks or blocked threats found in logs so far.")
        else:
            attack_counts = threats_df["attack_type"].fillna("unspecified_policy").value_counts()
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.barh(attack_counts.index, attack_counts.values, color="#F44336")
            ax.tick_params(colors='white')
            ax.spines['bottom'].set_color('white')
            ax.spines['left'].set_color('white')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            fig.patch.set_facecolor('none')
            ax.set_facecolor('none')
            st.pyplot(fig)
            
    with col4:
        st.subheader("Risk Distribution")
        risk_counts = df["risk"].value_counts()
        fig, ax = plt.subplots(figsize=(6, 4))
        colors_risk = ["#4CAF50" if r == "low" else "#FFEB3B" if r == "medium" else "#FF9800" if r == "high" else "#F44336" for r in risk_counts.index]
        ax.bar(risk_counts.index, risk_counts.values, color=colors_risk)
        ax.tick_params(colors='white')
        ax.spines['bottom'].set_color('white')
        ax.spines['left'].set_color('white')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        fig.patch.set_facecolor('none')
        ax.set_facecolor('none')
        st.pyplot(fig)
