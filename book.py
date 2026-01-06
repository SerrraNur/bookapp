from datetime import datetime
from . import db

class Book(db.Model):
    __tablename__ = 'books'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    file_path = db.Column(db.String(255), nullable=False)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    uploaded_date = db.Column(db.DateTime, default=datetime.utcnow)

    likes = db.relationship('Like', backref='book', lazy=True)
    comments = db.relationship('Comment', backref='book', lazy=True)
    notifications = db.relationship('Notification', backref='book', lazy=True)

    def __repr__(self):
        return f"<Book {self.title}>"
