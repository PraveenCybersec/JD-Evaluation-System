"""Evaluation, candidate matching, ATS, comparison and AI-provider helpers."""
import json
import os
import re
from collections import Counter
from .jd_parser import extract_metadata, extract_sections, extract_skills, extract_ats_keywords, find_missing_fields


def _bullet_lines(items, fallback):
    return items if items else [fallback]


def rule_based_evaluation(jd_text):
    metadata = extract_metadata(jd_text)
    sections = extract_sections(jd_text)
    skills = extract_skills(jd_text)
    position = metadata.get("position") or "the advertised role"
    duties = sections["responsibilities"]
    requirements = sections["must_have"]
    five_lines = [
        f"The role is {position}.",
        "You would assess applications, APIs or infrastructure for security weaknesses where listed in the JD.",
        "You would validate findings and distinguish real issues from false positives.",
        "You would document risks and support remediation or retesting when required.",
        "The expected level and exact daily workload depend on the employer's project allocation and supervision.",
    ]
    confirmed = duties[:]
    inferred = [
        "Review assigned scope, test plans and authorization before assessment (reasonable workflow inference).",
        "Discuss findings with teammates or developers and prioritize remediation (likely, but not explicitly confirmed unless stated in the JD).",
    ]
    hidden = [
        {"expectation": "Can explain findings clearly and produce reproducible evidence", "basis": "Reporting / technical report responsibilities", "confidence": "High"},
        {"expectation": "Can use tools while applying manual judgement", "basis": "Manual and automated testing / named tools", "confidence": "High"},
        {"expectation": "Can learn unfamiliar systems and work within an assessment scope", "basis": "Role breadth and problem-solving language", "confidence": "Medium"},
    ]
    if any(x in jd_text.casefold() for x in ["ai tools", "llm", "ai-powered"]):
        hidden.append({"expectation": "Can use AI assistants critically, verify outputs and avoid treating generated findings as proof", "basis": "JD explicitly mentions AI tools / LLMs", "confidence": "High"})
    return {
        "metadata": metadata,
        "actual_role_five_lines": five_lines,
        "day_at_work": {"confirmed_from_jd": _bullet_lines(confirmed, "No explicit responsibility bullets were detected."), "probable_but_inferred": inferred},
        "responsibilities": duties,
        "must_have": requirements,
        "nice_to_have": sections["nice_to_have"],
        "company_expectations": requirements + sections["nice_to_have"],
        "hidden_expectations": hidden,
        "ideal_candidate": "A careful early-career security tester who understands web/network fundamentals, uses tools appropriately, validates issues manually and communicates findings clearly. This is an interpretation of the JD, not an employer-confirmed profile.",
        "technical_knowledge": {k: v for k, v in skills.items() if k != "Certifications"},
        "ats_keywords": extract_ats_keywords(jd_text),
        "missing_information": find_missing_fields(metadata),
        "analysis_mode": "Rule-based demo engine",
        "caveat": "Inferences are labelled. Extracted text is not independently verified and is not a substitute for recruiter clarification."
    }


def ai_evaluation(jd_text, model=None):
    """Use OpenAI only when configured; safely fall back to deterministic engine."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return rule_based_evaluation(jd_text)
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        prompt = "Analyze this job description. Return valid JSON with keys actual_role_five_lines (exactly 5 strings), day_at_work (confirmed_from_jd and probable_but_inferred arrays), responsibilities, must_have, nice_to_have, company_expectations, hidden_expectations (objects with expectation,basis,confidence), ideal_candidate, technical_knowledge, ats_keywords (Technical skills, Tools and technologies, Security concepts, Certifications, Experience-related keywords), missing_information, caveat. Never invent facts; label inferences and preserve unknown fields. JD:\n" + jd_text[:18000]
        response = client.chat.completions.create(
            model=model or os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            response_format={"type": "json_object"},
            messages=[{"role": "system", "content": "You are a cautious recruitment and technical-role analyst. Output only valid JSON."}, {"role": "user", "content": prompt}],
            temperature=0.2,
        )
        data = json.loads(response.choices[0].message.content)
        data["metadata"] = extract_metadata(jd_text)
        lines = data.get("actual_role_five_lines", [])
        if not isinstance(lines, list):
            lines = [str(lines)]
        fallback_lines = rule_based_evaluation(jd_text)["actual_role_five_lines"]
        data["actual_role_five_lines"] = (lines + fallback_lines)[:5]
        data["analysis_mode"] = "OpenAI-assisted analysis"
        return data
    except Exception as exc:
        result = rule_based_evaluation(jd_text)
        result["analysis_mode"] = "Rule-based fallback (AI provider unavailable)"
        result["ai_error"] = str(exc)[:300]
        return result


def candidate_match(jd_text, profile):
    skills = extract_skills(jd_text)
    required = set(skills["Tools and technologies"] + skills["Security concepts"])
    nice = set(skills["Certifications"])
    profile_text = " ".join([profile.get("education", ""), profile.get("experience", ""), " ".join(profile.get("skills", [])), " ".join(profile.get("projects", [])), " ".join(profile.get("certifications", []))]).casefold()
    matched, partial, missing = [], [], []
    for skill in sorted(required):
        if skill.casefold() in profile_text:
            matched.append(skill)
        elif any(token in profile_text for token in re.findall(r"[a-z0-9+#]+", skill.casefold()) if len(token) > 3):
            partial.append(skill)
        else:
            missing.append(skill)
    total = max(len(required), 1)
    score = round((len(matched) + 0.5 * len(partial)) / total * 100)
    if score >= 70:
        recommendation = "Strong Match"
    elif score >= 40:
        recommendation = "Moderate Match"
    else:
        recommendation = "Weak Match"
    return {"score": score, "recommendation": recommendation, "matched": matched, "partial": partial, "missing": missing, "certification_matches": sorted(c for c in nice if c.casefold() in profile_text), "eligibility_note": "Eligibility must be checked separately against education, experience, location and employer criteria. A skills score cannot guarantee eligibility or selection.", "competitiveness_note": "This score is a transparent keyword overlap heuristic, not a validated hiring probability. Verify each skill with project or work evidence."}


def compare_jds(jds):
    rows = []
    for label, text in jds:
        meta = extract_metadata(text)
        skills = extract_skills(text)
        rows.append({"Opportunity": label, "Position": meta.get("position") or "Not specified", "Company": meta.get("company") or "Not specified", "Location": meta.get("location") or "Not specified", "Work mode": meta.get("work_mode") or "Not specified", "Duration": meta.get("duration") or "Not specified", "Experience": meta.get("experience") or "Not specified", "Salary / stipend": meta.get("compensation") or "Not specified", "Technical exposure": ", ".join(skills["Security concepts"][:8]) or "Not detected", "Tools": ", ".join(skills["Tools and technologies"]) or "Not detected", "Missing details": ", ".join(find_missing_fields(meta)) or "None detected"})
    return rows
