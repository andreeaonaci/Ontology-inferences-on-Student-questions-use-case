import os
import json
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, XSD, OWL

def json_to_owl(json_path, output_folder):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    EX = Namespace("urn:utcn-ontology#")
    g = Graph()
    g.bind("ex", EX)
    g.bind("owl", OWL)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    ontology_uri = URIRef("")
    g.add((ontology_uri, RDF.type, OWL.Ontology))

    classes = ["Course", "Professor", "Department", "Faculty", "Lecture", "Lab", "Project", "Exam", "Assessment"]
    for cls in classes:
        g.add((EX[cls], RDF.type, OWL.Class))
        g.add((EX[cls], RDFS.label, Literal(cls)))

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

    data_props = {
        "courseCode": ("Course", XSD.string),
        "courseName": ("Course", XSD.string),
        "credits": ("Course", XSD.integer),
        "professorEmail": ("Professor", XSD.string),
        "topic": ("Lecture", XSD.string),  # Also used for Labs
    }
    for prop, (domain, dtype) in data_props.items():
        g.add((EX[prop], RDF.type, OWL.DatatypeProperty))
        g.add((EX[prop], RDFS.domain, EX[domain]))
        g.add((EX[prop], RDFS.range, dtype))

    course_name = data["course_name"].replace(" ", "_").replace("/", "_")
    course_uri = EX[course_name]
    g.add((course_uri, RDF.type, EX.Course))
    g.add((course_uri, EX.courseCode, Literal(data["subject_code"], datatype=XSD.string)))
    g.add((course_uri, EX.courseName, Literal(data["course_name"], datatype=XSD.string)))
    try:
        g.add((course_uri, EX.credits, Literal(int(data["credits"]), datatype=XSD.integer)))
    except ValueError:
        pass  # skip if credits is not an int

    dept_uri = EX[data["department"].replace(" ", "_")]
    faculty_uri = EX[data["faculty"].replace(" ", "_")]
    g.add((dept_uri, RDF.type, EX.Department))
    g.add((faculty_uri, RDF.type, EX.Faculty))
    g.add((course_uri, EX.belongsTo, dept_uri))
    g.add((dept_uri, EX.partOf, faculty_uri))

    for prof in data.get("lecturers", []):
        email = prof.get("email", "")
        name_raw = prof.get("line", "").split("-")[0].strip()
        if not name_raw:
            continue
        name_uri = EX[name_raw.replace(" ", "_")]
        g.add((name_uri, RDF.type, EX.Professor))
        g.add((name_uri, EX.professorEmail, Literal(email)))
        g.add((name_uri, EX.teaches, course_uri))

    prereq = data.get("prerequisites", "")
    if "Image Processing" in prereq:
        prereq_uri = EX["Image_Processing"]
        g.add((prereq_uri, RDF.type, EX.Course))
        g.add((course_uri, EX.hasPrerequisite, prereq_uri))

    exam_uri = EX["Exam"]
    g.add((exam_uri, RDF.type, EX.Exam))
    g.add((exam_uri, RDF.type, EX.Assessment))
    if "E" in data.get("assessment_type", ""):
        g.add((course_uri, EX.hasExam, exam_uri))

    for i, topic in enumerate(data.get("lectures_content", "").splitlines()):
        topic = topic.strip()
        if topic:
            lec_uri = EX[f"{course_name}_Lecture_{i+1}"]
            g.add((lec_uri, RDF.type, EX.Lecture))
            g.add((lec_uri, EX.topic, Literal(topic, datatype=XSD.string)))
            g.add((course_uri, EX.hasLecture, lec_uri))

    for i, topic in enumerate(data.get("applications_content", "").splitlines()):
        topic = topic.strip()
        if topic and not topic.startswith("Project"):
            lab_uri = EX[f"{course_name}_Lab_{i+1}"]
            g.add((lab_uri, RDF.type, EX.Lab))
            g.add((lab_uri, EX.topic, Literal(topic, datatype=XSD.string)))
            g.add((course_uri, EX.hasLab, lab_uri))

    os.makedirs(output_folder, exist_ok=True)
    owl_filename = f"ontology_{course_name}.owl"
    g.serialize(destination=os.path.join(output_folder, owl_filename), format="xml")
    print(f"✅ OWL saved: {owl_filename}")

def convert_all_jsons_to_owl(json_folder="output_jsons", owl_folder="output_owl"):
    for file in os.listdir(json_folder):
        if file.endswith(".json"):
            path = os.path.join(json_folder, file)
            json_to_owl(path, owl_folder)

if __name__ == "__main__":
    convert_all_jsons_to_owl()
