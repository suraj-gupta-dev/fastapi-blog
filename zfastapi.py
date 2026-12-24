import json
from fastapi import FastAPI, Path, Query, HTTPException, status

from utils import load_data, load_data_by_course, sort_students, save_student

app = FastAPI()

from models import Student, StudentUpdate

SORT_FIELDS = ["age", "course", "name"]


@app.get("/students")
def home(
    course: str = Query(
        None,
        description="show only students in this course",
        examples="Python"
    ),
    sort_by: str|int = Query(
        None,
        description="sort by age, course, name"
    ),
    order_by: str = Query(
        "asc",
        description="order by asc or desc",
        examples="desc"
    )
):
    if sort_by and sort_by not in SORT_FIELDS:
        raise HTTPException(
            status_code=400,
            detail="give a valid sort field name."
        )

    if course:
        students = load_data_by_course(course=course)
        if sort_by:
            students = sort_students(sort_by, students, order_by=order_by)
    else:
        students = load_data()
        if sort_by:
            students = sort_students(sort_by, students, order_by=order_by)
    return students


@app.get("/students/{student_id}")
def home(student_id: str = Path(..., description="The id of student")):
    students = load_data()
    return students[student_id]


@app.post("/students")
def create_student(data: Student):
    save_student(data)
    return {
        "status": status.HTTP_201_CREATED,
        "message": "student created",
        "student": data.model_dump()
    }

@app.put("/students/{id}")
def update_student(
    student_updates: StudentUpdate,
    id: str = Path(description="The ID of a student", examples=["STU001"]),
):
    students = load_data()
    student_updates = student_updates.model_dump()

    if id not in students:
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"student with ID '{id} not found.'"
        )
    
    validate_student = Student(id=id, **student_updates)
    students[id] = validate_student.model_dump(exclude={"id", "grade"})
    with open("students.json", "w") as file:
        json.dump(students, file, indent=4)

    return {
        "message": "successfully updated.",
        "status": status.HTTP_200_OK,
        "student": student_updates
    }


@app.delete("/students/{id}")
def delete_student(
    id: str = Path(description="student id for deletion.")
):
    students = load_data()
    if id not in students:
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"student with ID '{id} not found.'"
        )
    del students[id]
    with open("students.json", "w") as file:
        json.dump(students, file, indent=4)
    return {
        "status": status.HTTP_204_NO_CONTENT,
        "message": "successfully deleted student with ID '{id}'", 
    }