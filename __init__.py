from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .user import User
from .book import Book
from .like import Like
from .comment import Comment
from .notification import Notification
