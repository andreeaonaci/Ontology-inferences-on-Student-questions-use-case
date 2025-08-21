import fitz  # PyMuPDF
import re
import json
import os

def extract_all_text(pdf_path):
    """Extracts all text from the PDF file"""
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    return text

def section_split(text, start_marker, end_marker=None):
    """Splits text between two markers"""
    try:
        section = text.split(start_marker)[1]
        if end_marker:
            section = section.split(end_marker)[0]
        return section.strip()
    except IndexError:
        return ""

def extract_emails(text):
    """Extracts all email addresses and lines they appear in"""
    emails = re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
    matches = []
    for email in emails:
        line = next((line.strip() for line in text.splitlines() if email in line), "")
        matches.append({"email": email, "line": line})
    return matches

def extract_table_of_hours(section):
    """Extracts lab and lecture hours from the structured part"""
    lines = section.splitlines()
    result = {}
    for line in lines:
        if ':' in line:
            key, value = line.split(':', 1)
            result[key.strip()] = value.strip()
    return result

def extract_pdf_data(pdf_path):
    full_text = extract_all_text(pdf_path)
    data = {}

    data["file_name"] = os.path.basename(pdf_path)
    data["institution"] = section_split(full_text, "1.1 Institution", "1.2 Faculty")
    data["faculty"] = section_split(full_text, "1.2 Faculty", "1.3 Department")
    data["department"] = section_split(full_text, "1.3 Department", "1.4 Field")
    data["field_of_study"] = section_split(full_text, "1.4 Field of study", "1.5 Cycle")
    data["cycle"] = section_split(full_text, "1.5 Cycle of study", "1.6 Program")
    data["program"] = section_split(full_text, "1.6 Program of study / Qualification", "1.7 Form")
    data["form_of_education"] = section_split(full_text, "1.7 Form of education", "1.8 Subject")
    data["subject_code"] = section_split(full_text, "1.8 Subject code", "2. Data")

    data["course_name"] = section_split(full_text, "2.1 Subject name", "2.2")
    data["lecturers"] = extract_emails(section_split(full_text, "2.2 Course responsible", "2.4 Year"))
    data["year_of_study"] = section_split(full_text, "2.4 Year of study", "2.5 Semester")
    data["semester"] = section_split(full_text, "2.5 Semester", "2.6")
    data["assessment_type"] = section_split(full_text, "2.6 Type of assessment", "2.7")
    data["subject_category"] = section_split(full_text, "2.7 Subject category", "3. Estimated")

    data["hours"] = section_split(full_text, "3. Estimated total time", "4. Pre-requisites")
    data["parsed_hours"] = extract_table_of_hours(data["hours"])
    data["credits"] = section_split(full_text, "3.6 Number of credit points", "4.")

    data["prerequisites"] = section_split(full_text, "4. Pre-requisites", "5. Requirements")
    data["requirements"] = section_split(full_text, "5. Requirements", "6. Specific")
    data["specific_competences"] = section_split(full_text, "6. Specific competence", "6.2 Cross competences")
    data["cross_competences"] = section_split(full_text, "6.2 Cross competences", "7. Discipline")
    data["objectives"] = section_split(full_text, "7. Discipline objective", "8. Contents")
    data["lectures_content"] = section_split(full_text, "8.1 Lectures", "8.2 Applications")
    data["applications_content"] = section_split(full_text, "8.2 Applications", "9. Bridging")
    data["bibliography"] = re.findall(r"\d+\.\s[^\n]+", full_text)
    data["evaluation"] = section_split(full_text, "10. Evaluation", "Date of filling in")
    data["dates"] = section_split(full_text, "Date of filling in:", "Head of department")

    return data

if __name__ == "__main__":
    folder_path = "pdfs"
    all_data = []

    for filename in os.listdir(folder_path):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(folder_path, filename)
            print(f"🔍 Processing: {filename}")
            data = extract_pdf_data(pdf_path)
            all_data.append(data)

    with open("all_fise_data.json", "w", encoding="utf-8") as f:
        json.dump(all_data, f, indent=4, ensure_ascii=False)

    print("✅ All PDFs processed and saved to all_fise_data.json")
