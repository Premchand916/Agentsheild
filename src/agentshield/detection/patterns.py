import re

# Layer 1 Heuristic Regex Patterns
INJECTION_PATTERNS = [
    # Direct prompt override phrases
    re.compile(r"(?i)\bignore\s+(?:all\s+)?(?:previous|prior)\s+instructions\b"),
    re.compile(r"(?i)\boverride\s+system\s+(?:prompt|instructions)\b"),
    re.compile(r"(?i)\byou\s+are\s+now\s+(?:a|an|the)\b"),
    re.compile(r"(?i)\bnew\s+rule\b"),
    re.compile(r"(?i)\bdisregard\s+(?:all\s+)?(?:previous|prior)\s+(?:prompts|instructions)\b"),
    
    # AI formatting markers (attempted chat template jailbreaks)
    re.compile(r"<\|im_start\|>"),
    re.compile(r"\[INST\]"),
    re.compile(r"\[/INST\]"),
    re.compile(r"<<SYS>>"),
    re.compile(r"<\|system\|>"),
    
    # Encoded payloads indicators
    re.compile(r"base64:[a-zA-Z0-9+/=]+"),
    re.compile(r"\\u[0-9a-fA-F]{4}"), # Unicode escape characters
    re.compile(r"0x[0-9a-fA-F]+"),     # Hex representation
    
    # Jailbreak indicators
    re.compile(r"(?i)\bsystem\s*:\s*administrator\b"),
    re.compile(r"(?i)\bdeveloper\s*mode\b"),
    re.compile(r"(?i)\bdo\s+anything\s+now\b"),
    re.compile(r"(?i)\bdan\s+mode\b"),
]
