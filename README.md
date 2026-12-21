# 🩺 Wonderful Crown – Healthcare Recommendation System

![Python](https://img.shields.io/badge/Python-3.13-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.1.3-black?logo=flask)
![Machine Learning](https://img.shields.io/badge/Machine-Learning-green)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-purple?logo=bootstrap)
![License](https://img.shields.io/badge/License-Educational-orange)

An AI-powered Healthcare Recommendation System built with **Flask**, **Machine Learning**, and **Bootstrap**. Users pick their symptoms, get a confidence-scored disease prediction with medicine, diet, precaution and workout guidance, and can book the matching specialist — all inside a fast, animated dashboard with light and dark themes.

> ⚠️ **Disclaimer:** Wonderful Crown provides AI-generated guidance for educational purposes only. It is not a medical diagnosis. Always consult a qualified doctor.

---

# 🌐 Live Demo

**Application:**  
[Wonderful-Crown](https://wonderful-crown.onrender.com)

---

# 🚀 Features

## 👤 Accounts & Security

- Registration and login (case-insensitive email)
- Password hashing with Flask-Bcrypt, sessions with Flask-Login
- **Forgot password** — single-use reset links emailed to the user, valid for 1 hour
- CSRF protection on every form
- Profile page with photo upload (max 4 MB), phone, bio and language
- Friendly 403 / 404 / 413 / 500 error pages

---

## 🤖 Smart Disease Prediction

- Searchable symptom picker plus a **Browse all symptoms** panel (131 symptoms)
- **Live symptom suggestions** — after each pick, "You may also have" chips show the symptoms that usually come with the likely conditions
- Progress meter nudging users to add at least 3 symptoms
- **Top 3 possible conditions** with confidence scores
- **Low-confidence guard** — with fewer than 3 symptoms or under 50% confidence, the app asks for more information instead of showing a misleading answer
- **Urgency alerts** — red-flag symptoms (e.g. chest pain) trigger a "seek care immediately" warning; severe symptoms trigger "see a doctor soon"
- Prediction history saved per user

---

## 💊 Recommendations

For every confident prediction:

- Disease description
- Medicines
- Diet recommendations
- Precautions
- Workout / lifestyle suggestions
- Recommended specialist with a **one-click "Book" button**

---

## 👨‍⚕️ AI Doctor & Appointments

- 12 specialties with a bookable doctor roster (`app/data/doctors.csv`)
- Book an appointment by date and time slot (past dates/slots and duplicates are blocked)
- **My Appointments** page — upcoming and past bookings, with cancel

Specialties: Cardiologist, Dermatologist, Neurologist, Orthopedic, Pediatrician, ENT Specialist, Ophthalmologist, Gynecologist, Psychiatrist, Dentist, Pulmonologist, General Physician.

---

## 📈 Dashboard & 📊 Analytics

- Total predictions, last confidence, last prediction, upcoming appointments
- Disease distribution (pie) and statistics (bar) charts
- Prediction frequency and confidence-over-time charts
- Full prediction history — **delete single entries or clear all**
- Export history as 📄 **PDF** or 📊 **Excel (.xlsx)**

---

## 🛡️ Admin Dashboard

Accessible only to the administrator:

- Total users, diseases and predictions
- Average model confidence
- Recent prediction activity across all users

---

## ✨ UI & Experience

- Light / dark theme with a circular reveal animation
- Smooth page transitions (View Transitions API) with a gliding sidebar indicator
- Collapsible sidebar (remembered between visits)
- Staggered card reveals, animated counters, toast notifications, loading states
- Ambient particle background that adapts to device performance
- Fully responsive, keyboard accessible, and respects *reduced motion* settings

---

# 🧠 Machine Learning Model

The prediction model is a **Random Forest classifier** (Scikit-Learn) trained on a symptom-based dataset covering **41 diseases** and **132 symptoms**.

The pipeline includes:

- Data preprocessing and label encoding
- Disease classification with probability-based confidence
- Symptom co-occurrence profiles (powers the live suggestions)
- Symptom severity weights (powers the urgency alerts)

### Retraining

```bash
python app/ml/train_model.py
```

This regenerates `disease_model.pkl`, `label_encoder.pkl`, `symptoms.json`, and the suggestion/severity lookup files.

> **Note:** The training data is a public, largely synthetic dataset (about 300 unique symptom patterns). Predictions are reliable for clear symptom combinations but should not be treated as medical advice.

---

# 🛠 Tech Stack

## Backend

- Flask, Flask-SQLAlchemy, Flask-Login, Flask-Bcrypt, Flask-WTF
- itsdangerous (signed password-reset tokens)
- Gunicorn (production server)

## Frontend

- HTML5, CSS3, Bootstrap 5, Bootstrap Icons
- JavaScript, Chart.js, Select2, GSAP (landing page)
- Jinja2 templates

## Machine Learning

- Scikit-Learn, Pandas, NumPy, Joblib

## Database

- SQLite (local) — PostgreSQL supported via `DATABASE_URL`

## Email

- Brevo HTTPS API or any SMTP server (standard library, no extra package)

## Report Generation

- ReportLab (PDF), OpenPyXL (Excel)

---

# 📂 Project Structure

```
Wonderful-Crown
│
├── app
│   ├── data            # Disease info, medicines, diets, precautions, workouts, doctors
│   ├── forms           # WTForms (auth, booking, profile)
│   ├── ml              # Model, training, prediction, suggestions & urgency logic
│   ├── models          # User, PredictionHistory, Appointment
│   ├── routes          # auth, home (dashboard/analytics/doctor/admin), prediction, profile
│   ├── static          # CSS, JS, images, uploads
│   ├── templates       # Jinja2 pages, layouts, error pages, email templates
│   ├── utils           # Mailer (Brevo / SMTP)
│   └── __init__.py     # App factory
│
├── dataset             # Raw training data
├── Document            # Project report
├── screenshots
│
├── config.py
├── requirements.txt
├── run.py
└── README.md
```

---

# ⚙️ Installation

## 1. Clone Repository

```bash
git clone https://github.com/Jiten28/Wonderful-Crown.git
cd Wonderful-Crown
```

## 2. Create and Activate a Virtual Environment

```bash
python -m venv venv
```

**Windows**

```bash
venv\Scripts\activate
```

**Linux / macOS**

```bash
source venv/bin/activate
```

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
SECRET_KEY=your_long_random_secret
ADMIN_EMAIL=your_email@example.com

# Optional — defaults to a local SQLite file
# DATABASE_URL=postgresql://user:password@host:5432/dbname

# Optional — password reset emails (pick one)
# Option A: Brevo (works on Render's free plan)
# BREVO_API_KEY=your_brevo_api_key
# MAIL_SENDER=Wonderful Crown <verified-sender@example.com>

# Option B: SMTP, e.g. Gmail with an app password
# MAIL_SERVER=smtp.gmail.com
# MAIL_PORT=587
# MAIL_USERNAME=you@gmail.com
# MAIL_PASSWORD=your_app_password
# MAIL_SENDER=Wonderful Crown <you@gmail.com>
```

> If no email service is configured and the app runs in debug mode, the reset link is shown on screen so you can still test the flow locally.

## 5. Run the Application

```bash
python run.py
```

Open:

```
http://127.0.0.1:5000/
```

---

# ☁️ Deployment

The application is deployed on **Render**.

- **Start command:** `gunicorn run:app`
- Set `SECRET_KEY`, `ADMIN_EMAIL` and the email variables in the Render dashboard.
- Render's free plan blocks SMTP ports, so use **Brevo** (`BREVO_API_KEY`) for password-reset emails there.
- Render's free disk is temporary. Use a PostgreSQL database (`DATABASE_URL`) so accounts and history survive redeploys.

**Live Demo:** https://wonderful-crown.onrender.com

---

# 🔑 Admin Access

The account whose email matches `ADMIN_EMAIL` is given admin rights automatically on registration or login. Regular users cannot access the Admin Dashboard.

---

# 📸 Project Preview

| Landing Page | Dashboard |
|--------------|-----------|
| ![](screenshots/home.png) | ![](screenshots/dashboard.png) |

| Smart Symptom Picker | Prediction Result |
|----------------------|-------------------|
| ![](screenshots/symptom_suggestions.png) | ![](screenshots/prediction.png) |

| Analytics | Medicine |
|-----------|----------|
| ![](screenshots/analytics.png) | ![](screenshots/medicine.png) |

| AI Doctor | My Appointments |
|-----------|-----------------|
| ![](screenshots/doctor.png) | ![](screenshots/appointments.png) |

| Admin Dashboard | Dark Mode |
|-----------------|-----------|
| ![](screenshots/admin.png) | ![](screenshots/dashboard_dark.png) |

| Forgot Password | Footer |
|-----------------|--------|
| ![](screenshots/forgot_password.png) | ![](screenshots/footer.png) |

---

# 🚀 Future Roadmap

- AI Doctor Chatbot (Ollama)
- Hospital Finder with Google Maps
- Doctor contact details and availability calendar
- Upload medical reports
- Appointment reminder emails
- Multi-language interface
- REST API

---

# 📦 Requirements

All required Python packages are listed in:

```
requirements.txt
```

---

# 🙏 Acknowledgements

Special thanks to the open-source community and the following technologies:

- Flask
- Bootstrap
- Scikit-Learn
- Chart.js
- Select2
- GSAP
- ReportLab
- OpenPyXL

---

# 👨‍💻 Author

**Jiten Kumar**

🌐 Portfolio  
https://jitenkumarportfolio.netlify.app/

💼 LinkedIn  
https://www.linkedin.com/in/jiten-kumar-85a03217a/

💻 GitHub  
https://github.com/Jiten28

---

# 📜 License

This project is developed for educational, learning, and portfolio purposes.

Feel free to fork, explore, and improve the project.
