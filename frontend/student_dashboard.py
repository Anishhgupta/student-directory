"""Streamlit client for the FastAPI / PostgreSQL student CRUD service."""

import math
import os
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Student Directory", page_icon="🎓", layout="wide")

# Set API_BASE_URL in the environment or in Streamlit Cloud's Secrets settings.
def api_base_url():
    if value := os.getenv("API_BASE_URL"):
        return value.strip().rstrip("/")
    try:
        value = st.secrets.get("API_BASE_URL", "http://127.0.0.1:8000")
    except FileNotFoundError:
        value = "http://127.0.0.1:8000"
    return str(value).strip().rstrip("/")


API_BASE_URL = api_base_url()
TIMEOUT = (10, 90)  # Allow for a Render free-tier cold start.
FIELDS = ["id", "name", "email", "course", "year", "age", "marks", "grade"]

st.markdown(
    """
    <style>
    .block-container { max-width: 1150px; padding-top: 2.4rem; }
    [data-testid="stSidebar"] { border-right: 1px solid #80808030; }
    [data-testid="stMetric"] { border: 1px solid #80808035;
        border-radius: 12px; padding: 14px 18px; }
    </style>
    """,
    unsafe_allow_html=True,
)


class APIError(Exception):
    pass


def api_request(method, path, **kwargs):
    """Send requests from Streamlit's Python server, not the user's browser."""
    try:
        response = requests.request(
            method, f"{API_BASE_URL}{path}", timeout=TIMEOUT, **kwargs
        )
    except requests.Timeout as exc:
        suffix = " Check the record before retrying." if method != "GET" else " Try again when the server is ready."
        raise APIError("The backend took too long to respond." + suffix) from exc
    except requests.RequestException as exc:
        raise APIError("Could not reach the FastAPI backend. Check API_BASE_URL and server logs.") from exc

    try:
        body = response.json()
    except ValueError:
        body = None

    if not response.ok:
        detail = body.get("detail") if isinstance(body, dict) else None
        if isinstance(detail, list):
            detail = "; ".join(
                f"{'.'.join(map(str, item.get('loc', [])))}: {item.get('msg', 'Invalid value')}"
                for item in detail if isinstance(item, dict)
            )
        if response.status_code >= 500:
            detail = "Backend error. Check FastAPI logs and the database connection."
        raise APIError(f"HTTP {response.status_code}: {detail or response.reason}")

    if body is None and response.status_code != 204:
        raise APIError("The backend did not return JSON. Check its URL or try again after it starts.")
    return body


def student_path(prefix, student_id):
    return f"/{prefix}/{quote(str(student_id).strip(), safe='')}"


def grade_for(marks):
    if marks is None or pd.isna(marks):
        return None
    return next((grade for cutoff, grade in [(90, "A"), (80, "B"), (70, "C"), (60, "D")] if marks >= cutoff), "F")


def table_data(records):
    rows = pd.DataFrame(records).reindex(columns=FIELDS)
    rows["grade"] = rows["grade"].where(rows["grade"].notna(), rows["marks"].map(grade_for))
    return rows


def show_student(record):
    a, b, c = st.columns(3)
    a.metric("Marks", record.get("marks", "—"))
    b.metric("Grade", record.get("grade") or grade_for(record.get("marks")) or "—")
    c.metric("Year", record.get("year", "—"))
    st.dataframe(table_data([record]), hide_index=True, use_container_width=True)


def valid_payload(payload, creating=False):
    if creating and (not payload["id"] or any(ch in payload["id"] for ch in "/?#")):
        return "Enter a student ID without /, ? or #."
    if not 2 <= len(payload["name"]) <= 20 or not payload["name"].replace(" ", "").isalpha():
        return "Name must have 2–20 letters and spaces."
    if not 2 <= len(payload["course"]) <= 20:
        return "Course must have 2–20 characters."
    if "@" not in payload["email"] or len(payload["email"]) > 255:
        return "Enter a valid email address."
    return None


def student_fields(record=None):
    record = record or {}
    left, right = st.columns(2)
    with left:
        name = st.text_input("Full name", value=record.get("name") or "", max_chars=20)
        course = st.text_input("Course", value=record.get("course") or "", max_chars=20)
        age = st.number_input("Age", min_value=1, max_value=100, value=int(record.get("age") or 20), step=1)
    with right:
        email = st.text_input("Email", value=record.get("email") or "", max_chars=255)
        year = st.number_input("Academic year", min_value=1, max_value=4, value=int(record.get("year") or 1), step=1)
        marks = st.number_input("Marks (out of 100)", min_value=0, max_value=100, value=int(record.get("marks") or 0), step=1)
    return dict(name=name.strip(), course=course.strip(), age=int(age), email=email.strip(), year=int(year), marks=int(marks))


with st.sidebar:
    st.title("Student Directory")
    page = st.radio("Navigate", ["Dashboard", "Add student", "Find / edit / delete"])
    st.divider()
    st.caption("API endpoint")
    st.code(API_BASE_URL, language=None)
    if st.button("Test connection", use_container_width=True):
        try:
            api_request("GET", "/students", params={"page": 1, "limit": 1})
            st.success("Backend connected")
        except APIError as exc:
            st.error(str(exc))

if page == "Dashboard":
    st.title("Student directory")
    st.caption("Browse, filter and sort records from PostgreSQL.")
    c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1])
    def reset_page():
        st.session_state["directory_page"] = 1

    with c1:
        course = st.text_input("Course filter", placeholder="e.g. BCA", on_change=reset_page)
    with c2:
        sort_by = st.selectbox("Sort by", ["Default", "name", "age", "marks"], on_change=reset_page)
    with c3:
        order = st.selectbox("Order", ["asc", "desc"], format_func=lambda x: "Ascending" if x == "asc" else "Descending", on_change=reset_page)
    with c4:
        limit = st.selectbox("Rows per page", [5, 10, 20, 50, 100], index=1, on_change=reset_page)
    page_number = st.number_input("Page", min_value=1, value=1, step=1, key="directory_page")
    st.button("Refresh records")
    params = {"page": int(page_number), "limit": limit, "order": order}
    if sort_by != "Default":
        params["sort_by"] = sort_by
    if course.strip():
        params["course"] = course.strip()
    try:
        with st.spinner("Loading students…"):
            result = api_request("GET", "/students", params=params)
        if not isinstance(result, dict) or not isinstance(result.get("students"), list):
            raise APIError("Expected a response containing a students list and total count.")
        records = result["students"]
        total = result.get("total", result.get("total_students", len(records)))
        pages = max(1, math.ceil(total / limit))
        df = table_data(records)
        m1, m2, m3 = st.columns(3)
        m1.metric("Matching students", total)
        m2.metric("Records on page", len(records))
        avg = df["marks"].mean() if len(df) else None
        m3.metric("Page average", f"{avg:.1f} / 100" if avg is not None and pd.notna(avg) else "—")
        st.caption(f"Page {page_number} of {pages}")
        if records:
            st.dataframe(
                df, hide_index=True, use_container_width=True,
                column_config={"marks": st.column_config.ProgressColumn("Marks", min_value=0, max_value=100, format="%d")},
            )
            st.download_button("Export current page (CSV)", df.to_csv(index=False).encode("utf-8"), "students.csv", "text/csv")
        elif page_number > pages:
            st.info("This page is outside the results. Choose an earlier page.")
        else:
            st.info("No matching students yet. Add a record or change the filter.")
    except APIError as exc:
        st.error(str(exc))

elif page == "Add student":
    st.title("Add student")
    st.caption("Create a new student record. The backend calculates the grade.")
    with st.form("create_student"):
        student_id = st.text_input("Student ID", placeholder="S001")
        payload = student_fields()
        submitted = st.form_submit_button("Create student", type="primary", use_container_width=True)
    if submitted:
        payload["id"] = student_id.strip()
        error = valid_payload(payload, creating=True)
        if error:
            st.error(error)
        else:
            try:
                with st.spinner("Saving student…"):
                    created = api_request("POST", "/createstudent", json=payload)
                st.success("Student created successfully.")
                if isinstance(created, dict):
                    show_student(created.get("student", created))
            except APIError as exc:
                st.error(str(exc))

else:
    st.title("Manage student")
    st.caption("Find a record by ID, edit it, or remove it.")
    st.session_state.setdefault("loaded_student", None)
    st.session_state.setdefault("edit_revision", 0)
    with st.form("lookup_student"):
        lookup = st.text_input("Student ID", placeholder="S001")
        find = st.form_submit_button("Find student", type="primary")
    if find:
        st.session_state["loaded_student"] = None
        try:
            if not lookup.strip():
                raise APIError("Enter a student ID first.")
            with st.spinner("Looking up student…"):
                record = api_request("GET", student_path("student", lookup))
            if not isinstance(record, dict):
                raise APIError("Expected a student record.")
            st.session_state["loaded_student"] = record
            st.session_state["edit_revision"] += 1
        except APIError as exc:
            st.error(str(exc))

    record = st.session_state["loaded_student"]
    if record:
        revision = st.session_state["edit_revision"]
        sid = record["id"]
        st.subheader(f"{record.get('name', 'Student')} · {sid}")
        show_student(record)

        with st.form(f"edit_student_{revision}"):
            st.subheader("Edit record")
            payload = student_fields(record)
            save = st.form_submit_button("Save changes", type="primary")
        if save:
            error = valid_payload(payload)
            if error:
                st.error(error)
            else:
                try:
                    with st.spinner("Updating student…"):
                        api_request("PUT", student_path("updatestudent", sid), json=payload)
                    st.session_state["loaded_student"] = {
                        **record, **payload, "grade": grade_for(payload["marks"])
                    }
                    st.session_state["edit_revision"] += 1
                    st.session_state["manage_notice"] = f"Student {sid} updated."
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))

        st.divider()
        st.subheader("Delete record")
        with st.form(f"delete_student_{revision}"):
            confirm = st.checkbox(f"Confirm permanent deletion of {sid}")
            delete = st.form_submit_button("Delete student")
        if delete:
            if not confirm:
                st.warning("Confirm deletion before continuing.")
            else:
                try:
                    with st.spinner("Deleting student…"):
                        api_request("DELETE", student_path("deletestudent", sid))
                    st.session_state["loaded_student"] = None
                    st.session_state["manage_notice"] = f"Student {sid} deleted."
                    st.rerun()
                except APIError as exc:
                    st.error(str(exc))
    if message := st.session_state.pop("manage_notice", None):
        st.success(message)
