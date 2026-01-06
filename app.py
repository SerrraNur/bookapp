from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_bcrypt import Bcrypt
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)
from config import Config
from models import db
from models.user import User
from models.book import Book
from models.like import Like
from models.comment import Comment
from models.notification import Notification
import os
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = "gizli_anahtar"

# Login Manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Bcrypt
bcrypt = Bcrypt(app)

# Database
db.init_app(app)

# User loader
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Admin kontrolü
def admin_required():
    if not current_user.is_authenticated or current_user.role != "admin":
        abort(403)

# ANA SAYFA


@app.route('/')
def home():
    books = Book.query.order_by(Book.uploaded_date.desc()).limit(5).all()  # Yeni eklenenler
    total_books = Book.query.count()  # Toplam kitap sayısı
    return render_template('home.html', books=books, total_books=total_books)

@app.route('/books')
def books():
    all_books = Book.query.order_by(Book.uploaded_date.desc()).all()  # Tüm kitaplar
    return render_template('books.html', books=all_books)

@app.route('/authors')
def authors():
    return render_template('authors.html')

from flask import jsonify


# kitap için yorum

@app.route("/book/<int:book_id>/comment", methods=["POST"])
@login_required
def add_book_comment(book_id):
    from flask import request
    import json

    book = Book.query.get_or_404(book_id)

    data = request.get_json()
    comment_text = data.get("comment", "").strip()

    if not comment_text:
        return jsonify({"success": False, "message": "Yorum boş olamaz."})

    # Comment modeli: user_id, book_id, content
    comment = Comment(
        user_id=current_user.id,
        book_id=book.id,
        content=comment_text
    )
    db.session.add(comment)
    db.session.commit()

    return jsonify({"success": True, "message": "Yorum başarıyla eklendi."})

#Register

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        password2 = request.form["confirm_password"]

        if password != password2:
            flash("Şifreler uyuşmuyor", "danger")
            return redirect(url_for("register"))

        if User.query.filter(
            (User.username == username) | (User.email == email)
        ).first():
            flash("Kullanıcı adı veya email kayıtlı", "warning")
            return redirect(url_for("register"))

        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")

        user = User(
            username=username,
            email=email,
            password_hash=hashed_password,
            role="user"
        )

        db.session.add(user)
        db.session.commit()

        flash("Kayıt başarılı", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


#  LOG IN

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for("home"))

        flash("Email veya şifre yanlış", "danger")

    return render_template("login.html")

@app.route("/profile")
@login_required
def profile():
    if current_user.role == "admin":
        return redirect(url_for("admin_dashboard"))
    else:
        return redirect(url_for("home"))


# LOGOUT

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


#  403

@app.errorhandler(403)
def forbidden(e):
    return "403 - Yetkisiz erişim", 403


#  ADMIN DASHBOARD

@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    admin_required()

    total_books = Book.query.count()
    total_comments = Comment.query.count()
    total_likes = Like.query.count()

    recent_books = Book.query.order_by(Book.uploaded_date.desc()).limit(5).all()

    return render_template(
        "admin/dashboard.html",
        total_books=total_books,
        total_comments=total_comments,
        total_likes=total_likes,
        recent_books=recent_books,
        now=datetime.now().strftime("%d %B %Y")
    )


# KİTAP EKLE

@app.route("/admin/add-book", methods=["GET", "POST"])
@login_required
def admin_add_book():
    admin_required()

    if request.method == "POST":
        title = request.form["title"]
        author = request.form["author"]
        description = request.form["description"]
        file = request.files["file"]

        if not file:
            flash("Dosya seçilmedi", "danger")
            return redirect(request.url)

        upload_folder = os.path.join("static", "uploads")
        os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join("uploads", file.filename)
        file.save(os.path.join("static", file_path))

        book = Book(
            title=title,
            author=author,
            description=description,
            file_path=file_path,
            uploaded_by=current_user.id
        )

        db.session.add(book)
        db.session.commit()

        flash("Kitap başarıyla eklendi", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("admin/add_book.html")


#  KİTAPLAR
@app.route("/admin/books")
@login_required
def admin_books():
    admin_required()

    books = Book.query.order_by(Book.uploaded_date.desc()).all()
    return render_template("admin/books.html", books=books)


# Yorumlar
@app.route("/admin/comments")
@login_required
def admin_comments():
    admin_required()

    comments = Comment.query.order_by(Comment.created_at.desc()).all()
    return render_template("admin/comments.html", comments=comments)

@app.route("/admin/comment/<int:comment_id>/delete", methods=["POST"])
@login_required
def admin_delete_comment(comment_id):
    admin_required()

    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()

    flash("Yorum silindi", "success")
    return redirect(url_for("admin_comments"))


if __name__ == "__main__":
    app.run(debug=True)
