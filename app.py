import os
import tempfile
import streamlit as st

from backend.pupil import detect_pupil
from backend.database import init_db
from backend.services import (
    create_patient,
    patient_exists,
    save_measurement,
    get_patient_history
)


def is_valid_pupil(data):
    if data is None:
        return False
    if "error" in data:
        return False
    if data.get("pupil_area", 0) <= 0:
        return False
    if data.get("radius", 0) <= 0:
        return False

    normalized = data.get("normalized_radius")
    if normalized is None:
        return False
    if normalized <= 0 or normalized > 1:
        return False

    return True


def clear_session():
    st.session_state["reset_counter"] = (
        st.session_state.get("reset_counter", 0)
        + 1
    )


st.set_page_config(
    page_title="Smart Pupillometry",
    layout="centered"
)

init_db()
reset_counter = st.session_state.get(
    "reset_counter",
    0
)

st.markdown("# 🧠 Smart Pupillometry")
st.markdown("AI-powered eye triage system")

st.info("""
📸 IMAGE CAPTURE GUIDELINES

• Use clear lighting  
• Avoid blurry images  
• Keep camera close to the eye  
• Avoid reflections or flash glare  
• Ensure the pupil is clearly visible
""")

if st.button("Clear / Exit Session"):
    clear_session()
    st.rerun()

tab1, tab2, tab3 = st.tabs([
    "👤 Register Patient",
    "📸 Analyze Patient",
    "📁 Patient History"
])


with tab1:
    st.markdown("## 👤 Register Patient")

    patient_name = st.text_input(
        "Patient Name",
        key=f"patient_name_{reset_counter}"
    )

    patient_age = st.number_input(
        "Age",
        min_value=0,
        max_value=120,
        key=f"patient_age_{reset_counter}"
    )

    if st.button("Register Patient"):
        if patient_name:
            generated_id = create_patient(patient_name, patient_age)

            st.success("Patient registered successfully.")
            st.info(f"Generated Patient ID: {generated_id}")

            st.warning(
                "Please copy or save this Patient ID. "
                "It will be needed for future monitoring."
            )
        else:
            st.error("Please enter the patient name.")


with tab2:
    st.markdown("## 📸 Analyze Patient")

    analysis_patient_id = st.text_input(
        "Enter Patient ID for Analysis",
        key=f"analysis_patient_id_{reset_counter}"
    )

    image_source = st.radio(
        "Select Image Source",
        ["Take Photo", "Upload Existing Photo"],
        key=f"image_source_{reset_counter}"
    )

    image_file = None

    if image_source == "Take Photo":
        image_file = st.camera_input(
            "Capture Eye Image",
            key=f"camera_image_{reset_counter}"
        )
    else:
        image_file = st.file_uploader(
            "Upload Eye Image",
            type=["jpg", "jpeg", "png"],
            key=f"uploaded_file_{reset_counter}"
        )

    if image_file:
        st.image(image_file, caption="Selected Eye Image", width=300)

    if st.button("🔍 Analyze"):

        if not analysis_patient_id:
            st.error("Please enter a Patient ID before analysis.")
            st.stop()

        if not patient_exists(analysis_patient_id):
            st.error("Patient ID does not exist. Please register the patient first.")
            st.stop()

        if image_file is None:
            st.error("Please take or upload an eye image.")
            st.stop()

        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
            tmp.write(image_file.getvalue())
            temp_path = tmp.name

        data = detect_pupil(temp_path)

        os.remove(temp_path)

        if "error" in data:
            st.error(f"❌ {data['error']}")
            st.stop()

        if not is_valid_pupil(data):
            st.error("❌ No valid pupil detected. Please upload a clearer eye image.")
            st.stop()

        save_measurement(analysis_patient_id, data)

        st.success("Measurement saved successfully.")

        st.markdown("## 🧠 Analysis Dashboard")

        col1, col2 = st.columns(2)

        with col1:
            st.metric("📏 Pupil Area", f"{data['pupil_area']} px²")
            st.metric("📐 Radius", f"{data['radius']} px")

        with col2:
            st.metric("👁️ Iris Radius", f"{data['iris_radius']} px")
            st.metric("📊 Pupil-to-Iris Ratio", data["pupil_to_iris_ratio"])

        st.divider()

        st.subheader("🩺 Classification")

        if data["priority"] == "HIGH":
            st.error(f"🔴 {data['status']} — HIGH PRIORITY")
        elif data["priority"] == "MEDIUM":
            st.warning(f"🟠 {data['status']} — MEDIUM PRIORITY")
        else:
            st.success(f"🟢 {data['status']} — LOW PRIORITY")

        st.subheader("📖 Interpretation")
        st.info(data["interpretation"])

        st.divider()

        st.subheader("💡 Image Quality Metrics")

        st.write(f"Brightness Score: {data['brightness_score']}")
        st.progress(min(int(data["brightness_score"]), 100))

        st.write(f"Blur Score: {data['blur_score']}")
        blur_percentage = min(int(data["blur_score"] / 50), 100)
        st.progress(blur_percentage)

        st.divider()

        with st.expander("📘 Calibration & Measurement Guide"):
            st.markdown("""
### 📏 Pupil Area
Represents the detected pupil region in pixels.

### 📐 Radius
Distance from pupil center to pupil edge.

### 👁️ Iris Radius
Estimated iris radius used for calibration.

### 📊 Pupil-to-Iris Ratio
Calibration-adjusted ratio used to standardize measurements across image sizes.

### 🩺 Classification Thresholds

- Less than 0.20 → Constricted pupil
- 0.20 to 0.55 → Normal pupil
- Greater than 0.55 → Dilated pupil

### ⚠️ Environmental Factors

Lighting conditions, reflections, image blur, camera angle, and camera distance may affect measurement accuracy.
""")


with tab3:
    st.markdown("## 📁 Patient History")

    history_patient_id = st.text_input(
        "Enter Patient ID to View History",
        key=f"history_patient_id_{reset_counter}"
    )

    if st.button("View History"):

        if not history_patient_id:
            st.error("Please enter a Patient ID.")
            st.stop()

        if not patient_exists(history_patient_id):
            st.error("Patient ID does not exist.")
            st.stop()

        history = get_patient_history(history_patient_id)

        if history:
            table_data = []

            for item in history:
                table_data.append({
                    "Time": item.timestamp,
                    "Pupil Area": item.pupil_area,
                    "Radius": item.radius,
                    "Normalized Radius": item.normalized_radius,
                    "Pupil-to-Iris Ratio": item.pupil_to_iris_ratio,
                    "Status": item.status,
                    "Priority": item.priority
                })

            st.dataframe(table_data)
        else:
            st.info("No previous measurements found for this patient.")