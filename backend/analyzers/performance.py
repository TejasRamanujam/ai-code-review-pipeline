import re
from typing import List, Dict, Any


def analyze_performance(diff_text: str) -> List[Dict[str, Any]]:
    issues = []
    lines = diff_text.split("\n")

    issues.extend(_detect_nested_loops(lines))
    issues.extend(_detect_repeated_queries(lines))
    issues.extend(_detect_large_file_reads(lines))
    issues.extend(_detect_unbounded_comprehensions(lines))

    return issues


def _detect_nested_loops(lines: List[str]) -> List[Dict[str, Any]]:
    issues = []
    added_lines = [(i, line) for i, line in enumerate(lines) if line.startswith("+") and not line.startswith("+++")]

    loop_start_idx = None
    for i, line in added_lines:
        stripped = line[1:].strip()
        if re.match(r'(for|while)\s', stripped):
            if loop_start_idx is not None:
                issues.append({
                    "severity": "medium",
                    "file": _get_file_at_line(lines, i),
                    "line": i + 1,
                    "message": "Nested loop detected — potential O(n²) complexity",
                    "category": "performance",
                    "code_snippet": line.strip()[:120],
                })
            else:
                loop_start_idx = i
        if stripped == "" or stripped.startswith("}") or stripped.startswith(")"):
            loop_start_idx = None

    return issues


def _detect_repeated_queries(lines: List[str]) -> List[Dict[str, Any]]:
    issues = []
    query_func_patterns = [
        r'\.execute\s*\(',
        r'\.query\s*\(',
        r'\.all\s*\(',
        r'\.objects\.',
        r'\.get\s*\(',
        r'\.filter\s*\(',
    ]

    for i, line in enumerate(lines):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        content = line[1:]
        for loop_re in [r'^\+?\s*(for|while)\s', r'^\+?\s*\.forEach\s*\(']:
            has_loop_before = False
            for j in range(i - 1, max(i - 5, 0), -1):
                if re.search(loop_re, lines[j]):
                    has_loop_before = True
                    break
            if has_loop_before:
                for qp in query_func_patterns:
                    if re.search(qp, content):
                        issues.append({
                            "severity": "high",
                            "file": _get_file_at_line(lines, i),
                            "line": i + 1,
                            "message": "Database query inside loop — potential N+1 query issue",
                            "category": "performance",
                            "code_snippet": line.strip()[:120],
                        })
                        break

    return issues


def _detect_large_file_reads(lines: List[str]) -> List[Dict[str, Any]]:
    issues = []
    for i, line in enumerate(lines):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        content = line[1:]
        if re.search(r'\.read\s*\(\s*\)', content) or re.search(r'open\s*\(', content):
            for j in range(i - 3, i + 3):
                if j >= 0 and j < len(lines):
                    if "rb" not in lines[j] and "chunk" not in lines[j]:
                        continue
            if "rb" not in content and ("utf" not in content.lower() and "encoding" not in content.lower()):
                pass
            issues.append({
                "severity": "medium",
                "file": _get_file_at_line(lines, i),
                "line": i + 1,
                "message": "File read without chunking — may cause memory issues with large files",
                "category": "performance",
                "code_snippet": line.strip()[:120],
            })

    return issues


def _detect_unbounded_comprehensions(lines: List[str]) -> List[Dict[str, Any]]:
    issues = []
    for i, line in enumerate(lines):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        content = line[1:]
        if re.search(r'\[.*for.*in.*\]', content):
            if "limit" not in content.lower() and "[:10]" not in content and "[:10" not in content:
                if any(kw in content.lower() for kw in ["all(", "objects", "query"]):
                    issues.append({
                        "severity": "medium",
                        "file": _get_file_at_line(lines, i),
                        "line": i + 1,
                        "message": "List comprehension without limit — may load all records into memory",
                        "category": "performance",
                        "code_snippet": line.strip()[:120],
                    })

    return issues


def _get_file_at_line(lines: List[str], idx: int) -> str:
    for i in range(idx, -1, -1):
        m = re.search(r'^\+\+\+\s+b/(.+)$', lines[i])
        if m:
            return m.group(1)
        m = re.search(r'^---\s+a/(.+)$', lines[i])
        if m:
            return m.group(1)
    return "unknown"
