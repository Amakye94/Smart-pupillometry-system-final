from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    age = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    measurements = relationship(
        "Measurement",
        back_populates="patient",
        cascade="all, delete-orphan"
    )


class Measurement(Base):
    __tablename__ = "measurements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String, ForeignKey("patients.patient_id"), nullable=False)

    pupil_area = Column(Integer)
    radius = Column(Float)
    normalized_radius = Column(Float)
    iris_radius = Column(Float)
    pupil_to_iris_ratio = Column(Float)

    status = Column(String)
    priority = Column(String)
    interpretation = Column(String)

    timestamp = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="measurements")