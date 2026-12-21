from flask import (
    abort,
    request,
    Blueprint,
    render_template,
    send_file,
    flash,
    redirect,
    url_for
)

from flask_login import (
    login_required,
    current_user
)

import csv
import os
from collections import Counter
from datetime import date, datetime
from functools import lru_cache

from app.models.user import User
from app.models.prediction_history import PredictionHistory
from app.models.appointment import Appointment
from app.ml.recommend import get_recommendation
from app.forms.booking_forms import BookingForm
from app import db

from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.styles import PatternFill
from openpyxl.styles import Alignment


home_bp = Blueprint("home", __name__)


# ==========================
# AI Doctor — specialty catalogue + doctor roster
# ==========================

# User-editable roster. recommend.py already probes for this same file;
# add/edit rows there to change the doctors offered for booking.
DOCTORS_CSV = os.path.join(
    os.path.dirname(__file__), "..", "data", "doctors.csv"
)

# Ordered specialty list for the AI Doctor page. Icons + taglines mirror
# the original static cards; the bookable doctors under each come from
# doctors.csv, matched on the `specialty` column.
SPECIALTIES = [
    {"name": "Cardiologist", "icon": "bi-heart-pulse",
     "tagline": "Heart & Blood Pressure Specialist"},
    {"name": "Dermatologist", "icon": "bi-bandaid",
     "tagline": "Skin, Hair & Allergy Specialist"},
    {"name": "Neurologist", "icon": "bi-diagram-3",
     "tagline": "Brain & Nervous System Specialist"},
    {"name": "Orthopedic", "icon": "bi-person-walking",
     "tagline": "Bones & Joint Specialist"},
    {"name": "Pediatrician", "icon": "bi-balloon",
     "tagline": "Child Healthcare Specialist"},
    {"name": "ENT Specialist", "icon": "bi-ear",
     "tagline": "Ear, Nose & Throat Care"},
    {"name": "Ophthalmologist", "icon": "bi-eye",
     "tagline": "Eye Care Specialist"},
    {"name": "Gynecologist", "icon": "bi-gender-female",
     "tagline": "Women's Health Specialist"},
    {"name": "Psychiatrist", "icon": "bi-chat-heart",
     "tagline": "Mental Health Specialist"},
    {"name": "Dentist", "icon": "bi-emoji-smile",
     "tagline": "Dental & Oral Care"},
    {"name": "Pulmonologist", "icon": "bi-lungs",
     "tagline": "Lung & Respiratory Specialist"},
    {"name": "General Physician", "icon": "bi-clipboard2-pulse",
     "tagline": "Primary Healthcare Expert"},
]


def _load_doctors():
    """Cached by file mtime — re-read only when doctors.csv changes."""
    try:
        mtime = os.path.getmtime(DOCTORS_CSV)
    except OSError:
        return {}
    return _load_doctors_cached(mtime)


@lru_cache(maxsize=2)
def _load_doctors_cached(_mtime):
    """Read doctors.csv into a {specialty: [doctor dicts]} map.

    Returns an empty map if the file is missing or unreadable, so the
    page still renders the specialty cards (just without a bookable
    roster) instead of erroring.
    """

    doctors_by_specialty = {}

    if not os.path.exists(DOCTORS_CSV):
        return doctors_by_specialty

    try:
        with open(DOCTORS_CSV, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                specialty = (row.get("specialty") or "").strip()
                if not specialty:
                    continue

                doctors_by_specialty.setdefault(specialty, []).append({
                    "name": (row.get("name") or "").strip(),
                    "qualification": (row.get("qualification") or "").strip(),
                    "experience_years": (row.get("experience_years") or "").strip(),
                    "fee": (row.get("fee") or "").strip(),
                    "available_days": (row.get("available_days") or "").strip(),
                    "available_time": (row.get("available_time") or "").strip(),
                })
    except (OSError, csv.Error):
        return {}

    return doctors_by_specialty


# Landing Page
@home_bp.route("/")
def home():
    return render_template("landing/index.html")


# Medicine Page
@home_bp.route("/medicine")
@login_required
def medicine():

    latest = (
        PredictionHistory.query
        .filter_by(user_id=current_user.id)
        .order_by(PredictionHistory.created_at.desc())
        .first()
    )

    recommendation = None

    if latest:
        recommendation = get_recommendation(latest.disease)

    return render_template(
        "dashboard/medicine.html",
        recommendation=recommendation,
        latest=latest
    )


# Dashboard
@home_bp.route("/dashboard")
@login_required
def dashboard():

    base = PredictionHistory.query.filter_by(user_id=current_user.id)

    total_predictions = base.count()

    latest_prediction = (
        base.order_by(PredictionHistory.created_at.desc()).first()
    )

    # Aggregate in SQL instead of loading every row into Python
    rows = (
        db.session.query(
            PredictionHistory.disease,
            db.func.count(PredictionHistory.id),
        )
        .filter(
            PredictionHistory.user_id == current_user.id,
            PredictionHistory.disease.isnot(None),
        )
        .group_by(PredictionHistory.disease)
        .order_by(db.func.count(PredictionHistory.id).desc())
        .all()
    )

    upcoming = (
        Appointment.query
        .filter(
            Appointment.user_id == current_user.id,
            Appointment.appointment_date >= date.today(),
            Appointment.status != "Cancelled",
        )
        .order_by(Appointment.appointment_date.asc())
        .all()
    )

    chart_labels = [d.strip() for d, _ in rows]
    chart_values = [c for _, c in rows]

    return render_template(
        "dashboard/dashboard.html",
        total_predictions=total_predictions,
        latest_prediction=latest_prediction,
        chart_labels=chart_labels,
        chart_values=chart_values,
        upcoming=upcoming
    )


# Analytics
@home_bp.route("/analytics")
@login_required
def analytics():

    # Oldest -> newest so the confidence trend line reads left to right
    predictions = (
        PredictionHistory.query
        .filter_by(user_id=current_user.id)
        .order_by(PredictionHistory.created_at.asc())
        .all()
    )

    total_predictions = len(predictions)

    disease_count = Counter(
        p.disease.strip() for p in predictions if p.disease
    )

    most_predicted = (
        disease_count.most_common(1)[0][0] if disease_count else None
    )

    confidences = [p.confidence for p in predictions if p.confidence is not None]
    avg_confidence = (
        round(sum(confidences) / len(confidences), 2) if confidences else 0
    )

    return render_template(
        "dashboard/analytics.html",
        total_predictions=total_predictions,
        most_predicted=most_predicted,
        avg_confidence=avg_confidence,
        predictions=predictions
    )

# Doctor Page


@home_bp.route("/doctor")
def doctor():
    return render_template(
        "dashboard/doctor.html",
        specialties=SPECIALTIES,
        doctors_by_specialty=_load_doctors(),
        booking_form=BookingForm(),
        today=date.today().isoformat(),
        focus=request.args.get("specialty", "")
    )


# Book an appointment (login-gated action; viewing /doctor stays public)


@home_bp.route("/book", methods=["POST"])
@login_required
def book_appointment():

    form = BookingForm()

    if form.validate_on_submit():

        if form.appointment_date.data < date.today():
            flash(
                "Please choose a date today or later for your appointment.",
                "danger"
            )
            return redirect(url_for("home.doctor"))

        if form.appointment_date.data == date.today():
            slot_start = form.appointment_time.data.split("-")[0].strip()
            try:
                start = datetime.strptime(slot_start, "%I:%M %p").time()
            except ValueError:
                start = None
            if start and start <= datetime.now().time():
                flash(
                    "That time slot has already passed today. "
                    "Please pick a later slot or another day.",
                    "warning"
                )
                return redirect(url_for("home.doctor"))

        duplicate = Appointment.query.filter(
            Appointment.user_id == current_user.id,
            Appointment.doctor_name == form.doctor_name.data,
            Appointment.appointment_date == form.appointment_date.data,
            Appointment.appointment_time == form.appointment_time.data,
            Appointment.status != "Cancelled",
        ).first()
        if duplicate:
            flash("You already have this appointment booked.", "info")
            return redirect(url_for("home.appointments"))

        appointment = Appointment(
            user_id=current_user.id,
            doctor_name=form.doctor_name.data,
            specialty=form.specialty.data,
            appointment_date=form.appointment_date.data,
            appointment_time=form.appointment_time.data,
        )

        db.session.add(appointment)
        db.session.commit()

        flash(
            f"Appointment booked with {form.doctor_name.data} on "
            f"{form.appointment_date.data.strftime('%d %b %Y')} "
            f"({form.appointment_time.data}).",
            "success"
        )
        return redirect(url_for("home.appointments"))

    else:
        flash(
            "We couldn't book that appointment. "
            "Please pick a valid date and time and try again.",
            "danger"
        )

    return redirect(url_for("home.doctor"))


# ==========================
# My Appointments
# ==========================


@home_bp.route("/appointments")
@login_required
def appointments():

    items = (
        Appointment.query
        .filter_by(user_id=current_user.id)
        .order_by(Appointment.appointment_date.desc(), Appointment.id.desc())
        .all()
    )

    today = date.today()
    upcoming = [
        a for a in items
        if a.appointment_date >= today and a.status != "Cancelled"
    ]
    upcoming.reverse()  # soonest first
    past = [a for a in items if a not in upcoming]

    return render_template(
        "dashboard/appointments.html",
        upcoming=upcoming,
        past=past,
        today=today,
    )


@home_bp.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
@login_required
def cancel_appointment(appointment_id):

    appt = Appointment.query.filter_by(
        id=appointment_id, user_id=current_user.id
    ).first_or_404()

    if appt.status == "Cancelled":
        flash("That appointment was already cancelled.", "info")
    elif appt.appointment_date < date.today():
        flash("Past appointments can't be cancelled.", "warning")
    else:
        appt.status = "Cancelled"
        db.session.commit()
        flash(
            f"Cancelled your appointment with {appt.doctor_name} on "
            f"{appt.appointment_date.strftime('%d %b %Y')}.",
            "success"
        )

    return redirect(url_for("home.appointments"))


# ==========================
# Prediction history management
# ==========================


@home_bp.route("/history/<int:prediction_id>/delete", methods=["POST"])
@login_required
def delete_prediction(prediction_id):

    record = PredictionHistory.query.filter_by(
        id=prediction_id, user_id=current_user.id
    ).first_or_404()

    db.session.delete(record)
    db.session.commit()
    flash("Prediction removed from your history.", "success")
    return redirect(url_for("home.analytics"))


@home_bp.route("/history/clear", methods=["POST"])
@login_required
def clear_history():

    deleted = PredictionHistory.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash(
        f"Cleared {deleted} prediction{'s' if deleted != 1 else ''} from your history."
        if deleted else "Your history was already empty.",
        "success"
    )
    return redirect(url_for("home.analytics"))


# Admin Page


@home_bp.route("/admin")
@login_required
def admin():

    if not current_user.is_admin:
        abort(403)

    total_users = User.query.count()
    total_predictions = PredictionHistory.query.count()

    total_diseases = (
        db.session.query(
            PredictionHistory.disease
        ).distinct().count()
    )

    # Real system-wide mean confidence (replaces the previously
    # hardcoded "95% Accuracy" figure). Single aggregate query;
    # None when there are no predictions yet.
    avg_confidence = (
        db.session.query(
            db.func.avg(PredictionHistory.confidence)
        ).scalar()
    )

    avg_confidence = round(avg_confidence, 2) if avg_confidence else 0

    recent_predictions = (
        PredictionHistory.query
        .order_by(PredictionHistory.created_at.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "dashboard/admin.html",
        total_users=total_users,
        total_predictions=total_predictions,
        total_diseases=total_diseases,
        avg_confidence=avg_confidence,
        recent_predictions=recent_predictions
    )

# ==========================
# Export PDF
# ==========================


@home_bp.route("/export/pdf")
@login_required
def export_pdf():

    predictions = (
        PredictionHistory.query
        .filter_by(user_id=current_user.id)
        .order_by(PredictionHistory.created_at.desc())
        .all()
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=1.15 * inch,
        bottomMargin=0.85 * inch,
    )

    def _draw_letterhead_and_watermark(canvas, doc):
        """Runs on every page. Draws a text-based letterhead (brand
        name + tagline + rule + page number) and a subtle diagonal
        watermark behind the content.

        Note: this is text-based, not the actual logo artwork —
        ReportLab can't render SVG directly and no SVG-to-PDF
        library (e.g. svglib) is in requirements.txt, so embedding
        the real Logo.svg mark isn't possible without adding a new
        dependency. Flagging this rather than silently working
        around it.
        """

        page_width, page_height = doc.pagesize

        canvas.saveState()

        # --- Letterhead ---
        canvas.setFont("Helvetica-Bold", 16)
        canvas.setFillColor(colors.HexColor("#1B2D3E"))
        canvas.drawString(
            0.75 * inch, page_height - 0.65 * inch, "Wonderful Crown"
        )

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#5C6570"))
        canvas.drawString(
            0.75 * inch,
            page_height - 0.82 * inch,
            "AI-Assisted Healthcare Recommendation System",
        )

        canvas.setStrokeColor(colors.HexColor("#1B2D3E"))
        canvas.setLineWidth(1)
        canvas.line(
            0.75 * inch,
            page_height - 0.95 * inch,
            page_width - 0.75 * inch,
            page_height - 0.95 * inch,
        )

        # --- Footer: page number ---
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#5C6570"))
        canvas.drawRightString(
            page_width - 0.75 * inch, 0.5 * inch, f"Page {doc.page}"
        )
        canvas.drawString(
            0.75 * inch,
            0.5 * inch,
            "Generated automatically by Wonderful Crown.",
        )

        # --- Watermark: diagonal, low-opacity, behind content ---
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 60)
        canvas.setFillColor(colors.HexColor("#1B7A8C"))
        canvas.setFillAlpha(0.06)
        canvas.translate(page_width / 2, page_height / 2)
        canvas.rotate(45)
        canvas.drawCentredString(0, 0, "WONDERFUL CROWN")
        canvas.restoreState()

        canvas.restoreState()

    styles = getSampleStyleSheet()

    elements = []

    title = Paragraph(
        "<b><font size='20'>Wonderful Crown Prediction Report</font></b>",
        styles["Title"]
    )

    elements.append(title)
    elements.append(Spacer(1, 20))

    intro = Paragraph(
        f"""
        This report contains the prediction history generated by
        <b>{escape(current_user.name)}</b> using the Wonderful Crown Healthcare
        Recommendation System.
        """,
        styles["BodyText"]
    )

    elements.append(intro)
    elements.append(Spacer(1, 20))

    table_data = [
        [
            "Disease",
            "Confidence",
            "Prediction Date"
        ]
    ]

    for p in predictions:

        table_data.append([
            (p.disease or "-").replace("_", " ").strip().title(),
            f"{(p.confidence or 0):.2f} %",
            p.created_at.strftime("%d-%m-%Y")
        ])

    table = Table(table_data)

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B2D3E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 12),

            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#EFEAE2")),

            ("GRID", (0, 0), (-1, -1), 1, colors.grey),

            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ])
    )

    elements.append(table)

    elements.append(Spacer(1, 20))

    document.build(
        elements,
        onFirstPage=_draw_letterhead_and_watermark,
        onLaterPages=_draw_letterhead_and_watermark,
    )

    buffer.seek(0)

    return send_file(
        buffer,
        download_name="WonderfulCrown_Report.pdf",
        as_attachment=True,
        mimetype="application/pdf"
    )

# ==========================
# Export Excel
# ==========================


@home_bp.route("/export/excel")
@login_required
def export_excel():

    predictions = (
        PredictionHistory.query
        .filter_by(user_id=current_user.id)
        .order_by(PredictionHistory.created_at.desc())
        .all()
    )

    workbook = Workbook()

    sheet = workbook.active
    sheet.title = "Prediction Report"

    headers = [
        "Disease",
        "Confidence (%)",
        "Prediction Date"
    ]

    header_fill = PatternFill(
        start_color="4F81BD",
        end_color="4F81BD",
        fill_type="solid"
    )

    for col, header in enumerate(headers, start=1):

        cell = sheet.cell(row=1, column=col)

        cell.value = header

        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )

        cell.fill = header_fill

        cell.alignment = Alignment(
            horizontal="center"
        )

    row = 2

    for p in predictions:

        sheet.cell(row=row, column=1).value = (
            (p.disease or "-").replace("_", " ").strip().title()
        )

        sheet.cell(row=row, column=2).value = (
            p.confidence
        )

        sheet.cell(row=row, column=3).value = (
            p.created_at.strftime("%d-%m-%Y")
        )

        row += 1

    for column in sheet.columns:

        length = max(
            len(str(cell.value)) if cell.value else 0
            for cell in column
        )

        sheet.column_dimensions[
            column[0].column_letter
        ].width = length + 5

    output = BytesIO()

    workbook.save(output)

    output.seek(0)

    return send_file(
        output,
        download_name="WonderfulCrown_Report.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
