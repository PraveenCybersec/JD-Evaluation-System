"""Transparent rule-based JD extraction. Missing facts remain unknown."""
import re

FIELD_LABELS = {
    "company": "Company", "position": "Position", "location": "Location",
    "work_mode": "Work mode", "employment_type": "Employment type",
    "duration": "Duration", "experience": "Experience", "compensation": "Salary / stipend",
    "team": "Team / department",
}

PATTERNS = {
    "company": [r"(?im)^\s*(?:company|organization|employer)\s*:\s*(.+?)\s*$", r"(?i)\b([A-Z][A-Za-z0-9& .'-]{2,50}?)\s+is\s+(?:looking|hiring|seeking)\b"],
    "position": [r"(?im)^\s*(?:position|job title|role)\s*:\s*(.+?)\s*$", r"(?im)^\s*(?:we['’]re hiring|we are hiring|hiring)\s*[:\-]\s*(.+?)\s*$"],
    "location": [r"(?im)^\s*(?:job )?location\s*:\s*(.+?)\s*$"],
    "work_mode": [r"(?im)^\s*(?:work mode|work model|work arrangement)\s*:\s*(.+?)\s*$", r"(?i)\b(work from home|WFH|remote|hybrid|on-site|onsite)\b"],
    "employment_type": [r"(?im)^\s*(?:employment type|job type|employment)\s*:\s*(.+?)\s*$", r"(?i)\b(full-time|part-time|internship|contract)\b"],
    "duration": [r"(?im)^\s*(?:internship )?duration\s*:\s*(.+?)\s*$", r"(?i)\b(\d+\s*(?:weeks?|months?))\b"],
    "experience": [r"(?im)^\s*(?:experience|work experience|experience required)\s*:\s*(.+?)\s*$", r"(?i)\b(freshers?\s*/?\s*0\s*[-–]\s*\d+\s*years?)\b", r"(?i)\b(\d+\s*[-–]\s*\d+\s*years?(?: of experience)?)\b"],
    "compensation": [r"(?im)^\s*(?:salary(?:\s*/\s*stipend)?|stipend|compensation|ctc|pay)\s*:\s*(.+?)\s*$", r"(?i)\b(?:INR|₹)\s?[\d,]+(?:\s*[-–]\s*(?:INR|₹)?\s?[\d,]+)?(?:\s*(?:per month|/month|LPA|per annum))?"],
    "team": [r"(?im)^\s*(?:team|department|business unit|division)\s*:\s*(.+?)\s*$"],
}

SKILL_CATALOGUE = {
    "Tools and technologies": ["Burp Suite", "Nmap", "Nessus", "OpenVAS", "OWASP ZAP", "Python", "Bash", "Linux", "Windows", "Active Directory", "Wireshark", "Metasploit", "Qualys"],
    "Security concepts": ["OWASP Top 10", "SQL injection", "XSS", "SSRF", "CSRF", "IDOR", "REST APIs", "API security", "authentication", "access control", "IAM", "MFA", "network infrastructure", "network security", "web application security", "penetration testing", "vulnerability assessment", "vulnerability reporting", "retesting"],
    "Certifications": ["CEH", "Security+", "eJPT", "OSCP", "PNPT"],
    "Experience-related keywords": ["freshers", "0–1 year", "internship", "enterprise products", "real-world projects"],
}

SECTION_ALIASES = {
    "responsibilities": ["what you'll work on", "what you will work on", "responsibilities", "what you will do", "key responsibilities", "job responsibilities"],
    "must_have": ["what we're looking for", "what we are looking for", "requirements", "qualifications", "skills required", "required skills", "must have", "who you are"],
    "nice_to_have": ["additional advantage", "additional advantages", "preferred qualifications", "nice to have", "good to have", "bonus skills", "preferred skills"],
}


def _clean(value):
    value = re.sub(r"\s+", " ", value).strip(" \t\r\n:|,-.")
    if not value or value.casefold() in {"not specified", "not mentioned", "not provided", "unknown", "undisclosed", "n/a", "na"}:
        return None
    return value[:180]


def extract_metadata(text):
    if not isinstance(text, str):
        raise TypeError("Job description must be text")
    result = {}
    for field, patterns in PATTERNS.items():
        result[field] = None
        for pattern in patterns:
            match = re.search(pattern, text, re.I | re.M)
            if match:
                result[field] = _clean(match.group(1) if match.lastindex else match.group(0))
                if result[field]:
                    break
    if result["work_mode"]:
        mode = result["work_mode"].casefold()
        result["work_mode"] = {"wfh": "Work From Home", "work from home": "Work From Home", "on-site": "Onsite"}.get(mode, result["work_mode"])
    if not result["employment_type"] and re.search(r"\bintern\b", (result.get("position") or "") + " " + text[:300], re.I):
        result["employment_type"] = "Internship (inferred from wording)"
    return result


def find_missing_fields(metadata):
    required = ["compensation", "location", "work_mode", "duration", "experience", "team"]
    return [FIELD_LABELS[key] for key in required if not metadata.get(key)]


def extract_sections(text):
    output = {"responsibilities": [], "must_have": [], "nice_to_have": []}
    active = None
    for line in text.splitlines():
        heading = re.sub(r"^[\s#*_•\-]+|[\s:*_]+$", "", line).casefold().strip()
        found = next((key for key, aliases in SECTION_ALIASES.items() if heading in aliases), None)
        if found:
            active = found
            continue
        bullet = re.match(r"^\s*(?:[-*•▪🔹✅]|\d+[.)])\s*(.+?)\s*$", line)
        if bullet and active:
            item = bullet.group(1).strip()
            if item and item not in output[active]:
                output[active].append(item)
        elif line.strip() and (line.strip().endswith(":") or (line.strip() and not bullet and len(line) < 65 and not line.startswith(" "))):
            if not bullet:
                active = None
    return output


def extract_skills(text):
    low = text.casefold()
    return {category: [skill for skill in skills if re.search(r"(?<![a-z0-9])" + re.escape(skill.casefold()) + r"(?![a-z0-9])", low)] for category, skills in SKILL_CATALOGUE.items()}


def extract_ats_keywords(text):
    skills = extract_skills(text)
    return {"Technical skills": [x for x in skills["Security concepts"] if x in {"Python", "Bash", "REST APIs", "REST API", "API security", "web application security", "network security"}], "Tools and technologies": skills["Tools and technologies"], "Security concepts": skills["Security concepts"], "Certifications": skills["Certifications"], "Experience-related keywords": skills["Experience-related keywords"]}


def build_evidence_table(metadata):
    return [{"Field": label, "Detected value": metadata.get(field) or "Not specified / not detected", "Status": "Detected — review" if metadata.get(field) else "Clarification recommended", "Evidence": "JD text" if metadata.get(field) else "Unknown"} for field, label in FIELD_LABELS.items()]
