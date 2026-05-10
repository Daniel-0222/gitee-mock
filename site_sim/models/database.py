"""
Database models for Gitee mock site.
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    avatar_url = db.Column(db.String(500), default='')
    bio = db.Column(db.Text, default='')
    location = db.Column(db.String(200), default='')
    company = db.Column(db.String(200), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    repositories = db.relationship('Repository', backref='owner', lazy='dynamic',
                                   foreign_keys='Repository.owner_id')
    issues_authored = db.relationship('Issue', backref='author', lazy='dynamic',
                                      foreign_keys='Issue.author_id')
    comments = db.relationship('Comment', backref='author', lazy='dynamic',
                               foreign_keys='Comment.author_id')
    stars = db.relationship('Star', backref='user', lazy='dynamic')
    pull_requests = db.relationship('PullRequest', backref='author', lazy='dynamic',
                                    foreign_keys='PullRequest.author_id')

    def __repr__(self):
        return f'<User {self.username}>'


class Repository(db.Model):
    __tablename__ = 'repositories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text, default='')
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    language = db.Column(db.String(50), default='')
    stars_count = db.Column(db.Integer, default=0)
    forks_count = db.Column(db.Integer, default=0)
    watchers_count = db.Column(db.Integer, default=0)
    is_private = db.Column(db.Boolean, default=False)
    is_fork = db.Column(db.Boolean, default=False)
    default_branch = db.Column(db.String(100), default='master')
    has_gvp = db.Column(db.Boolean, default=False)
    license = db.Column(db.String(100), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    issues = db.relationship('Issue', backref='repository', lazy='dynamic')
    pull_requests = db.relationship('PullRequest', backref='repository', lazy='dynamic')
    stars = db.relationship('Star', backref='repository', lazy='dynamic')
    files = db.relationship('RepoFile', backref='repository', lazy='dynamic')

    # Unique constraint on owner + name
    __table_args__ = (
        db.UniqueConstraint('owner_id', 'name', name='uq_repo_owner_name'),
    )

    def __repr__(self):
        return f'<Repository {self.name}>'

    @property
    def full_name(self):
        return f'{self.owner.username}/{self.name}'


class Issue(db.Model):
    __tablename__ = 'issues'

    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(500), nullable=False)
    body = db.Column(db.Text, default='')
    state = db.Column(db.String(20), default='open')  # open, in_progress, closed
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id'), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    labels = db.Column(db.JSON, default=list)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    comments = db.relationship('Comment', backref='issue', lazy='dynamic')

    # Unique constraint on repo + number
    __table_args__ = (
        db.UniqueConstraint('repo_id', 'number', name='uq_issue_repo_number'),
    )

    def __repr__(self):
        return f'<Issue #{self.number} {self.title}>'


class PullRequest(db.Model):
    __tablename__ = 'pull_requests'

    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(500), nullable=False)
    body = db.Column(db.Text, default='')
    state = db.Column(db.String(20), default='open')  # open, merged, closed
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id'), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    source_branch = db.Column(db.String(200), default='')
    target_branch = db.Column(db.String(200), default='master')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Unique constraint on repo + number
    __table_args__ = (
        db.UniqueConstraint('repo_id', 'number', name='uq_pr_repo_number'),
    )

    def __repr__(self):
        return f'<PullRequest #{self.number} {self.title}>'


class Comment(db.Model):
    __tablename__ = 'comments'

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    issue_id = db.Column(db.Integer, db.ForeignKey('issues.id'), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Comment {self.id}>'


class Star(db.Model):
    __tablename__ = 'stars'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id'), nullable=False)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'repo_id', name='uq_star_user_repo'),
    )

    def __repr__(self):
        return f'<Star user={self.user_id} repo={self.repo_id}>'


class RepoFile(db.Model):
    __tablename__ = 'repo_files'

    id = db.Column(db.Integer, primary_key=True)
    repo_id = db.Column(db.Integer, db.ForeignKey('repositories.id'), nullable=False)
    path = db.Column(db.String(500), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, default='')
    is_directory = db.Column(db.Boolean, default=False)
    parent_path = db.Column(db.String(500), default='')

    __table_args__ = (
        db.UniqueConstraint('repo_id', 'path', name='uq_file_repo_path'),
    )

    def __repr__(self):
        return f'<RepoFile {self.path}>'
