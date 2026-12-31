from src.sample_data import BLUEBRICKS_JD, ESecurify_JD, SAMPLE_CANDIDATE
from src.jd_parser import extract_metadata, extract_sections, extract_skills, find_missing_fields, extract_ats_keywords
from src.engine import rule_based_evaluation, candidate_match, compare_jds
from src.reporting import build_pdf_report, build_markdown_report


def test_bluebricks_metadata_and_unknowns():
    m = extract_metadata(BLUEBRICKS_JD)
    assert m["company"] == "BlueBricks Technologies"
    assert m["position"] == "Penetration Testing Intern"
    assert m["location"] == "Pune"
    assert m["duration"] == "3 months"
    assert m["compensation"] is None
    assert "Salary / stipend" in find_missing_fields(m)


def test_sections_and_skills():
    sections = extract_sections(BLUEBRICKS_JD)
    assert len(sections["responsibilities"]) >= 5
    skills = extract_skills(BLUEBRICKS_JD)
    assert "Nmap" in skills["Tools and technologies"]
    assert "SQL injection" in skills["Security concepts"]
    assert extract_ats_keywords(BLUEBRICKS_JD)["Certifications"]


def test_five_line_role_and_evaluation():
    result = rule_based_evaluation(BLUEBRICKS_JD)
    assert len(result["actual_role_five_lines"]) == 5
    assert result["day_at_work"]["probable_but_inferred"]


def test_candidate_match_returns_three_buckets():
    result = candidate_match(BLUEBRICKS_JD, SAMPLE_CANDIDATE)
    assert result["recommendation"] in {"Strong Match", "Moderate Match", "Weak Match"}
    assert isinstance(result["matched"], list)
    assert isinstance(result["missing"], list)


def test_comparison_keeps_unknown_salary():
    rows = compare_jds([("BlueBricks", BLUEBRICKS_JD), ("eSecurify", ESecurify_JD)])
    assert len(rows) == 2
    assert rows[0]["Salary / stipend"] == "Not specified"


def test_reports_generate():
    ev = rule_based_evaluation(BLUEBRICKS_JD)
    pdf = build_pdf_report(ev)
    md = build_markdown_report(ev)
    assert pdf.startswith(b"%PDF")
    assert "JD Intelligence" in md
