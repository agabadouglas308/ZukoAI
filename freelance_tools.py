from groq import Groq
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import sqlite3
from datetime import datetime
from config import GROQ_API_KEY

groq_client = Groq(api_key=GROQ_API_KEY)

MY_DETAILS = {
    "name"    : "Douglas",
    "title"   : "Software Developer",
    "email"   : "youremail@gmail.com",
    "phone"   : "+25641440250",
    "location": "kampala, Uganda",
    "github"  : "github.com/agabadouglas308"
}

def setup_database():
    conn   = sqlite3.connect("freelance.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proposals (
            id          INTEGER PRIMARY KEY,
            client      TEXT,
            project     TEXT,
            amount      REAL,
            date_created TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id           INTEGER PRIMARY KEY,
            invoice_no   TEXT,
            client       TEXT,
            project      TEXT,
            amount       REAL,
            status       TEXT DEFAULT 'unpaid',
            date_created TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

def ask_ai(prompt):
    try:
        response = groq_client.chat.completions.create(
            model="openai/gpt-oss-120b",
            max_tokens=1024,
            timeout=30,
            messages=[
                {
                    "role": "system",
                    "content": f"""You are Zuko helping
                    Douglas write professional freelance
                    proposals and manage his freelance work.
                    Douglas is a software developer from
                    Tororo Uganda.
                    Details: {MY_DETAILS}"""
                },
                {"role": "user", "content": prompt}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI unavailable: {e}"

def write_proposal(
    client_name,
    project_description,
    timeline,
    budget
):
    proposal_text = ask_ai(f"""
    Write a professional freelance project proposal.

    CLIENT: {client_name}
    PROJECT: {project_description}
    TIMELINE: {timeline}
    BUDGET: UGX {budget}
    MY DETAILS: {MY_DETAILS}

    Include:
    1. Executive Summary
    2. Project Understanding
    3. Proposed Solution
    4. Timeline Breakdown
    5. Investment (pricing)
    6. Why Choose Douglas
    7. Next Steps

    Professional tone.
    Under 500 words.
    No quotes around it.
    """)

    # Save to database
    conn   = sqlite3.connect("freelance.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO proposals
        (client, project, amount, date_created)
        VALUES (?, ?, ?, ?)
    """, (
        client_name, project_description,
        float(budget.replace(",", "") if isinstance(budget, str) else budget),
        datetime.now().strftime("%Y-%m-%d")
    ))
    conn.commit()
    conn.close()

    return proposal_text

def generate_invoice(
    client_name,
    project_description,
    items,
    total_amount
):
    invoice_no = f"INV-{datetime.now().strftime('%Y%m%d-%H%M')}"

    doc = Document()

    for section in doc.sections:
        section.top_margin    = Pt(36)
        section.bottom_margin = Pt(36)
        section.left_margin   = Pt(54)
        section.right_margin  = Pt(54)

    # Header
    header_para = doc.add_paragraph()
    header_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header_para.add_run("INVOICE")
    run.bold           = True
    run.font.size      = Pt(24)
    run.font.color.rgb = RGBColor(0x7c, 0x83, 0xfd)

    doc.add_paragraph()

    # Invoice details table
    from docx.oxml.ns import qn
    info_table = doc.add_table(rows=1, cols=2)
    info_table.style = "Table Grid"

    left  = info_table.rows[0].cells[0]
    right = info_table.rows[0].cells[1]

    left.text  = (
        f"FROM:\n{MY_DETAILS['name']}\n"
        f"{MY_DETAILS['title']}\n"
        f"{MY_DETAILS['email']}\n"
        f"{MY_DETAILS['phone']}\n"
        f"{MY_DETAILS['location']}"
    )
    right.text = (
        f"TO:\n{client_name}\n\n"
        f"Invoice #: {invoice_no}\n"
        f"Date: {datetime.now().strftime('%d %B %Y')}\n"
        f"Due: On Receipt"
    )

    doc.add_paragraph()

    # Project description
    doc.add_paragraph(f"Project: {project_description}")
    doc.add_paragraph()

    # Items table
    items_table = doc.add_table(rows=1, cols=3)
    items_table.style = "Table Grid"

    header_row = items_table.rows[0]
    header_row.cells[0].text = "Description"
    header_row.cells[1].text = "Qty"
    header_row.cells[2].text = "Amount (UGX)"

    for item in items:
        row            = items_table.add_row()
        row.cells[0].text = item.get("description", "")
        row.cells[1].text = str(item.get("qty", 1))
        row.cells[2].text = f"{item.get('amount', 0):,.0f}"

    doc.add_paragraph()

    # Total
    total_para = doc.add_paragraph()
    total_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    total_run  = total_para.add_run(
        f"TOTAL: UGX {total_amount:,.0f}"
    )
    total_run.bold      = True
    total_run.font.size = Pt(14)

    doc.add_paragraph()

    # Payment info
    payment = doc.add_paragraph()
    payment.add_run("PAYMENT DETAILS\n").bold = True
    payment.add_run(
        "MTN Mobile Money: +256XXXXXXXXX\n"
        "Airtel Money: +256XXXXXXXXX\n"
        "Name: Douglas"
    )

    # Save
    filename = f"Invoice_{invoice_no}_{client_name.replace(' ', '_')}.docx"
    doc.save(filename)

    # Save to database
    conn   = sqlite3.connect("freelance.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO invoices
        (invoice_no, client, project, amount, date_created)
        VALUES (?, ?, ?, ?, ?)
    """, (
        invoice_no, client_name,
        project_description, total_amount,
        datetime.now().strftime("%Y-%m-%d")
    ))
    conn.commit()
    conn.close()

    return filename, invoice_no

def get_proposals():
    conn   = sqlite3.connect("freelance.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM proposals ORDER BY date_created DESC"
    )
    proposals = cursor.fetchall()
    conn.close()
    return proposals

def get_invoices():
    conn   = sqlite3.connect("freelance.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM invoices ORDER BY date_created DESC"
    )
    invoices = cursor.fetchall()
    conn.close()
    return invoices

def mark_invoice_paid(invoice_id):
    conn   = sqlite3.connect("freelance.db")
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE invoices SET status='paid' WHERE id=?",
        (invoice_id,)
    )
    conn.commit()
    conn.close()

