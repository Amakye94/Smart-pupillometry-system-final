import uuid
from backend.database import SessionLocal
from backend.models import Patient, Measurement


def generate_patient_id():
    return "P-" + str(uuid.uuid4())[:8].upper()


def create_patient(name, age):
    db = SessionLocal()

    patient = Patient(
        patient_id=generate_patient_id(),
        name=name,
        age=age
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    patient_id = patient.patient_id

    db.close()

    return patient_id


def patient_exists(patient_id):
    db = SessionLocal()

    patient = db.query(Patient).filter_by(
        patient_id=patient_id
    ).first()

    db.close()

    return patient is not None


def save_measurement(patient_id, data):
    db = SessionLocal()

    measurement = Measurement(
        patient_id=patient_id,
        pupil_area=data["pupil_area"],
        radius=data["radius"],
        normalized_radius=data["normalized_radius"],
        iris_radius=data["iris_radius"],
        pupil_to_iris_ratio=data["pupil_to_iris_ratio"],
        status=data["status"],
        priority=data["priority"],
        interpretation=data["interpretation"]
    )

    db.add(measurement)
    db.commit()
    db.close()


def get_patient_history(patient_id):
    db = SessionLocal()

    history = db.query(Measurement).filter_by(
        patient_id=patient_id
    ).order_by(
        Measurement.timestamp.desc()
    ).all()

    db.close()

    return history
