import json
import os
import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv

from src.jd_parser import extract_metadata, extract_sections, extract_skills, extract_ats_keywords, find_missing_fields, build_evidence_table
from src.engine import ai_evaluation, candidate_match, compare_jds
from src.reporting import build_pdf_report, build_markdown_report
from src.sample_data import BLUEBRICKS_JD, ESecurify_JD, SAMPLE_CANDIDATE

load_dotenv()
st.set_page_config(page_title="JD Intelligence | Job Evaluation", page_icon="🎯", layout="wide", initial_sidebar_state="expanded")
st.markdown("""<style>
.block-container{max-width:1450px;padding-top:1.4rem;padding-bottom:3rem}
[data-testid="stSidebar"]{border-right:1px solid rgba(128,128,128,.2)}
.hero{padding:1.55rem 1.8rem;border-radius:18px;background:linear-gradient(120deg,#14233d,#1d4262 55%,#245b68);color:white;margin-bottom:1.2rem}
.hero h1{font-size:2rem;margin:0 0 .4rem}.hero p{color:#d9e8f2;margin:0}
div[data-testid="stMetric"]{border:1px solid rgba(128,128,128,.22);padding:12px;border-radius:12px}
</style>""", unsafe_allow_html=True)

DEFAULT_PROFILE = SAMPLE_CANDIDATE.copy()
for key, value in {"jd_text": "", "evaluation": None, "profile": DEFAULT_PROFILE, "match": None, "comparison": [], "last_jd": ""}.items():
    if key not in st.session_state:
        st.session_state[key] = value

PAGES = ["Overview", "Analyze a JD", "Candidate Profile", "Compare JDs", "Reports", "Competition Demo"]
with st.sidebar:
    st.markdown("## 🎯 JD Intelligence")
    st.caption("AI-Powered Job Description Evaluation")
    st.divider()
    page = st.radio("WORKSPACE", PAGES)
    st.divider()
    st.markdown("**SYSTEM STATUS**")
    st.success("Rule-based demo engine ready")
    if os.getenv("OPENAI_API_KEY"):
        st.info("AI provider key detected")
    else:
        st.info("Demo mode · no API key required")
    st.caption("Stages 1–8 integrated")

def hero():
    st.markdown('<div class="hero"><h1>Understand what companies actually want.</h1><p>Turn job descriptions into clear expectations, skill gaps and evidence-based career decisions.</p></div>', unsafe_allow_html=True)

def show_list(title, items):
    st.markdown(f"#### {title}")
    if items:
        for item in items:
            if isinstance(item, dict):
                st.markdown("- " + " · ".join(f"**{k}:** {v}" for k, v in item.items()))
            else:
                st.markdown(f"- {item}")
    else:
        st.caption("No items detected.")

def run_analysis(jd):
    if len(jd.strip()) < 40:
        st.error("Please enter a complete job description (at least 40 characters).")
        return
    with st.spinner("Analyzing the job description..."):
        st.session_state.evaluation = ai_evaluation(jd)
        st.session_state.last_jd = jd
        st.session_state.match = None

if page == "Overview":
    hero(); st.subheader("Workspace overview")
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Stages integrated","8 / 8"); c2.metric("Analysis modes","AI + Demo"); c3.metric("Report formats","PDF + Markdown"); c4.metric("Comparison","Multi-JD")
    st.progress(1.0, text="All eight roadmap stages included")
    st.markdown("### End-to-end workflow")
    st.markdown("1. Paste a JD → 2. Detect missing facts → 3. Evaluate the real role → 4. Match a candidate → 5. Extract ATS terms → 6. Compare opportunities → 7. Export a report → 8. Run the competition demo.")
    st.info("Without an API key, the application uses a deterministic demo engine. Add OPENAI_API_KEY to enable LLM-assisted interpretation. AI output is still subject to human review.")

elif page == "Analyze a JD":
    hero(); st.subheader("1–3 · JD intake and evaluation")
    a,b=st.columns(2)
    with a:
        if st.button("Load BlueBricks sample", use_container_width=True):
            st.session_state.jd_text=BLUEBRICKS_JD; st.session_state.evaluation=None; st.rerun()
    with b:
        if st.button("Load eSecurify sample", use_container_width=True):
            st.session_state.jd_text=ESecurify_JD; st.session_state.evaluation=None; st.rerun()
    jd=st.text_area("Complete job description", key="jd_text", height=300, placeholder="Paste the complete JD here...")
    if st.button("Analyze JD", type="primary", use_container_width=True): run_analysis(jd)
    ev=st.session_state.evaluation
    if ev and st.session_state.last_jd == jd:
        st.divider(); st.caption(f"Analysis mode: {ev.get('analysis_mode','AI-assisted')}")
        meta=ev.get("metadata", extract_metadata(jd)); missing=ev.get("missing_information",find_missing_fields(meta))
        cols=st.columns(4); cols[0].metric("Fields detected",f"{sum(bool(v) for v in meta.values())}/9"); cols[1].metric("Missing details",len(missing)); cols[2].metric("Responsibilities",len(ev.get("responsibilities",[]))); cols[3].metric("ATS categories",len(ev.get("ats_keywords",{})))
        st.markdown("### Extracted job details")
        st.dataframe(pd.DataFrame(build_evidence_table(meta)), use_container_width=True, hide_index=True)
        if missing: st.warning("Clarify with the recruiter: " + ", ".join(missing))
        else: st.success("All tracked metadata fields were detected. Review extracted values.")
        st.markdown("### Actual role — exactly five lines")
        for i,line in enumerate(ev.get("actual_role_five_lines",[])[:5],1): st.markdown(f"**{i}.** {line}")
        st.markdown("### A probable day at work")
        x,y=st.columns(2)
        with x: show_list("Confirmed in the JD",ev.get("day_at_work",{}).get("confirmed_from_jd",[]))
        with y: show_list("Probable / inferred activities",ev.get("day_at_work",{}).get("probable_but_inferred",[]))
        st.divider(); x,y=st.columns(2)
        with x:
            show_list("Responsibilities",ev.get("responsibilities",[])); show_list("Must-have skills",ev.get("must_have",[]))
        with y:
            show_list("Nice-to-have skills",ev.get("nice_to_have",[])); show_list("Company expectations",ev.get("company_expectations",[]))
        st.markdown("### ATS keyword extraction")
        ats = ev.get("ats_keywords", extract_ats_keywords(jd))
        ats_cols = st.columns(2)
        for idx, (category, terms) in enumerate(ats.items()):
            with ats_cols[idx % 2]:
                show_list(category, terms)
        st.markdown("### What the company actually wants")
        st.write(ev.get("ideal_candidate","Not enough evidence to infer an ideal profile."))
        show_list("Hidden expectations (with evidence and confidence)",ev.get("hidden_expectations",[]))
        show_list("Expected technical knowledge",[f"{k}: {', '.join(v)}" for k,v in ev.get("technical_knowledge",{}).items() if v])
        st.caption(ev.get("caveat","Inferences are not employer-confirmed facts."))
        if ev.get("ai_error"): st.warning("AI provider unavailable; deterministic analysis was used. " + ev["ai_error"])

elif page == "Candidate Profile":
    hero(); st.subheader("4 · Candidate profile matching")
    st.caption("Edit the sample profile. Only enter experience and skills you can substantiate.")
    p=st.session_state.profile
    uploaded_profile = st.file_uploader("Or upload a candidate profile (.json)", type=["json"], help="Use the candidate_profile_template.json format included in the project.")
    if uploaded_profile is not None:
        try:
            uploaded_data = json.loads(uploaded_profile.getvalue().decode("utf-8"))
            required_keys = {"education", "experience", "skills", "projects", "certifications"}
            if not required_keys.issubset(uploaded_data):
                st.error("Profile JSON must contain education, experience, skills, projects and certifications.")
            else:
                st.session_state.profile = {**DEFAULT_PROFILE, **uploaded_data}
                p = st.session_state.profile
                st.success("Candidate profile imported. Review the fields below and save changes.")
        except (UnicodeDecodeError, json.JSONDecodeError):
            st.error("The uploaded profile is not valid UTF-8 JSON.")
    with st.form("profile_form"):
        name=st.text_input("Candidate name",p.get("name","")); education=st.text_area("Education",p.get("education","")); experience=st.text_area("Experience",p.get("experience",""))
        skills=st.text_area("Technical skills (comma-separated)",", ".join(p.get("skills",[]))); projects=st.text_area("Projects (one per line)","\n".join(p.get("projects",[]))); certs=st.text_area("Certifications (comma-separated)",", ".join(p.get("certifications",[]))); notes=st.text_area("Additional evidence / limitations",p.get("notes",""))
        submitted=st.form_submit_button("Save candidate profile",type="primary")
    if submitted:
        st.session_state.profile={"name":name,"education":education,"experience":experience,"skills":[x.strip() for x in skills.split(",") if x.strip()],"projects":[x.strip() for x in projects.splitlines() if x.strip()],"certifications":[x.strip() for x in certs.split(",") if x.strip()],"notes":notes}; st.success("Candidate profile saved for this session.")
    jd_for_match=st.session_state.last_jd or st.session_state.jd_text
    if not jd_for_match:
        st.info("Analyze a JD first, then return here to compare the candidate profile.")
    elif st.button("Evaluate candidate against latest JD",type="primary"):
        st.session_state.match=candidate_match(jd_for_match,st.session_state.profile)
    m=st.session_state.match
    if m:
        st.divider(); c1,c2=st.columns(2); c1.metric("Skill overlap heuristic",f"{m['score']}%"); c2.metric("Recommendation",m["recommendation"])
        chart=pd.DataFrame({"Match type":["Strong","Partial","Missing"],"Skills":[len(m["matched"]),len(m["partial"]),len(m["missing"])]})
        st.plotly_chart(px.bar(chart,x="Match type",y="Skills",title="Candidate skill coverage",text="Skills"),use_container_width=True)
        a,b,c=st.columns(3)
        with a: show_list("Strong matches",m["matched"])
        with b: show_list("Partial matches",m["partial"])
        with c: show_list("Missing skills",m["missing"])
        st.warning(m["eligibility_note"]); st.caption(m["competitiveness_note"])
        if m["missing"]: st.markdown("**Preparation priorities:** " + "; ".join(m["missing"][:5]))

elif page == "Compare JDs":
    hero(); st.subheader("6 · Compare opportunities")
    st.caption("Add two or more job descriptions. Unspecified fields remain visible as Not specified.")
    if "compare_a" not in st.session_state: st.session_state.compare_a=BLUEBRICKS_JD
    if "compare_b" not in st.session_state: st.session_state.compare_b=ESecurify_JD
    ca,cb=st.columns(2)
    with ca: name_a=st.text_input("Opportunity A name", "BlueBricks Technologies"); text_a=st.text_area("Opportunity A JD",key="compare_a",height=260)
    with cb: name_b=st.text_input("Opportunity B name", "eSecurify Technologies LLP"); text_b=st.text_area("Opportunity B JD",key="compare_b",height=260)
    extra_count=st.number_input("Additional JDs",min_value=0,max_value=5,value=0)
    extras=[]
    for i in range(int(extra_count)):
        with st.expander(f"Additional opportunity {i+1}"):
            en=st.text_input(f"Name {i+1}",key=f"en{i}"); et=st.text_area(f"JD {i+1}",key=f"et{i}",height=180); extras.append((en or f"Opportunity {i+3}",et))
    if st.button("Compare opportunities",type="primary"):
        pairs=[(name_a,text_a),(name_b,text_b)]+extras
        pairs=[(n,t) for n,t in pairs if t.strip()]
        if len(pairs)<2: st.error("Enter at least two complete job descriptions.")
        else: st.session_state.comparison=compare_jds(pairs)
    if st.session_state.comparison:
        df=pd.DataFrame(st.session_state.comparison); st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download comparison CSV",df.to_csv(index=False).encode("utf-8-sig"),"jd_comparison.csv","text/csv")

elif page == "Reports":
    hero(); st.subheader("7 · Professional evaluation reports")
    ev=st.session_state.evaluation
    if not ev:
        st.info("Analyze a JD first. The report will use the latest evaluation.")
    else:
        st.markdown("Your report includes extracted details, five-line role explanation, responsibilities, must-have and nice-to-have skills, inferred expectations, missing information and candidate match when available.")
        pdf=build_pdf_report(ev,st.session_state.match)
        md=build_markdown_report(ev,st.session_state.match)
        a,b=st.columns(2)
        with a: st.download_button("Download PDF report",pdf,"JD_Intelligence_Report.pdf","application/pdf",type="primary",use_container_width=True)
        with b: st.download_button("Download Markdown report",md,"JD_Intelligence_Report.md","text/markdown",use_container_width=True)
        with st.expander("Preview report content"): st.markdown(md)

elif page == "Competition Demo":
    hero(); st.subheader("8 · Competition demonstration")
    st.markdown("### Recommended 4-minute judge walkthrough")
    st.markdown("1. Load BlueBricks Technologies JD.\n2. Show extracted role details and missing stipend/team information.\n3. Explain five-line role summary and distinguish confirmed duties from inferences.\n4. Open candidate matching and discuss evidence-backed skill gaps.\n5. Show ATS keyword groups and compare BlueBricks with eSecurify.\n6. Export the PDF report.")
    if st.button("Run BlueBricks end-to-end demo",type="primary"):
        st.session_state.jd_text=BLUEBRICKS_JD; st.session_state.evaluation=ai_evaluation(BLUEBRICKS_JD); st.session_state.last_jd=BLUEBRICKS_JD; st.session_state.match=candidate_match(BLUEBRICKS_JD,st.session_state.profile); st.success("Demo analysis and candidate match generated. Visit Analyze a JD, Candidate Profile, Compare JDs and Reports.")
    st.markdown("### Problem statement")
    st.write("Job descriptions often mix essential requirements, preferences and vague expectations. Applicants can misread the role, miss hidden requirements or apply without understanding skill gaps.")
    st.markdown("### Solution and innovation")
    st.write("JD Intelligence separates stated facts from inferred expectations, flags unknown employment details, maps candidate evidence to requirements, extracts ATS terms and compares opportunities in one workflow. The demo mode remains usable without an external AI key.")
    st.markdown("### Limitations to disclose to judges")
    st.write("Rule-based candidate matching is a transparent keyword heuristic, not a hiring prediction. LLM output can be wrong and must be checked. Salary, team and other missing details require recruiter confirmation. No resume is sent to an AI provider unless the user configures and chooses that workflow.")
