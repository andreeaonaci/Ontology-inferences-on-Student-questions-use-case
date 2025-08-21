from rdflib import Graph, Namespace, URIRef, Literal, RDF, RDFS, XSD
import json

# Load course data
with open("full_fisa_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# Namespaces
EX = Namespace("http://utcn.ro/ontology#")
g = Graph()
g.bind("ex", EX)

# Define Classes
classes = ["Course", "Professor", "Department", "Faculty", "Lecture", "Lab", "Project", "Exam", "Assessment"]
for cls in classes:
    g.add((EX[cls], RDF.type, RDFS.Class))

# Create course individual
course_uri = EX[data["course_name"].replace(" ", "_")]
g.add((course_uri, RDF.type, EX.Course))
g.add((course_uri, EX.courseCode, Literal(data["subject_code"], datatype=XSD.string)))
g.add((course_uri, EX.courseName, Literal(data["course_name"], datatype=XSD.string)))
g.add((course_uri, EX.credits, Literal(int(data["credits"]), datatype=XSD.integer)))
g.add((course_uri, EX.belongsTo, EX[data["department"].replace(" ", "_")]))
g.add((EX[data["department"].replace(" ", "_")], RDF.type, EX.Department))
g.add((EX[data["faculty"].replace(" ", "_")], RDF.type, EX.Faculty))
g.add((EX[data["department"].replace(" ", "_")], EX.partOf, EX[data["faculty"].replace(" ", "_")]))  # department part of faculty

# Add professors
for prof in data["lecturers"]:
    email = prof["email"]
    name_uri = prof["line"].split("-")[0].strip().replace(" ", "_")
    prof_uri = EX[name_uri]
    g.add((prof_uri, RDF.type, EX.Professor))
    g.add((prof_uri, EX.professorEmail, Literal(email)))
    g.add((prof_uri, EX.teaches, course_uri))

# Add prerequisites if found
prereq = data["prerequisites"]
if "Image Processing" in prereq:
    prereq_uri = EX["Image_Processing"]
    g.add((prereq_uri, RDF.type, EX.Course))
    g.add((course_uri, EX.hasPrerequisite, prereq_uri))

# Add assessment type
g.add((EX["Exam"], RDF.type, EX.Assessment))
if "E" in data["assessment_type"]:
    g.add((course_uri, EX.hasExam, EX["Exam"]))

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
g.serialize(destination="course_ontology.ttl", format="turtle")
print("✅ Ontology saved to course_ontology.ttl")
