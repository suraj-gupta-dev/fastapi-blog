import json



def convert_to_list_of_dict(data: dict[dict]) -> list[dict]:
    students = []
    for s_id, details in data.items():
        details["id"] = s_id
        students.append(details)
    return students

def load_data():
    with open("students.json", "r") as file:
        return json.load(file)


def load_data_by_course(*, course: str) -> dict:
    with open("students.json", "r") as file:
        data: dict = json.load(file)

    data = {
        sid: student
        for sid, student in data.items()
        if student["course"].lower()==course.lower()
    }
    return data

def sort_students(sort_by, students, order_by):
    reverse = order_by == "desc"
    student_list = [{"id": k, **v} for k, v in students.items()]
    sorted_students = sorted(student_list, key=lambda student: student[sort_by], reverse=reverse)
    return sorted_students


def save_student(student):
    students = load_data()
    with open("students.json", "w") as file:
        students[student.id] = student.model_dump(exclude={"id", "grade"})
        json.dump(students, file, indent=4) 