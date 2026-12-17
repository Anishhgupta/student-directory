import os
from dotenv import load_dotenv

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    CheckConstraint,
    func,
    case
)

from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    field_validator,
    computed_field,
    ConfigDict
)

from fastapi import FastAPI, Path, Depends, HTTPException , Query
from sqlalchemy.exc import SQLAlchemyError,IntegrityError

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")



engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)



class Base(DeclarativeBase):
    pass



class Student(Base):

    __tablename__ = "students"

    __table_args__ = (
        CheckConstraint(
            "marks BETWEEN 0 AND 100",
            name="valid_marks"
        ),
    )

    id = Column(String, primary_key=True)
    name = Column(String(20), nullable=False)
    age = Column(Integer, nullable=False)
    course = Column(String(20), nullable=False)
    year = Column(Integer, nullable=False)
    email = Column(String(255), nullable=False)
    marks = Column(Integer, nullable=False)



SessionLocal = sessionmaker(
    autoflush=False,
    bind=engine
)


class StudentCreate(BaseModel):

    id: str = Field(..., examples=["S001"])

    name: str = Field(
        ..., min_length=2, max_length=20,
        examples=["Snake"]
    )

    age: int = Field(..., gt=0, le=100, examples=[20])

    course: str = Field(
        ..., min_length=2, max_length=20,
        examples=["Math"]
    )

    year: int = Field(..., ge=1, le=4, examples=[2])

    email: EmailStr = Field(..., examples=["snake@gmail.com"])

    marks: int = Field(..., ge=0, le=100, examples=[85])

    @field_validator("name", mode="before")
    @classmethod
    def name_validator(cls, v):

        if not isinstance(v, str):
            raise ValueError("Name must be a string")

        if not v.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters and spaces")

        return v.strip().title()



class StudentUpdate(BaseModel):

    name: str | None = Field(
        None, min_length=2, max_length=20
    )

    age: int | None = Field(None, gt=0, le=100)

    course: str | None = Field(
        None, min_length=2, max_length=20
    )

    year: int | None = Field(None, ge=1, le=4)

    email: EmailStr | None = Field(None)

    marks: int | None = Field(None, ge=0, le=100)

    @field_validator("name", mode="before")
    @classmethod
    def name_validator(cls, v):

        if v is None:
            return v

        if not isinstance(v, str):
            raise ValueError("Name must be a string")

        if not v.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters and spaces")

        return v.strip().title()



class StudentResponse(StudentCreate):

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def grade(self) -> str:

        if self.marks >= 90:
            return "A"

        elif self.marks >= 80:
            return "B"

        elif self.marks >= 70:
            return "C"

        elif self.marks >= 60:
            return "D"

        else:
            return "F"


# Database dependency
def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()



Base.metadata.create_all(bind=engine)



app = FastAPI()



@app.get("/student/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: str = Path(
        ...,
        description="Unique student ID",
        examples=["S001"]
    ),
    db: Session = Depends(get_db)
):

    student = db.get(Student, student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return student

@app.post(
    "/createstudent",
    response_model=StudentResponse,
    status_code=201
)
def create_student(
    student: StudentCreate,
    db: Session = Depends(get_db)
):

    
    if db.get(Student, student.id):
        raise HTTPException(
            status_code=409,
            detail="Student ID already exists"
        )

    
    existing_email = db.query(Student).filter(
        Student.email == student.email
    ).first()

    if existing_email:
        raise HTTPException(
            status_code=409,
            detail="Email already exists"
        )

    
    new_student = Student(**student.model_dump())

    db.add(new_student)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Database integrity constraint violated"
        )

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    db.refresh(new_student)

    return new_student


@app.put("/updatestudent/{student_id}", response_model=StudentResponse)
def update_student(
    student_update: StudentUpdate,
    student_id: str = Path(
        ...,
        description="Unique student ID",
        examples=["S001"]
    ),
    db: Session = Depends(get_db)
):

    student = db.get(Student, student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    changes = student_update.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    for key, value in changes.items():
        setattr(student, key, value)

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Database integrity constraint violated"
        )

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    db.refresh(student)

    return student


@app.delete("/deletestudent/{student_id}")
def deletestudent(
    student_id: str = Path(
        ...,
        description="Unique student ID",
        examples=["S001"]
    ),
    db: Session = Depends(get_db)
):

    student = db.get(Student, student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    try:
        db.delete(student)
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )

    return {"message": "Student deleted successfully"}

SORT_FIELD = ["marks", "grade", "age", "name"]
SORT_ORDER = ["asc", "desc"]


class PaginatedResponse(BaseModel):
    total: int
    students: list[StudentResponse]


@app.get("/students", response_model=PaginatedResponse)
def get_all(
    course: str | None = Query(
        None, description="Filter by course", examples=["BCA"]
    ),

    sort_by: str | None = Query(
        None, description="Sort by field", examples=["marks"]
    ),

    order: str = Query(
        "asc", description="Sort order", examples=["asc"]
    ),

    page: int = Query(
        1, ge=1, description="Page number"
    ),

    limit: int = Query(
        2, ge=1, le=100, description="Number of items per page"
    ),

    db: Session = Depends(get_db)
):

   
    if sort_by is not None and sort_by not in SORT_FIELD:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort field"
        )

    
    if order not in SORT_ORDER:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort order"
        )

    query = db.query(Student)

   
    if course:
        query = query.filter(
            func.lower(Student.course) == course.lower()
        )

   
    total = query.count()

   
    if sort_by:

        if sort_by == "grade":
            column = case(
                (Student.marks >= 90, "A"),
                (Student.marks >= 80, "B"),
                (Student.marks >= 70, "C"),
                (Student.marks >= 60, "D"),
                else_="F"
            )

        else:
            column = getattr(Student, sort_by)

        if order == "asc":
            query = query.order_by(column.asc(), Student.id)
        else:
            query = query.order_by(column.desc(), Student.id)

    else:
        query = query.order_by(Student.id)

    
    students = query.offset(
        (page - 1) * limit
    ).limit(limit).all()

    return {
        "total": total,
        "students": students
    }