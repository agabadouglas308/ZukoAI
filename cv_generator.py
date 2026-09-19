from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from groq import Groq
import time

from config import GROQ_API_KEY
groq_client = Groq(api_key=GROQ_API_KEY)

MY_DETAILS = {
    "name"    : " Agaba Douglas",
    "location": "Kampala, Uganda",
    "email"   : "agabadouglas308@gmail.com",
    "phone"   : "+256730508948",
    "github"  : "github.com/agabadouglas308",
    "education": [
        {
            "institution": "Busitema University Nagongera",
            "course"     : "Higher Education Access Certificate",
            "year"       : "2025 — 2026"
        },
        {
            "institution": "Mbarara university of science and technology (Upcoming)",
            "course"     : "BSc Software Engineering",
            "year"       : "August 2026"
        }
    ],
    "projects": [
        {
            "name"       : "Zuko AI Agent",
            "description": "A live deployed personal AI agent "
                          "with email automation, Instagram "
                          "posting, job application writing "
                          "and a full desktop GUI.",
            "tech"       : "Python, Flask, Groq AI, Tkinter, "
                          "Gmail API, Render.com"
        },
        {
            "name"       : "Daven Interiors",
            "description": "A professional interior design "
                          "website. Fully responsive and "
                          "deployed on Vercel.",
            "tech"       : "React, Vite, CSS, Vercel"
        },
        {
            "name"       : "Library Management System",
            "description": "Book borrowing and fine management "
                          "system for Busitema University with "
                          "Mobile Money payment integration.",
            "tech"       : "HTML, CSS, JavaScript, Python, SQLite"
        }
    ],
    "skills": [
        "Python", "Flask", "HTML", "CSS",
        "JavaScript", "React", "Git",
        "GitHub", "REST APIs", "SQLite",
        "AI Integration", "Vercel", "Render"
    ]
}

def ask_ai(prompt, retries=3):
    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="openai/gpt-oss-120b",
                max_tokens=512,
                timeout=30,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")
            if attempt < retries - 1:
                time.sleep(5)
            else:
                raise Exception("AI request failed.")

def generate_summary(job_title, job_description):
    summary = ask_ai(f"""
    Write a 3 sentence professional CV summary
    for Douglas applying for: {job_title}
    Job requires: {job_description[:300]}
    Rules:
    - Sentence 1: who Douglas is
    - Sentence 2: most relevant skills
    - Sentence 3: what he brings to this role
    - Sound confident and professional
    - No quotes around it
    - No explanation before or after
    """)
    return summary.strip()

def add_section_heading(doc, text):
    heading = doc.add_paragraph()
    run = heading.add_run(text)
    run.bold           = True
    run.font.size      = Pt(11)
    run.font.color.rgb = RGBColor(0x1e, 0x88, 0xe5)
    line = doc.add_paragraph("─" * 60)
    line.runs[0].font.size             = Pt(8)
    line.paragraph_format.space_before = Pt(0)
    line.paragraph_format.space_after  = Pt(4)

def generate_cv(job_title, job_description, company_name):
    print(
        f"Generating CV for "
        f"{job_title} at {company_name}..."
    )

    doc = Document()

    for section in doc.sections:
        section.top_margin    = Pt(36)
        section.bottom_margin = Pt(36)
        section.left_margin   = Pt(54)
        section.right_margin  = Pt(54)

    # Name
    name_para = doc.add_paragraph()
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_run = name_para.add_run(
        MY_DETAILS["name"].upper()
    )
    name_run.bold           = True
    name_run.font.size      = Pt(20)
    name_run.font.color.rgb = RGBColor(0x1e, 0x88, 0xe5)

    # Contact
    contact = doc.add_paragraph()
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact.add_run(
        f"{MY_DETAILS['location']}  |  "
        f"{MY_DETAILS['email']}  |  "
        f"{MY_DETAILS['phone']}  |  "
        f"{MY_DETAILS['github']}"
    ).font.size = Pt(9)

    doc.add_paragraph()

    # Summary
    add_section_heading(doc, "PROFESSIONAL SUMMARY")
    summary = generate_summary(
        job_title, job_description
    )
    doc.add_paragraph(
        summary
    ).runs[0].font.size = Pt(10)
    doc.add_paragraph()

    # Skills
    add_section_heading(doc, "TECHNICAL SKILLS")
    skills_text = "  •  ".join(MY_DETAILS["skills"])
    doc.add_paragraph(
        skills_text
    ).runs[0].font.size = Pt(10)
    doc.add_paragraph()

    # Projects
    add_section_heading(doc, "PROJECTS")
    for project in MY_DETAILS["projects"]:
        proj_para = doc.add_paragraph()
        name_run = proj_para.add_run(
            project["name"] + " — "
        )
        name_run.bold      = True
        name_run.font.size = Pt(10)
        tech_run = proj_para.add_run(project["tech"])
        tech_run.italic    = True
        tech_run.font.size = Pt(10)
        desc = doc.add_paragraph(project["description"])
        desc.runs[0].font.size            = Pt(10)
        desc.paragraph_format.left_indent = Pt(12)
        doc.add_paragraph()

    # Education
    add_section_heading(doc, "EDUCATION")
    for edu in MY_DETAILS["education"]:
        edu_para = doc.add_paragraph()
        inst_run = edu_para.add_run(
            edu["institution"] + "\n"
        )
        inst_run.bold      = True
        inst_run.font.size = Pt(10)
        course_run = edu_para.add_run(
            f"{edu['course']}  |  {edu['year']}"
        )
        course_run.font.size = Pt(10)
        doc.add_paragraph()

    # Save
    safe_company = company_name.replace(" ", "_")
    filename = f"Douglas_CV_{safe_company}.docx"
    doc.save(filename)
    print(f"CV saved as: {filename}")
    return filename


if __name__ == "__main__":
    generate_cv(
        job_title="Junior Python Developer",
        job_description="Looking for a Python developer "
                       "with Flask and API experience.",
        company_name="Tech Company Uganda"
    )
    print("CV generated successfully.")

