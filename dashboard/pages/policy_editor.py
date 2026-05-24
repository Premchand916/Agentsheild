import streamlit as st
import yaml
from pathlib import Path

st.set_page_config(page_title="Policy Editor - AgentShield", page_icon="🛡️", layout="wide")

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

st.title("⚙️ Visual Policy Manager")
st.write("View and configure baseline policy rules governing your agent environments.")

POLICY_FILE = Path("policies/default_policies.yaml")

def load_policy_yaml() -> dict:
    if not POLICY_FILE.exists():
        return {}
    try:
        with open(POLICY_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception as e:
        st.error(f"Error reading policy file: {e}")
        return {}

def save_policy_yaml(data: dict):
    try:
        POLICY_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(POLICY_FILE, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, default_flow_style=False)
        st.success("Policies saved successfully!")
    except Exception as e:
        st.error(f"Error saving policy file: {e}")

policy_data = load_policy_yaml()

if not policy_data:
    st.warning("No policy config loaded.")
else:
    st.subheader(f"Baseline: {policy_data.get('name', 'N/A')} (v{policy_data.get('version', '1.0')})")
    st.info(policy_data.get("description", ""))
    
    rules = policy_data.get("rules", [])
    
    # Display each rule as a dropdown expander
    for idx, rule in enumerate(rules):
        with st.expander(f"Rule: {rule.get('id')} ({rule.get('description', '')})"):
            rule_str = yaml.dump(rule, default_flow_style=False)
            new_rule_str = st.text_area(f"Edit YAML for {rule.get('id')}", rule_str, height=200, key=f"rule_{idx}")
            
            if new_rule_str != rule_str:
                try:
                    parsed_rule = yaml.safe_load(new_rule_str)
                    if parsed_rule and st.button(f"Save changes to {rule.get('id')}", key=f"save_{idx}"):
                        policy_data["rules"][idx] = parsed_rule
                        save_policy_yaml(policy_data)
                        st.rerun()
                except Exception as ex:
                    st.error(f"Invalid YAML: {ex}")
