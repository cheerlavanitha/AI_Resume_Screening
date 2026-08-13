"""
Generates sample resume fixtures (PDF + DOCX) used by the test suite
and for manual end-to-end testing. Run: python tests/generate_fixtures.py
"""

import os

from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")
os.makedirs(FIXTURES_DIR, exist_ok=True)

CANDIDATES = [
    {
        "file": "resume_priya_sharma.pdf",
        "type": "pdf",
        "lines": [
            "Priya Sharma",
            "priya.sharma@email.com",
            "9876543210",
            "Location: Hyderabad, India",
            "",
            "Education:",
            "MCA - Osmania University - 2023",
            "",
            "Technical Skills:",
            "Python, SQL, Machine Learning, Flask, scikit-learn, pandas, numpy, Git, Docker",
            "",
            "Soft Skills:",
            "Communication, Teamwork, Problem Solving",
            "",
            "Experience:",
            "2 years experience as Python Developer",
            "ABC Technologies Pvt Ltd - Python Developer",
            "",
            "Projects:",
            "Built a machine learning based resume screening prototype",
            "Developed a Flask REST API for inventory management",
            "",
            "Certifications:",
            "AWS Certified Cloud Practitioner",
        ],
    },
    {
        "file": "resume_ravi_kumar.docx",
        "type": "docx",
        "lines": [
            "Ravi Kumar",
            "ravi.kumar@email.com",
            "9123456789",
            "Location: Bengaluru, India",
            "",
            "Education:",
            "B.Tech - JNTU - 2024",
            "",
            "Technical Skills:",
            "Java, HTML, CSS, JavaScript, React, MySQL",
            "",
            "Experience:",
            "Experience information not explicitly listed in this sample resume.",
            "",
            "Projects:",
            "College project: student management portal using Java and MySQL",
            "",
            "Certifications:",
            "Not listed",
        ],
    },
    {
        "file": "resume_ananya_rao.pdf",
        "type": "pdf",
        "lines": [
            "Ananya Rao",
            "ananya.rao@email.com",
            "9988776655",
            "Location: Chennai, India",
            "",
            "Education:",
            "M.Tech - Anna University - 2022",
            "",
            "Technical Skills:",
            "Python, SQL, Machine Learning, Deep Learning, TensorFlow, Keras, AWS, Docker, Power BI",
            "",
            "Soft Skills:",
            "Leadership, Analytical Skills, Communication",
            "",
            "Experience:",
            "3 years experience as Data Scientist",
            "XYZ Solutions Pvt Ltd - Data Scientist",
            "",
            "Projects:",
            "Built and deployed a deep learning image classification model",
            "Created Power BI dashboards for sales analytics",
            "",
            "Certifications:",
            "Microsoft Certified Azure Data Scientist Associate",
        ],
    },
    {
        "file": "resume_no_skills.docx",
        "type": "docx",
        "lines": [
            "Kiran Patel",
            "kiran.patel@email.com",
            "",
            "Education:",
            "BSc - Gujarat University - 2021",
            "",
            "Experience:",
            "Worked in retail sales for 1 year",
        ],
    },
]


def make_pdf(path, lines):
    c = canvas.Canvas(path, pagesize=letter)
    width, height = letter
    y = height - 60
    c.setFont("Helvetica", 11)
    for line in lines:
        c.drawString(60, y, line)
        y -= 16
        if y < 60:
            c.showPage()
            c.setFont("Helvetica", 11)
            y = height - 60
    c.save()


def make_docx(path, lines):
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    doc.save(path)


def main():
    for candidate in CANDIDATES:
        path = os.path.join(FIXTURES_DIR, candidate["file"])
        if candidate["type"] == "pdf":
            make_pdf(path, candidate["lines"])
        else:
            make_docx(path, candidate["lines"])
        print("Created", path)

    # Also create a duplicate copy and an unsupported file type for tests.
    import shutil
    shutil.copy(
        os.path.join(FIXTURES_DIR, "resume_priya_sharma.pdf"),
        os.path.join(FIXTURES_DIR, "resume_priya_sharma_dup.pdf"),
    )
    with open(os.path.join(FIXTURES_DIR, "not_a_resume.txt"), "w") as fh:
        fh.write("This is not a supported resume file type.")

    # Empty / corrupt PDF for error-handling tests.
    with open(os.path.join(FIXTURES_DIR, "corrupt.pdf"), "wb") as fh:
        fh.write(b"%PDF-1.4 not a real pdf structure at all")


if __name__ == "__main__":
    main()
