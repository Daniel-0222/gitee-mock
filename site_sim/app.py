"""
Gitee Mock Site - Main Flask Application
A mock implementation of Gitee.com (Chinese Git hosting platform)
"""
import os
import sys
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, jsonify, abort, session
)
from flask_login import (
    LoginManager, login_user, logout_user,
    login_required, current_user
)
from models.database import db, User, Repository, Issue, PullRequest, Comment, Star, RepoFile

# ---------------------------------------------------------------------------
# App Factory & Configuration
# ---------------------------------------------------------------------------

def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)

    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(basedir, 'gitee_mock.db')

    app.config['SECRET_KEY'] = 'gitee-mock-secret-key-dev'
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Initialize extensions
    db.init_app(app)
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Create tables
    with app.app_context():
        db.create_all()

    # Register routes
    register_routes(app)

    return app


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

def register_routes(app):
    """Register all application routes."""

    # ---- Homepage ----
    @app.route('/')
    def index():
        """Landing page with hero, search, featured projects."""
        featured_repos = Repository.query.filter_by(is_private=False).order_by(
            Repository.stars_count.desc()
        ).limit(12).all()
        gvp_repos = Repository.query.filter_by(has_gvp=True).limit(6).all()
        total_repos = Repository.query.count()
        total_users = User.query.count()
        return render_template('index.html',
                               featured_repos=featured_repos,
                               gvp_repos=gvp_repos,
                               total_repos=total_repos,
                               total_users=total_users)

    # ---- Authentication ----
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        """Login page with username/password form."""
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()

            user = User.query.filter_by(username=username).first()
            if user and password == 'password123':
                login_user(user)
                flash('登录成功', 'success')
                next_page = request.args.get('next')
                return redirect(next_page or url_for('index'))
            else:
                flash('用户名或密码错误', 'error')

        return render_template('login.html')

    @app.route('/logout')
    @login_required
    def logout():
        """Logout current user."""
        logout_user()
        flash('已退出登录', 'success')
        return redirect(url_for('index'))

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        """Register page."""
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip()

            if User.query.filter_by(username=username).first():
                flash('用户名已存在', 'error')
                return render_template('register.html')

            if User.query.filter_by(email=email).first():
                flash('邮箱已被注册', 'error')
                return render_template('register.html')

            user = User(
                username=username,
                name=name or username,
                email=email
            )
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash('注册成功', 'success')
            return redirect(url_for('index'))

        return render_template('register.html')

    # ---- Explore ----
    @app.route('/explore')
    def explore():
        """Explore open source projects with categories sidebar."""
        page = request.args.get('page', 1, type=int)
        language = request.args.get('language', '')
        sort = request.args.get('sort', 'stars_count')

        query = Repository.query.filter_by(is_private=False)

        if language:
            query = query.filter_by(language=language)

        if sort == 'stars_count':
            query = query.order_by(Repository.stars_count.desc())
        elif sort == 'forks_count':
            query = query.order_by(Repository.forks_count.desc())
        elif sort == 'updated_at':
            query = query.order_by(Repository.updated_at.desc())
        else:
            query = query.order_by(Repository.stars_count.desc())

        repos = query.paginate(page=page, per_page=20, error_out=False)

        # Get available languages for sidebar
        languages = db.session.query(Repository.language).filter(
            Repository.is_private == False,
            Repository.language != ''
        ).distinct().all()
        languages = [l[0] for l in languages]

        return render_template('explore.html',
                               repos=repos,
                               languages=languages,
                               current_language=language,
                               current_sort=sort)

    @app.route('/explore/all')
    def explore_all():
        """All recommended projects with filters."""
        page = request.args.get('page', 1, type=int)
        language = request.args.get('language', '')
        license_filter = request.args.get('license', '')
        sort = request.args.get('sort', 'stars_count')

        query = Repository.query.filter_by(is_private=False)

        if language:
            query = query.filter_by(language=language)
        if license_filter:
            query = query.filter_by(license=license_filter)

        if sort == 'stars_count':
            query = query.order_by(Repository.stars_count.desc())
        elif sort == 'forks_count':
            query = query.order_by(Repository.forks_count.desc())
        elif sort == 'updated_at':
            query = query.order_by(Repository.updated_at.desc())
        elif sort == 'created_at':
            query = query.order_by(Repository.created_at.desc())
        else:
            query = query.order_by(Repository.stars_count.desc())

        repos = query.paginate(page=page, per_page=20, error_out=False)

        languages = db.session.query(Repository.language).filter(
            Repository.is_private == False,
            Repository.language != ''
        ).distinct().all()
        languages = [l[0] for l in languages]

        licenses = db.session.query(Repository.license).filter(
            Repository.is_private == False,
            Repository.license != ''
        ).distinct().all()
        licenses = [l[0] for l in licenses]

        return render_template('explore_all.html',
                               repos=repos,
                               languages=languages,
                               licenses=licenses,
                               current_language=language,
                               current_license=license_filter,
                               current_sort=sort)

    # ---- User Profile ----
    @app.route('/<username>')
    def user_profile(username):
        """User profile page with avatar, bio, repos, contribution chart."""
        user = User.query.filter_by(username=username).first()
        if not user:
            abort(404)

        repos = Repository.query.filter_by(owner_id=user.id, is_private=False).order_by(
            Repository.updated_at.desc()
        ).all()

        total_stars = sum(r.stars_count for r in repos)

        return render_template('user_profile.html',
                               profile_user=user,
                               repos=repos,
                               total_stars=total_stars)

    # ---- Repository ----
    @app.route('/<owner>/<repo>')
    def repository(owner, repo):
        """Repository page with file tree, README, sidebar."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            abort(404)

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            abort(404)

        # Get root files
        files = RepoFile.query.filter_by(
            repo_id=repository.id,
            parent_path=''
        ).order_by(RepoFile.is_directory.desc(), RepoFile.name).all()

        # Get README
        readme = RepoFile.query.filter_by(
            repo_id=repository.id,
            name='README.md',
            parent_path=''
        ).first()

        # Check if current user has starred
        has_starred = False
        if current_user.is_authenticated:
            has_starred = Star.query.filter_by(
                user_id=current_user.id,
                repo_id=repository.id
            ).first() is not None

        return render_template('repository.html',
                               repo=repository,
                               owner=user,
                               files=files,
                               readme=readme,
                               has_starred=has_starred)

    # ---- Repository File Browser ----
    @app.route('/<owner>/<repo>/tree/<branch>/<path:path>')
    def repo_tree(owner, repo, branch, path):
        """Browse files in a directory."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            abort(404)

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            abort(404)

        files = RepoFile.query.filter_by(
            repo_id=repository.id,
            parent_path=path
        ).order_by(RepoFile.is_directory.desc(), RepoFile.name).all()

        # Build breadcrumb
        path_parts = path.split('/')
        breadcrumbs = []
        for i, part in enumerate(path_parts):
            breadcrumbs.append({
                'name': part,
                'path': '/'.join(path_parts[:i + 1])
            })

        return render_template('repo_tree.html',
                               repo=repository,
                               owner=user,
                               files=files,
                               branch=branch,
                               current_path=path,
                               breadcrumbs=breadcrumbs)

    @app.route('/<owner>/<repo>/blob/<branch>/<path:path>')
    def repo_blob(owner, repo, branch, path):
        """View single file with syntax highlighting."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            abort(404)

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            abort(404)

        file = RepoFile.query.filter_by(
            repo_id=repository.id,
            path=path
        ).first()
        if not file or file.is_directory:
            abort(404)

        # Build breadcrumb
        path_parts = path.split('/')
        breadcrumbs = []
        for i, part in enumerate(path_parts):
            breadcrumbs.append({
                'name': part,
                'path': '/'.join(path_parts[:i + 1])
            })

        # Determine file extension for syntax highlighting
        extension = path.rsplit('.', 1)[-1] if '.' in path else ''

        return render_template('repo_blob.html',
                               repo=repository,
                               owner=user,
                               file=file,
                               branch=branch,
                               current_path=path,
                               breadcrumbs=breadcrumbs,
                               extension=extension)

    # ---- Issues ----
    @app.route('/<owner>/<repo>/issues')
    def issues_list(owner, repo):
        """Issues list filterable by status, labels, search."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            abort(404)

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            abort(404)

        page = request.args.get('page', 1, type=int)
        state = request.args.get('state', 'open')
        label = request.args.get('label', '')
        search = request.args.get('search', '')

        query = Issue.query.filter_by(repo_id=repository.id)

        if state and state != 'all':
            query = query.filter_by(state=state)

        if search:
            query = query.filter(Issue.title.contains(search))

        if label:
            query = query.filter(Issue.labels.contains(label))

        issues = query.order_by(Issue.created_at.desc()).paginate(
            page=page, per_page=20, error_out=False
        )

        # Count by state
        open_count = Issue.query.filter_by(repo_id=repository.id, state='open').count()
        in_progress_count = Issue.query.filter_by(repo_id=repository.id, state='in_progress').count()
        closed_count = Issue.query.filter_by(repo_id=repository.id, state='closed').count()

        return render_template('issues_list.html',
                               repo=repository,
                               owner=user,
                               issues=issues,
                               current_state=state,
                               current_label=label,
                               current_search=search,
                               open_count=open_count,
                               in_progress_count=in_progress_count,
                               closed_count=closed_count)

    @app.route('/<owner>/<repo>/issues/<int:issue_number>')
    def issue_detail(owner, repo, issue_number):
        """Issue detail with title, body, comments, labels."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            abort(404)

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            abort(404)

        issue = Issue.query.filter_by(
            repo_id=repository.id,
            number=issue_number
        ).first()
        if not issue:
            abort(404)

        comments = Comment.query.filter_by(issue_id=issue.id).order_by(
            Comment.created_at.asc()
        ).all()

        return render_template('issue_detail.html',
                               repo=repository,
                               owner=user,
                               issue=issue,
                               comments=comments)

    # ---- Pull Requests ----
    @app.route('/<owner>/<repo>/pulls')
    def pulls_list(owner, repo):
        """Pull requests list."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            abort(404)

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            abort(404)

        page = request.args.get('page', 1, type=int)
        state = request.args.get('state', 'open')

        query = PullRequest.query.filter_by(repo_id=repository.id)

        if state and state != 'all':
            query = query.filter_by(state=state)

        pulls = query.order_by(PullRequest.created_at.desc()).paginate(
            page=page, per_page=20, error_out=False
        )

        open_count = PullRequest.query.filter_by(repo_id=repository.id, state='open').count()
        merged_count = PullRequest.query.filter_by(repo_id=repository.id, state='merged').count()
        closed_count = PullRequest.query.filter_by(repo_id=repository.id, state='closed').count()

        return render_template('pulls_list.html',
                               repo=repository,
                               owner=user,
                               pulls=pulls,
                               current_state=state,
                               open_count=open_count,
                               merged_count=merged_count,
                               closed_count=closed_count)

    @app.route('/<owner>/<repo>/pulls/<int:pr_number>')
    def pull_detail(owner, repo, pr_number):
        """Pull request detail page."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            abort(404)

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            abort(404)

        pr = PullRequest.query.filter_by(
            repo_id=repository.id,
            number=pr_number
        ).first()
        if not pr:
            abort(404)

        return render_template('pull_detail.html',
                               repo=repository,
                               owner=user,
                               pr=pr)

    # ---- API Endpoints ----
    @app.route('/api/v5/search/repositories')
    def api_search_repositories():
        """Search API for repositories (JSON)."""
        q = request.args.get('q', '')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        language = request.args.get('language', '')
        sort = request.args.get('sort', 'stars_count')
        order = request.args.get('order', 'desc')

        per_page = min(per_page, 100)

        query = Repository.query.filter_by(is_private=False)

        if q:
            query = query.filter(
                db.or_(
                    Repository.name.contains(q),
                    Repository.description.contains(q)
                )
            )

        if language:
            query = query.filter_by(language=language)

        sort_col = getattr(Repository, sort, Repository.stars_count)
        if order == 'asc':
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        results = []
        for repo in pagination.items:
            results.append({
                'id': repo.id,
                'full_name': f'{repo.owner.username}/{repo.name}',
                'name': repo.name,
                'description': repo.description,
                'owner': {
                    'id': repo.owner.id,
                    'login': repo.owner.username,
                    'name': repo.owner.name,
                    'avatar_url': repo.owner.avatar_url
                },
                'language': repo.language,
                'stargazers_count': repo.stars_count,
                'forks_count': repo.forks_count,
                'watchers_count': repo.watchers_count,
                'default_branch': repo.default_branch,
                'has_gvp': repo.has_gvp,
                'license': repo.license,
                'created_at': repo.created_at.isoformat() if repo.created_at else None,
                'updated_at': repo.updated_at.isoformat() if repo.updated_at else None
            })

        return jsonify({
            'total_count': pagination.total,
            'items': results
        })

    @app.route('/api/v5/repos/<owner>/<repo>/issues')
    def api_repo_issues(owner, repo):
        """Issues API for a repository (JSON)."""
        user = User.query.filter_by(username=owner).first()
        if not user:
            return jsonify({'message': 'Not Found'}), 404

        repository = Repository.query.filter_by(owner_id=user.id, name=repo).first()
        if not repository:
            return jsonify({'message': 'Not Found'}), 404

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        state = request.args.get('state', 'open')

        per_page = min(per_page, 100)

        query = Issue.query.filter_by(repo_id=repository.id)

        if state and state != 'all':
            query = query.filter_by(state=state)

        pagination = query.order_by(Issue.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

        results = []
        for issue in pagination.items:
            results.append({
                'id': issue.id,
                'number': issue.number,
                'title': issue.title,
                'body': issue.body,
                'state': issue.state,
                'labels': issue.labels or [],
                'user': {
                    'id': issue.author.id,
                    'login': issue.author.username,
                    'name': issue.author.name,
                    'avatar_url': issue.author.avatar_url
                },
                'comments': issue.comments.count(),
                'created_at': issue.created_at.isoformat() if issue.created_at else None,
                'updated_at': issue.updated_at.isoformat() if issue.updated_at else None
            })

        return jsonify({
            'total_count': pagination.total,
            'items': results
        })

    # ---- Environment Support Routes ----
    @app.route('/env/reset', methods=['POST', 'GET'])
    def env_reset():
        """Hidden env-support reset route - resets database to seed state."""
        db.drop_all()
        db.create_all()

        from seed_data import seed_all
        seed_all(app)

        return jsonify({
            'status': 'success',
            'message': 'Database has been reset to initial seed state.'
        })

    @app.route('/env/status')
    def env_status():
        """Hidden env-support status route - returns current DB stats."""
        try:
            stats = {
                'status': 'running',
                'database': {
                    'users': User.query.count(),
                    'repositories': Repository.query.count(),
                    'issues': Issue.query.count(),
                    'pull_requests': PullRequest.query.count(),
                    'comments': Comment.query.count(),
                    'stars': Star.query.count(),
                    'files': RepoFile.query.count()
                }
            }
            return jsonify(stats)
        except Exception as e:
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500

    # ---- Error Handlers ----
    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith('/api/'):
            return jsonify({'message': 'Not Found'}), 404
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        if request.path.startswith('/api/'):
            return jsonify({'message': 'Internal Server Error'}), 500
        return render_template('500.html'), 500


# ---------------------------------------------------------------------------
# Main Entry Point
# ---------------------------------------------------------------------------

app = create_app()

if __name__ == '__main__':
    # Check if we need to seed the database
    if len(sys.argv) > 1 and sys.argv[1] == '--seed':
        from seed_data import seed_all
        with app.app_context():
            seed_all(app)
        print("Database seeded successfully!")
    else:
        # Check if DB needs seeding (first run)
        with app.app_context():
            if User.query.count() == 0:
                print("Empty database detected. Seeding with initial data...")
                from seed_data import seed_all
                seed_all(app)
                print("Database seeded successfully!")

        app.run(host='0.0.0.0', port=5000, debug=True)
