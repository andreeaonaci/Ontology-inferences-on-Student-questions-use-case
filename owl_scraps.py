import os
import re
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, XSD, OWL
from pdfminer.high_level import extract_text

# === Configuration ===
PDF_DIR = "pdfs"
OWL_DIR = "owl_output"
os.makedirs(OWL_DIR, exist_ok=True)

# === RDF Namespaces ===
EX = Namespace("urn:utcn-ontology#")

CLASSES = [
    "Course", "Professor", "Department", "Faculty", "Lecture", "Lab", "Project", "Exam", "Assessment", "Seminar"
]

OBJECT_PROPS = {
    "belongsTo": ("Course", "Department"),
    "partOf": ("Department", "Faculty"),
    "teaches": ("Professor", "Course"),
    "hasLecture": ("Course", "Lecture"),
    "hasLab": ("Course", "Lab"),
    "hasProject": ("Course", "Project"),
    "hasSeminar": ("Course", "Seminar"),
    "hasExam": ("Course", "Exam"),
    "hasPrerequisite": ("Course", "Course"),
}

DATA_PROPS = {
    "courseCode": ("Course", XSD.string),
    "courseName": ("Course", XSD.string),
    "credits": ("Course", XSD.integer),
    "professorEmail": ("Professor", XSD.string),
    "topic": ("Lecture", XSD.string),  # Also reused for Lab/Seminar/Project
}


def extract_text_from_pdf(pdf_path):
    return extract_text(pdf_path)


def parse_course_text(text):
    data = {
        "subject_code": "",
        "course_name": "",
        "credits": "",
        "faculty": "",
        "department": "",
        "lecturers": [],
        "prerequisites": "",
        "assessment_type": "",
        "lectures": [],
        "labs": [],
        "seminars": [],
        "projects": []
    }

    lines = text.splitlines()
    for i, line in enumerate(lines):
        line = line.strip()

        if line.startswith("1.8 Subject code") and not data["subject_code"]:
            data["subject_code"] = line.split("Subject code")[-1].strip(" .:")
        elif line.startswith("2.1 Subject name") and not data["course_name"]:
            data["course_name"] = line.split("Subject name")[-1].strip(" .:")

        # Fallback with broader regex match for subject code
        if not data["subject_code"]:
            match = re.search(r"(?:Subject code|Code)[:.]?\s*(\d{1,4})\.?", line, re.IGNORECASE)
            if match:
                data["subject_code"] = match.group(1).strip()

        # Final fallback: match lone 2-4 digit numbers that appear alone in a line
        if not data["subject_code"]:
            if re.fullmatch(r"\d{2,4}\.?", line):
                data["subject_code"] = line.strip(" .:")

        if not data["course_name"]:
            match = re.search(r"Subject name[:.]?\s*(.*)", line)
            if match:
                data["course_name"] = match.group(1).strip()

        if not data["course_name"]:
            if line and line[0].isupper() and " " in line and len(line.split()) >= 2:
                if "course" not in line.lower() and "faculty" not in line.lower():
                    data["course_name"] = line.strip()

        if "Number of credit" in line and not data["credits"]:
            match = re.search(r"(\d+)$", line)
            if match:
                data["credits"] = match.group(1)
        elif "Faculty" in line and not data["faculty"]:
            data["faculty"] = line.split("Faculty")[-1].strip(" .:")
        elif "Department" in line and not data["department"]:
            data["department"] = line.split("Department")[-1].strip(" .:")
        elif "@" in line and ("Lecturer" in line or "Teachers" in line or "Applications" in line):
            email = re.search(r"\S+@\S+", line)
            if email:
                data["lecturers"].append({"line": line, "email": email.group()})
        elif "Type of assessment" in line or "Type of examination" in line:
            if "E" in line:
                data["assessment_type"] = "E"
        elif "Prerequisite" in line and not data["prerequisites"]:
            data["prerequisites"] = line.split("Prerequisite")[-1].strip(" .:")

        if re.match(r"^L\d+\.\s", line):
            data["labs"].append(line)
        elif re.match(r"^S\d+\.\s", line):
            data["seminars"].append(line)
        elif re.match(r"^P\d+\.\s", line):
            data["projects"].append(line)
        elif re.match(r"^Lecture.*", line) or re.match(r"^[A-Z][a-z]+\s*\(syllabus\)", line):
            j = i + 1
            while j < len(lines) and lines[j].strip():
                data["lectures"].append(lines[j].strip())
                j += 1

    return data

import os
import re
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, XSD, OWL
from pdfminer.high_level import extract_text

# === Configuration ===
PDF_DIR = "pdfs"
OWL_DIR = "owl_output"
os.makedirs(OWL_DIR, exist_ok=True)

# === RDF Namespaces ===
EX = Namespace("urn:utcn-ontology#")

CLASSES = [
    "Course", "Professor", "Department", "Faculty", "Lecture", "Lab", "Project", "Exam", "Assessment"
]

OBJECT_PROPS = {
    "belongsTo": ("Course", "Department"),
    "partOf": ("Department", "Faculty"),
    "teaches": ("Professor", "Course"),
    "hasLecture": ("Course", "Lecture"),
    "hasLab": ("Course", "Lab"),
    "hasExam": ("Course", "Exam"),
    "hasPrerequisite": ("Course", "Course"),
}

DATA_PROPS = {
    "courseCode": ("Course", XSD.string),
    "courseName": ("Course", XSD.string),
    "credits": ("Course", XSD.integer),
    "professorEmail": ("Professor", XSD.string),
    "topic": ("Lecture", XSD.string),
}

def generate_ontology_from_json(data, all_data, output_path):
    g = Graph()
    g.bind("ex", EX)
    g.bind("owl", OWL)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    ontology_uri = URIRef("")
    g.add((ontology_uri, RDF.type, OWL.Ontology))

    for cls in CLASSES:
        g.add((EX[cls], RDF.type, OWL.Class))
        g.add((EX[cls], RDFS.label, Literal(cls)))

    for prop, (domain, range_) in OBJECT_PROPS.items():
        g.add((EX[prop], RDF.type, OWL.ObjectProperty))
        g.add((EX[prop], RDFS.domain, EX[domain]))
        g.add((EX[prop], RDFS.range, EX[range_]))

    for prop, (domain, dtype) in DATA_PROPS.items():
        g.add((EX[prop], RDF.type, OWL.DatatypeProperty))
        g.add((EX[prop], RDFS.domain, EX[domain]))
        g.add((EX[prop], RDFS.range, dtype))

    course_id = data["course_name"].replace(" ", "_") + "_" + data["subject_code"]
    course_uri = EX[course_id]
    g.add((course_uri, RDF.type, EX.Course))
    g.add((course_uri, RDFS.label, Literal(data["course_name"])))
    g.add((course_uri, EX.courseCode, Literal(data["subject_code"], datatype=XSD.string)))
    g.add((course_uri, EX.courseName, Literal(data["course_name"], datatype=XSD.string)))
    if data.get("credits", "").isdigit():
        g.add((course_uri, EX.credits, Literal(int(data["credits"]), datatype=XSD.integer)))

    if data.get("department"):
        dept_uri = EX[data["department"].replace(" ", "_")]
        g.add((dept_uri, RDF.type, EX.Department))
        g.add((dept_uri, RDFS.label, Literal(data["department"])))
        g.add((course_uri, EX.belongsTo, dept_uri))

    if data.get("faculty"):
        faculty_uri = EX[data["faculty"].replace(" ", "_")]
        g.add((faculty_uri, RDF.type, EX.Faculty))
        g.add((faculty_uri, RDFS.label, Literal(data["faculty"])))
        if data.get("department"):
            g.add((dept_uri, EX.partOf, faculty_uri))

    for prof in data.get("lecturers", []):
        email = prof.get("email", "")
        name = prof.get("line", "").split("-")[0].strip().replace(" ", "_")
        if name:
            prof_uri = EX[name]
            g.add((prof_uri, RDF.type, EX.Professor))
            g.add((prof_uri, RDFS.label, Literal(name.replace("_", " "))))
            g.add((prof_uri, EX.professorEmail, Literal(email, datatype=XSD.string)))
            g.add((prof_uri, EX.teaches, course_uri))

    prereq = data.get("prerequisites", "")
    for key, other in all_data.items():
        if other.get("course_name") and other["course_name"].lower() in prereq.lower():
            prereq_uri = EX[other["course_name"].replace(" ", "_") + "_" + other["subject_code"]]
            g.add((prereq_uri, RDF.type, EX.Course))
            g.add((course_uri, EX.hasPrerequisite, prereq_uri))

    if "E" in data.get("assessment_type", ""):
        exam_id = f"Exam_{data['subject_code']}".replace(" ", "_")
        exam_uri = EX[exam_id]
        g.add((exam_uri, RDF.type, EX.Exam))
        g.add((exam_uri, RDF.type, EX.Assessment))
        g.add((exam_uri, RDFS.label, Literal("Exam")))
        g.add((course_uri, EX.hasExam, exam_uri))

    for i, topic in enumerate(data.get("lectures", [])):
        topic = topic.strip()
        if topic:
            lec_uri = EX[f"Lecture_{data['subject_code']}_{i+1}"]
            g.add((lec_uri, RDF.type, EX.Lecture))
            g.add((lec_uri, RDFS.label, Literal(f"Lecture {i+1}")))
            g.add((lec_uri, EX.topic, Literal(topic, datatype=XSD.string)))
            g.add((course_uri, EX.hasLecture, lec_uri))

    for i, topic in enumerate(data.get("labs", [])):
        topic = topic.strip()
        if topic and not topic.lower().startswith("project"):
            lab_uri = EX[f"Lab_{data['subject_code']}_{i+1}"]
            g.add((lab_uri, RDF.type, EX.Lab))
            g.add((lab_uri, RDFS.label, Literal(f"Lab {i+1}")))
            g.add((lab_uri, EX.topic, Literal(topic, datatype=XSD.string)))
            g.add((course_uri, EX.hasLab, lab_uri))

    g.serialize(destination=output_path, format="xml")
    print(f"✅ OWL ontology saved to {output_path}")
# === Main Processing ===
pdfs = [os.path.join(PDF_DIR, f) for f in os.listdir(PDF_DIR) if f.endswith(".pdf")]
all_course_data = {}

for pdf_path in pdfs:
    try:
        text = extract_text_from_pdf(pdf_path)
        data = parse_course_text(text)
        filename_key = os.path.splitext(os.path.basename(pdf_path))[0]
        course_key = data["subject_code"] or data["course_name"] or filename_key

        if not data["course_name"]:
            print(f"⚠️ Warning: missing course name in {filename_key}")
        if not data["subject_code"]:
            print(f"⚠️ Warning: missing subject code in {filename_key}")

        all_course_data[course_key] = data
    except Exception as e:
        print(f"❌ Failed to process {os.path.basename(pdf_path)}: {e}")

for course_key, course_data in all_course_data.items():
    try:
        owl_path = os.path.join(OWL_DIR, f"{course_key.replace(' ', '_')}.owl")
        generate_ontology_from_json(course_data, all_course_data, owl_path)
        print(f"✅ OWL created for {course_key}")
    except Exception as e:
        print(f"❌ Failed to create OWL for {course_key}: {e}")
