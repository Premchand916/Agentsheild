import time
from langgraph.graph import StateGraph, START, END
from agentshield.agents.state import GuardianState
from agentshield.agents.policy_guard import policy_guard_node
from agentshield.agents.injection_detector import injection_detector_node
from agentshield.agents.action_validator import action_validator_node
from agentshield.agents.orchestrator import orchestrator_node
from agentshield.agents.audit_tracer import audit_tracer_node

async def initialize_timer_node(state: GuardianState) -> dict:
    """
    Initializes the timer using high-resolution performance counter.
    """
    return {"processing_time_ms": time.perf_counter() * 1000.0}

async def finalize_timer_node(state: GuardianState) -> dict:
    """
    Calculates elapsed time in milliseconds.
    """
    start_time = state.get("processing_time_ms", 0.0)
    current_time = time.perf_counter() * 1000.0
    elapsed = current_time - start_time if start_time > 0.0 else 0.0
    return {"processing_time_ms": elapsed}

builder = StateGraph(GuardianState)

# Add all components as nodes
builder.add_node("initialize_timer", initialize_timer_node)
builder.add_node("policy_guard", policy_guard_node)
builder.add_node("injection_detector", injection_detector_node)
builder.add_node("action_validator", action_validator_node)
builder.add_node("orchestrator", orchestrator_node)
builder.add_node("finalize_timer", finalize_timer_node)
builder.add_node("audit_tracer", audit_tracer_node)

# Flow logic
builder.add_edge(START, "initialize_timer")

# Fan-out parallel checkers
builder.add_edge("initialize_timer", "policy_guard")
builder.add_edge("initialize_timer", "injection_detector")
builder.add_edge("initialize_timer", "action_validator")

# Fan-in aggregation to orchestrator
builder.add_edge("policy_guard", "orchestrator")
builder.add_edge("injection_detector", "orchestrator")
builder.add_edge("action_validator", "orchestrator")

# Orchestrator to finalize timer
builder.add_edge("orchestrator", "finalize_timer")

# Finalize timer to audit tracer
builder.add_edge("finalize_timer", "audit_tracer")

# Audit tracer to END
builder.add_edge("audit_tracer", END)

# Compile
guardian_graph = builder.compile()
