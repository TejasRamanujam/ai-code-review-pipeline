import re
from typing import List, Dict, Any


SQL_INJECTION_PATTERNS = [
    (r"(?i)'\s*OR\s+1\s*=\s*1\s*'", "critical", "SQL injection: tautology pattern detected"),
    (r"(?i)UNION\s+SELECT", "critical", "SQL injection: UNION SELECT pattern"),
    (r"(?i)concat\s*\(", "high", "SQL injection: concat() used in query building"),
    (r"(?i)drop\s+table", "critical", "SQL injection: DROP TABLE statement"),
    (r"(?i)exec\s*\(\s*@", "critical", "SQL injection: EXEC with variable"),
]

XSS_PATTERNS = [
    (r"(?i)<script.*?>", "high", "XSS: <script> tag in output"),
    (r"(?i)onerror\s*=", "high", "XSS: onerror event handler"),
    (r"(?i)javascript\s*:", "high", "XSS: javascript: protocol"),
    (r"(?i)document\.cookie", "medium", "XSS: document.cookie access in JS"),
    (r"(?i)innerHTML\s*=", "medium", "XSS: innerHTML assignment without sanitization"),
    (r"(?i)eval\s*\(.*\+", "high", "XSS: eval() with concatenated input"),
]

SECRET_PATTERNS = [
    (r'(?i)(password|passwd)\s*=\s*["\'][^"\']+["\']', "high", "Hardcoded password detected"),
    (r'(?i)api_key\s*=\s*["\'][^"\']+["\']', "high", "Hardcoded API key detected"),
    (r'(?i)secret\s*=\s*["\'][^"\']+["\']', "high", "Hardcoded secret detected"),
    (r'(?i)token\s*=\s*["\'][^"\']+["\']', "high", "Hardcoded token detected"),
    (r'(?i)access_key\s*=\s*["\'][^"\']+["\']', "high", "Hardcoded access key detected"),
    (r'(?i)private_key\s*=\s*["\'][^"\']+["\']', "critical", "Hardcoded private key detected"),
]

COMMAND_INJECTION_PATTERNS = [
    (r'(?i)os\.system\s*\(', "critical", "Command injection: os.system() call"),
    (r"(?i)subprocess\.(call|run|Popen)\s*\(", "high", "Command injection: subprocess call"),
    (r"(?i)eval\s*\(\s*[^)]*input", "critical", "Command injection: eval() with user input"),
    (r"(?i)exec\s*\(\s*[^)]*input", "critical", "Command injection: exec() with user input"),
    (r"(?i)shell\s*=\s*True", "high", "Command injection: shell=True in subprocess"),
]


def analyze_security(diff_text: str) -> List[Dict[str, Any]]:
    issues = []
    lines = diff_text.split("\n")

    all_patterns = (SQL_INJECTION_PATTERNS + XSS_PATTERNS +
                    SECRET_PATTERNS + COMMAND_INJECTION_PATTERNS)

    for line_idx, line in enumerate(lines):
        if not line.startswith("+") and not line.startswith("-"):
            continue
        for pattern, severity, message in all_patterns:
            if re.search(pattern, line):
                issues.append({
                    "severity": severity,
                    "file": _extract_file(lines, line_idx),
                    "line": line_idx + 1,
                    "message": message,
                    "category": "security",
                    "code_snippet": line.strip()[:120],
                })

    return issues


def _extract_file(lines: List[str], idx: int) -> str:
    for i in range(idx, -1, -1):
        m = re.search(r'^\+\+\+\s+b/(.+)$', lines[i])
        if m:
            return m.group(1)
        m = re.search(r'^---\s+a/(.+)$', lines[i])
        if m:
            return m.group(1)
    return "unknown"
