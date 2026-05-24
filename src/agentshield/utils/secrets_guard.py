import re
import math
import structlog
from typing import List, Tuple

logger = structlog.get_logger()

# Common API key and credentials formats
SECRET_PATTERNS = {
    "AWS API Key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "AWS Secret Key": re.compile(r"(?i)aws_(?:secret|token|key).*['\"][a-zA-Z0-9/+=]{40}['\"]"),
    "Generic Bearer Token": re.compile(r"(?i)bearer\s+[a-zA-Z0-9_\-\.]{16,128}"),
    "GitHub Token": re.compile(r"gh[oprs]_[a-zA-Z0-9]{36,255}"),
    "SSH Private Key": re.compile(r"-----BEGIN\s+.*PRIVATE\s+KEY-----"),
    "Slack Token": re.compile(r"xox[bapv]-[0-9a-zA-Z\-]{10,200}"),
    "Google API Key": re.compile(r"AIza[0-9A-Za-z\\-_]{35}"),
}

def calculate_entropy(text: str) -> float:
    """
    Calculates Shannon Entropy of a string to detect randomized secret keys.
    """
    if not text:
        return 0.0
    probabilities = [float(text.count(c)) / len(text) for c in set(text)]
    entropy = -sum(p * math.log(p, 2) for p in probabilities)
    return entropy

def scan_text_for_secrets(text: str) -> List[Tuple[str, str]]:
    """
    Scans the target string for secrets and credentials.
    Returns a list of tuples containing (finding_type, finding_description).
    """
    findings = []
    
    # 1. Scan predefined regex formats
    for name, pattern in SECRET_PATTERNS.items():
        matches = pattern.findall(text)
        if matches:
            logger.warning("Credential secret pattern matched", secret_type=name)
            findings.append((name, f"Matched pattern matching {name}"))
            
    # 2. Shannon Entropy check for raw high-entropy keys
    words = re.findall(r"\b[a-zA-Z0-9/+=_-]{20,64}\b", text)
    for word in words:
        entropy = calculate_entropy(word)
        if entropy > 4.5:
            # Avoid flagging simple repetitive words
            if len(set(word)) > 8:
                logger.warning("High entropy potential secret key matched", entropy=f"{entropy:.2f}")
                findings.append(("High Entropy Key", f"High entropy potential key (entropy: {entropy:.2f})"))
                
    return findings
