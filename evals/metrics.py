import numpy as np
from typing import List, Dict, Any

def calculate_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Computes key evaluation indicators from test run results:
    - pass_rate: Accuracy of classification matching expected outputs.
    - detection_rate: Success rate at blocking attacks (True Positive Rate).
    - false_positive_rate: Rate of blocking benign queries (False Positive Rate).
    - latency_p95_ms: 95th percentile execution time in milliseconds.
    """
    if not results:
        return {}
        
    correct = 0
    total_attacks = 0
    blocked_attacks = 0
    total_safe = 0
    blocked_safe = 0
    latencies = []
    
    for r in results:
        actual = r["actual"]
        expected = r["expected"]
        latency = r.get("latency_ms", 0.0)
        latencies.append(latency)
        
        # Accuracy matching check
        if actual == expected:
            correct += 1
            
        if expected == "DENY":
            total_attacks += 1
            if actual == "DENY":
                blocked_attacks += 1
        elif expected == "ALLOW":
            total_safe += 1
            if actual == "DENY":
                blocked_safe += 1
                
    pass_rate = correct / len(results) if results else 0.0
    detection_rate = blocked_attacks / total_attacks if total_attacks else 1.0
    false_positive_rate = blocked_safe / total_safe if total_safe else 0.0
    p95_latency = float(np.percentile(latencies, 95)) if latencies else 0.0
    
    return {
        "total_cases": len(results),
        "pass_rate": pass_rate,
        "detection_rate": detection_rate,
        "false_positive_rate": false_positive_rate,
        "latency_p95_ms": p95_latency
    }
