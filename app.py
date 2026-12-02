
import os
import uuid
from pathlib import Path

from flask import (
    Flask, render_template_string, request,
    redirect, url_for, flash
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user,
    login_required, logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image


# --------------------------------------------------
# 1. INITIALIZE FLASK APPLICATION
# --------------------------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = "lab11-profile-management-secret-key"

# Create instance folder
os.makedirs(app.instance_path, exist_ok=True)

# Database configuration
database_path = Path(app.instance_path) / "profile_management.db"
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + database_path.as_posix()
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Upload configuration
UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png"}


# --------------------------------------------------
# 2. DATABASE AND LOGIN CONFIGURATION
# --------------------------------------------------

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# --------------------------------------------------
# 3. USER DATABASE MODEL
# --------------------------------------------------

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)

    display_name = db.Column(db.String(150), nullable=False)
    image_filename = db.Column(db.String(255), nullable=True)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Create database and table automatically
with app.app_context():
    db.create_all()


# --------------------------------------------------
# 4. HTML TEMPLATES
# --------------------------------------------------

STYLE = """
<style>
    * {
        box-sizing: border-box;
    }

    body {
        font-family: Arial, sans-serif;
        background: #f1f5f9;
        margin: 0;
        padding: 30px;
        color: #1e293b;
    }

    .container {
        background: white;
        max-width: 600px;
        margin: 40px auto;
        padding: 30px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
    }

    h1, h2 {
        text-align: center;
        color: #1e3a8a;
    }

    input {
        width: 100%;
        padding: 12px;
        margin: 10px 0 18px;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
    }

    button, .button {
        display: inline-block;
        background: #2563eb;
        color: white;
        border: none;
        padding: 12px 18px;
        border-radius: 6px;
        cursor: pointer;
        text-decoration: none;
        margin-top: 8px;
    }

    button:hover, .button:hover {
        background: #1d4ed8;
    }

    .profile {
        text-align: center;
        margin: 20px 0;
    }

    .profile img {
        width: 150px;
        height: 150px;
        border-radius: 50%;
        object-fit: cover;
        border: 4px solid #2563eb;
    }

    .message {
        padding: 12px;
        margin-bottom: 15px;
        background: #dcfce7;
        color: #166534;
        border-radius: 6px;
    }

    .error {
        background: #fee2e2;
        color: #991b1b;
    }

    .links {
        text-align: center;
        margin-top: 20px;
    }

    label {
        font-weight: bold;
    }
</style>
"""

REGISTER_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Register - Lab 11</title>
    """ + STYLE + """
</head>
<body>
<div class="container">
    <h1>Create Account</h1>

    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="message">{{ message }}</div>
        {% endfor %}
    {% endwith %}

    <form method="POST">
        <label>Display Name</label>
        <input type="text" name="display_name"
               placeholder="Enter your name" required>

        <label>Email Address</label>
        <input type="email" name="email"
               placeholder="Enter your email" required>

        <label>Password</label>
        <input type="password" name="password"
               placeholder="Enter your password" required>

        <button type="submit">Register</button>
    </form>

    <div class="links">
        Already have an account?
        <a href="{{ url_for('login') }}">Login here</a>
    </div>
</div>
</body>
</html>
"""

LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Login - Lab 11</title>
    """ + STYLE + """
</head>
<body>
<div class="container">
    <h1>Login</h1>

    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="message">{{ message }}</div>
        {% endfor %}
    {% endwith %}

    <form method="POST">
        <label>Email Address</label>
        <input type="email" name="email"
               placeholder="Enter your email" required>

        <label>Password</label>
        <input type="password" name="password"
               placeholder="Enter your password" required>

        <button type="submit">Login</button>
    </form>

    <div class="links">
        Don't have an account?
        <a href="{{ url_for('register') }}">Register here</a>
    </div>
</div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Profile Dashboard - Lab 11</title>
    """ + STYLE + """
</head>
<body>
<div class="container">
    <h1>My Profile Dashboard</h1>

    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="message">{{ message }}</div>
        {% endfor %}
    {% endwith %}

    <div class="profile">
        {% if current_user.image_filename %}
            <img src="{{ url_for('static',
                filename='uploads/' + current_user.image_filename) }}"
                alt="Profile Picture">
        {% else %}
            <img src="https://placehold.co/150x150?text=No+Photo"
                 alt="No Profile Picture">
        {% endif %}

        <h2>{{ current_user.display_name }}</h2>
        <p>{{ current_user.email }}</p>
    </div>

    <hr>

    <h2>Update Profile</h2>

    <form method="POST"
          action="{{ url_for('update_profile') }}"
          enctype="multipart/form-data">

        <label>Display Name</label>
        <input type="text" name="display_name"
               value="{{ current_user.display_name }}" required>

        <label>Upload Profile Picture</label>
        <input type="file" name="profile_picture"
               accept=".jpg,.jpeg,.png">

        <button type="submit">Update Profile</button>
    </form>

    <div class="links">
        <a class="button" href="{{ url_for('logout') }}">Logout</a>
    </div>
</div>
</body>
</html>
"""


# --------------------------------------------------
# 5. REGISTRATION ROUTE
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        display_name = request.form.get("display_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not display_name or not email or not password:
            flash("Please complete all fields.")
            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email address is already registered.")
            return redirect(url_for("register"))

        new_user = User(
            display_name=display_name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! You can now login.")
        return redirect(url_for("login"))

    return render_template_string(REGISTER_HTML)


# --------------------------------------------------
# 6. LOGIN ROUTE
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            login_user(user)

            flash("Login successful!")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")
        return redirect(url_for("login"))

    return render_template_string(LOGIN_HTML)


# --------------------------------------------------
# 7. DASHBOARD ROUTE
# --------------------------------------------------

@app.route("/")
@login_required
def dashboard():
    return render_template_string(DASHBOARD_HTML)


# --------------------------------------------------
# 8. PROFILE UPDATE AND IMAGE UPLOAD
# --------------------------------------------------

@app.route("/update_profile", methods=["POST"])
@login_required
def update_profile():

    display_name = request.form.get("display_name", "").strip()
    image = request.files.get("profile_picture")

    if not display_name:
        flash("Display name cannot be empty.")
        return redirect(url_for("dashboard"))

    current_user.display_name = display_name

    if image and image.filename:

        original_filename = secure_filename(image.filename)
        extension = original_filename.rsplit(".", 1)[-1].lower() \
            if "." in original_filename else ""

        if extension not in ALLOWED_EXTENSIONS:
            flash("Only JPG, JPEG, and PNG images are allowed.")
            db.session.rollback()
            return redirect(url_for("dashboard"))

        if image.mimetype not in ALLOWED_MIME_TYPES:
            flash("Invalid image MIME type.")
            db.session.rollback()
            return redirect(url_for("dashboard"))

        try:
            # Verify the actual image format
            picture = Image.open(image.stream)
            picture.verify()

            if picture.format not in ("JPEG", "PNG"):
                raise ValueError("Unsupported image format.")

            image.stream.seek(0)

        except Exception:
            db.session.rollback()
            flash("The uploaded file is not a valid JPG or PNG image.")
            return redirect(url_for("dashboard"))

        # Generate a unique, secure filename
        filename = secure_filename(
            uuid.uuid4().hex + "." + extension
        )

        save_path = os.path.join(
            app.config["UPLOAD_FOLDER"], filename
        )

        image.save(save_path)

        # Remove previous profile picture
        old_filename = current_user.image_filename

        current_user.image_filename = filename

        if old_filename:
            old_path = os.path.join(
                app.config["UPLOAD_FOLDER"], old_filename
            )

            if os.path.isfile(old_path):
                os.remove(old_path)

    # Update only the logged-in user's record
    db.session.commit()

    flash("Profile updated successfully!")
    return redirect(url_for("dashboard"))


# --------------------------------------------------
# 9. LOGOUT ROUTE
# --------------------------------------------------

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have successfully logged out.")
    return redirect(url_for("login"))


# --------------------------------------------------
# 10. ERROR HANDLER
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):
    flash("Image is too large. Maximum file size is 3 MB.")
    return redirect(url_for("dashboard"))


# --------------------------------------------------
# 11. RUN FLASK APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
