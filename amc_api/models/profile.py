from dataclasses import dataclass


@dataclass(slots=True)
class Profile:

    id: int
    uuid: str
    student_name: str
    register_no: str
    email: str
    mobile: str
    semester: int
    course_name: str
    department_name: str
    batch: str
    college_year: str

    @classmethod
    def from_dict(cls, data):

        return cls(
            id=data.get("id", 0),
            uuid=data.get("uuid", ""),
            student_name=(data.get("student_name") or "").strip(),
            register_no=data.get("registerno") or "",
            email=data.get("email") or "",
            mobile=data.get("mobile") or "",
            semester=data.get("semester") or 0,
            course_name=data.get("course_name") or "",
            department_name=data.get("department_name") or "",
            batch=data.get("batch") or "",
            college_year=data.get("college_year") or "",
        )

    def __str__(self):

        return (
            f"{self.student_name} "
            f"({self.register_no})"
        )

