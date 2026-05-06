import re
from typing import List, Dict, Any


def analyze_style(diff_text: str) -> List[Dict[str, Any]]:
    issues = []
    lines = diff_text.split("\n")
    current_file = "unknown"

    added_lines_in_file = {}
    current_file_start = 0
    for i, line in enumerate(lines):
        m = re.search(r'^\+\+\+\s+b/(.+)$', line)
        if m:
            current_file = m.group(1)
            current_file_start = i
            added_lines_in_file[current_file] = 0
        if line.startswith("+") and not line.startswith("+++"):
            added_lines_in_file[current_file] = added_lines_in_file.get(current_file, 0) + 1

    for line_idx, line in enumerate(lines):
        if not line.startswith("+"):
            continue
        if line.startswith("+++"):
            continue
        content = line[1:]

        if len(content) > 120:
            issues.append({
                "severity": "low",
                "file": current_file,
                "line": line_idx + 1,
                "message": f"Line exceeds 120 characters ({len(content)} chars)",
                "category": "style",
                "code_snippet": content.strip()[:120],
            })

    for file_name, count in added_lines_in_file.items():
        if count > 50 and file_name != "unknown":
            issues.append({
                "severity": "medium",
                "file": file_name,
                "line": 0,
                "message": f"File has {count} added lines — consider splitting",
                "category": "style",
            })

    for line_idx, line in enumerate(lines):
        if not line.startswith("+"):
            continue
        if line.startswith("+++"):
            continue

        if re.search(r'(?i)TODO|FIXME|HACK', line):
            issues.append({
                "severity": "low",
                "file": current_file,
                "line": line_idx + 1,
                "message": f"TODO/FIXME/HACK comment found",
                "category": "style",
                "code_snippet": line.strip()[:120],
            })

    indent_errors = _check_indentation(diff_text)
    for err in indent_errors:
        issues.append({
            "severity": "low",
            "file": err["file"],
            "line": err["line"],
            "message": err["message"],
            "category": "style",
        })

    for line_idx, line in enumerate(lines):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        if _is_python(lines) and _is_function_def(line):
            if "->" not in line:
                issues.append({
                    "severity": "low",
                    "file": current_file,
                    "line": line_idx + 1,
                    "message": "Function missing return type hint",
                    "category": "style",
                    "code_snippet": line.strip()[:120],
                })

    return issues


def _check_indentation(diff_text: str) -> List[Dict[str, Any]]:
    errors = []
    lines = diff_text.split("\n")
    file_indent_style = {}

    for line_idx, line in enumerate(lines):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        content = line[1:]
        if not content.strip():
            continue

        file_name = "unknown"
        for i in range(line_idx, -1, -1):
            m = re.search(r'^\+\+\+\s+b/(.+)$', lines[i])
            if m:
                file_name = m.group(1)
                break

        leading = len(content) - len(content.lstrip())

        if leading > 0:
            tabs = content[:leading].count("\t")
            spaces = content[:leading].count(" ")
            if file_name not in file_indent_style:
                if tabs > spaces:
                    file_indent_style[file_name] = "tabs"
                elif spaces > tabs:
                    file_indent_style[file_name] = "spaces"

            current_style = file_indent_style.get(file_name)
            if current_style == "tabs" and spaces > tabs:
                errors.append({
                    "file": file_name,
                    "line": line_idx + 1,
                    "message": "Inconsistent indentation: spaces used where tabs expected",
                })
            elif current_style == "spaces" and tabs > spaces:
                errors.append({
                    "file": file_name,
                    "line": line_idx + 1,
                    "message": "Inconsistent indentation: tabs used where spaces expected",
                })

    return errors


def _is_python(lines: List[str]) -> bool:
    for line in lines:
        m = re.search(r'^\+\+\+\s+b/(.+)$', line)
        if m and m.group(1).endswith(".py"):
            return True
    return False


def _is_function_def(line: str) -> bool:
    return bool(re.match(r'^\+.*def\s+\w+\s*\(', line))
