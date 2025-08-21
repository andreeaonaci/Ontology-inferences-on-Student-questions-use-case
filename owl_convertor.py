from rdflib import Graph, Namespace, URIRef, Literal, RDF, RDFS, XSD, OWL
import json

# Load course data
with open("full_fisa_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# Namespaces
EX = Namespace("urn:utcn-ontology#")
g = Graph()
g.bind("ex", EX)
g.bind("owl", OWL)
g.bind("rdfs", RDFS)
g.bind("xsd", XSD)

# Declare ontology
ontology_uri = URIRef("")
g.add((ontology_uri, RDF.type, OWL.Ontology))

# Define Classes with OWL
classes = ["Course", "Professor", "Department", "Faculty", "Lecture", "Lab", "Project", "Exam", "Assessment"]
for cls in classes:
    g.add((EX[cls], RDF.type, OWL.Class))
    g.add((EX[cls], RDFS.label, Literal(cls)))

# Define Object Properties
object_props = {
    "belongsTo": ("Course", "Department"),
    "partOf": ("Department", "Faculty"),
    "teaches": ("Professor", "Course"),
    "hasLecture": ("Course", "Lecture"),
    "hasLab": ("Course", "Lab"),
    "hasExam": ("Course", "Exam"),
    "hasPrerequisite": ("Course", "Course"),
}

for prop, (domain, range_) in object_props.items():
    g.add((EX[prop], RDF.type, OWL.ObjectProperty))
    g.add((EX[prop], RDFS.domain, EX[domain]))
    g.add((EX[prop], RDFS.range, EX[range_]))

# Define Data Properties
data_props = {
    "courseCode": ("Course", XSD.string),
    "courseName": ("Course", XSD.string),
    "credits": ("Course", XSD.integer),
    "professorEmail": ("Professor", XSD.string),
    "topic": ("Lecture", XSD.string),  # Reused for Lab too
}

for prop, (domain, dtype) in data_props.items():
    g.add((EX[prop], RDF.type, OWL.DatatypeProperty))
    g.add((EX[prop], RDFS.domain, EX[domain]))
    g.add((EX[prop], RDFS.range, dtype))

# Create course individual
course_uri = EX[data["course_name"].replace(" ", "_")]
g.add((course_uri, RDF.type, EX.Course))
g.add((course_uri, EX.courseCode, Literal(data["subject_code"], datatype=XSD.string)))
g.add((course_uri, EX.courseName, Literal(data["course_name"], datatype=XSD.string)))
g.add((course_uri, EX.credits, Literal(int(data["credits"]), datatype=XSD.integer)))

# Department and Faculty individuals
dept_uri = EX[data["department"].replace(" ", "_")]
faculty_uri = EX[data["faculty"].replace(" ", "_")]
g.add((dept_uri, RDF.type, EX.Department))
g.add((faculty_uri, RDF.type, EX.Faculty))
g.add((course_uri, EX.belongsTo, dept_uri))
g.add((dept_uri, EX.partOf, faculty_uri))

# Add professors
for prof in data["lecturers"]:
    email = prof["email"]
    name_uri = prof["line"].split("-")[0].strip().replace(" ", "_")
    prof_uri = EX[name_uri]
    g.add((prof_uri, RDF.type, EX.Professor))
    g.add((prof_uri, EX.professorEmail, Literal(email)))
    g.add((prof_uri, EX.teaches, course_uri))

# Add prerequisites
prereq = data["prerequisites"]
if "Image Processing" in prereq:
    prereq_uri = EX["Image_Processing"]
    g.add((prereq_uri, RDF.type, EX.Course))
    g.add((course_uri, EX.hasPrerequisite, prereq_uri))

# Add exam (assessment)
exam_uri = EX["Exam"]
g.add((exam_uri, RDF.type, EX.Exam))
g.add((exam_uri, RDF.type, EX.Assessment))
if "E" in data["assessment_type"]:
    g.add((course_uri, EX.hasExam, exam_uri))

# Add lecture topics
lecture_lines = data["lectures_content"].splitlines()
for i, topic in enumerate(lecture_lines):
    topic = topic.strip()
    if topic:
        lec_uri = EX[f"Lecture_{i+1}"]
        g.add((lec_uri, RDF.type, EX.Lecture))
        g.add((lec_uri, EX.topic, Literal(topic, datatype=XSD.string)))
        g.add((course_uri, EX.hasLecture, lec_uri))

# Add lab topics
lab_lines = data["applications_content"].splitlines()
for i, topic in enumerate(lab_lines):
    topic = topic.strip()
    if topic and not topic.startswith("Project"):
        lab_uri = EX[f"Lab_{i+1}"]
        g.add((lab_uri, RDF.type, EX.Lab))
        g.add((lab_uri, EX.topic, Literal(topic, datatype=XSD.string)))
        g.add((course_uri, EX.hasLab, lab_uri))

# Save to Turtle
g.serialize(destination="course_ontology.owl", format="xml")
print("✅ OWL ontology saved to course_ontology.owl")
