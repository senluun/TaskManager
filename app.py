"""
Главный файл Flask приложения
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Project, Task, User
from config import Config
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.config.from_object(Config)

# Инициализация базы данных
db.init_app(app)

# Инициализация Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите в систему для доступа к этой странице.'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    """Загрузка пользователя для Flask-Login"""
    return User.query.get(int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    """Обработка неавторизованных запросов"""
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({'error': 'Требуется авторизация'}), 401
    flash('Пожалуйста, войдите в систему для доступа к этой странице.', 'info')
    return redirect(url_for('login', next=request.url))


def admin_required(f):
    """Декоратор для проверки прав администратора"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        # В этой версии все авторизованные пользователи имеют полные права
        # Можно добавить поле is_admin в модель User для разграничения прав
        return f(*args, **kwargs)
    return decorated_function


# Создание таблиц при первом запуске
with app.app_context():
    db.create_all()


# ==================== АВТОРИЗАЦИЯ ====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Регистрация нового пользователя"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        # Определяем, является ли запрос JSON
        is_json = request.is_json or request.content_type == 'application/json'
        
        if is_json:
            data = request.get_json() or {}
        else:
            data = request.form
        
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        full_name = data.get('full_name', '').strip()
        
        # Валидация
        if not username:
            error = 'Имя пользователя обязательно'
            if is_json:
                return jsonify({'error': error}), 400
            flash(error, 'error')
            return render_template('register.html')
        
        if not email:
            error = 'Email обязателен'
            if is_json:
                return jsonify({'error': error}), 400
            flash(error, 'error')
            return render_template('register.html')
        
        if not password or len(password) < 6:
            error = 'Пароль должен содержать минимум 6 символов'
            if is_json:
                return jsonify({'error': error}), 400
            flash(error, 'error')
            return render_template('register.html')
        
        # Проверка на существование пользователя
        if User.query.filter_by(username=username).first():
            error = 'Пользователь с таким именем уже существует'
            if is_json:
                return jsonify({'error': error}), 400
            flash(error, 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            error = 'Пользователь с таким email уже существует'
            if is_json:
                return jsonify({'error': error}), 400
            flash(error, 'error')
            return render_template('register.html')
        
        # Создание пользователя
        user = User(username=username, email=email, full_name=full_name)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        # Автоматический вход после регистрации
        login_user(user)
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        if is_json:
            return jsonify(user.to_dict()), 201
        else:
            flash('Регистрация успешна! Добро пожаловать!', 'success')
            return redirect(url_for('index'))
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Вход в систему"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        # Определяем, является ли запрос JSON
        is_json = request.is_json or request.content_type == 'application/json'
        
        if is_json:
            data = request.get_json() or {}
        else:
            data = request.form
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        remember = bool(data.get('remember', False))
        
        if not username or not password:
            error = 'Введите имя пользователя и пароль'
            if is_json:
                return jsonify({'error': error}), 400
            flash(error, 'error')
            return render_template('login.html')
        
        # Поиск пользователя по username или email
        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            if is_json:
                return jsonify(user.to_dict()), 200
            else:
                flash(f'Добро пожаловать, {user.username}!', 'success')
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            error = 'Неверное имя пользователя или пароль'
            if is_json:
                return jsonify({'error': error}), 401
            flash(error, 'error')
            return render_template('login.html')
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Выход из системы"""
    logout_user()
    flash('Вы успешно вышли из системы', 'info')
    return redirect(url_for('login'))


# ==================== ГЛАВНАЯ СТРАНИЦА ====================

@app.route('/')
@login_required
def index():
    """Главная страница - список проектов пользователя"""
    projects = Project.query.filter_by(created_by=current_user.id).order_by(Project.created_at.desc()).all()
    return render_template('index.html', projects=projects)


# ==================== ПРОЕКТЫ ====================

@app.route('/projects', methods=['GET'])
@login_required
def get_projects():
    """Получить список всех проектов пользователя (JSON)"""
    projects = Project.query.filter_by(created_by=current_user.id).order_by(Project.created_at.desc()).all()
    return jsonify([project.to_dict() for project in projects])


@app.route('/projects', methods=['POST'])
@login_required
def create_project():
    """Создать новый проект"""
    data = request.get_json() or request.form
    
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    
    if not name:
        return jsonify({'error': 'Название проекта обязательно'}), 400
    
    # Проверка на дубликаты (только для текущего пользователя)
    existing = Project.query.filter_by(name=name, created_by=current_user.id).first()
    if existing:
        return jsonify({'error': 'Проект с таким названием уже существует'}), 400
    
    project = Project(
        name=name,
        description=description,
        created_by=current_user.id,
        updated_by=current_user.id
    )
    db.session.add(project)
    db.session.commit()
    
    if request.is_json:
        return jsonify(project.to_dict()), 201
    else:
        flash('Проект успешно создан', 'success')
        return redirect(url_for('index'))


@app.route('/projects/<int:project_id>', methods=['GET'])
@login_required
def get_project(project_id):
    """Получить проект по ID"""
    project = Project.query.get_or_404(project_id)
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        flash('У вас нет доступа к этому проекту', 'error')
        return redirect(url_for('index'))
    
    if request.is_json or request.args.get('format') == 'json':
        return jsonify(project.to_dict())
    
    return render_template('project_detail.html', project=project)


@app.route('/projects/<int:project_id>', methods=['PUT'])
@login_required
def update_project(project_id):
    """Обновить проект"""
    project = Project.query.get_or_404(project_id)
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        return jsonify({'error': 'У вас нет доступа к этому проекту'}), 403
    
    data = request.get_json()
    
    if 'name' in data:
        name = data['name'].strip()
        if not name:
            return jsonify({'error': 'Название проекта не может быть пустым'}), 400
        # Проверка на дубликаты (кроме текущего проекта)
        existing = Project.query.filter_by(name=name, created_by=current_user.id).filter(Project.id != project_id).first()
        if existing:
            return jsonify({'error': 'Проект с таким названием уже существует'}), 400
        project.name = name
    
    if 'description' in data:
        project.description = data['description'].strip()
    
    project.updated_by = current_user.id
    project.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(project.to_dict())


@app.route('/projects/<int:project_id>', methods=['DELETE'])
@login_required
def delete_project(project_id):
    """Удалить проект"""
    project = Project.query.get_or_404(project_id)
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        return jsonify({'error': 'У вас нет доступа к этому проекту'}), 403
    
    db.session.delete(project)
    db.session.commit()
    
    return jsonify({'message': 'Проект успешно удален'}), 200


# ==================== ЗАДАЧИ ====================

@app.route('/projects/<int:project_id>/tasks', methods=['GET'])
@login_required
def get_tasks(project_id):
    """Получить все задачи проекта"""
    project = Project.query.get_or_404(project_id)
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        flash('У вас нет доступа к этому проекту', 'error')
        return redirect(url_for('index'))
    
    tasks = Task.query.filter_by(project_id=project_id).order_by(Task.created_at.desc()).all()
    
    if request.is_json or request.args.get('format') == 'json':
        return jsonify([task.to_dict() for task in tasks])
    
    return render_template('tasks.html', project=project, tasks=tasks, today=date.today())


@app.route('/projects/<int:project_id>/tasks', methods=['POST'])
@login_required
def create_task(project_id):
    """Создать новую задачу"""
    project = Project.query.get_or_404(project_id)
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        return jsonify({'error': 'У вас нет доступа к этому проекту'}), 403
    
    data = request.get_json() or request.form
    
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    status = data.get('status', 'todo')
    priority = data.get('priority', 'medium')
    due_date_str = data.get('due_date')
    assigned_to = data.get('assigned_to')
    
    if not title:
        return jsonify({'error': 'Название задачи обязательно'}), 400
    
    # Валидация статуса
    if status not in ['todo', 'in_progress', 'done']:
        status = 'todo'
    
    # Валидация приоритета
    if priority not in ['low', 'medium', 'high']:
        priority = 'medium'
    
    # Парсинг даты
    due_date = None
    if due_date_str:
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass
    
    # Валидация assigned_to
    assigned_user_id = None
    if assigned_to:
        try:
            assigned_user_id = int(assigned_to)
            # Проверка существования пользователя
            if not User.query.get(assigned_user_id):
                assigned_user_id = None
        except (ValueError, TypeError):
            assigned_user_id = None
    
    task = Task(
        title=title,
        description=description,
        status=status,
        priority=priority,
        due_date=due_date,
        project_id=project_id,
        created_by=current_user.id,
        updated_by=current_user.id,
        assigned_to=assigned_user_id
    )
    
    db.session.add(task)
    db.session.commit()
    
    if request.is_json:
        return jsonify(task.to_dict()), 201
    else:
        flash('Задача успешно создана', 'success')
        return redirect(url_for('get_tasks', project_id=project_id))


@app.route('/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task(task_id):
    """Получить задачу по ID"""
    task = Task.query.get_or_404(task_id)
    project = task.project
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        flash('У вас нет доступа к этой задаче', 'error')
        return redirect(url_for('index'))
    
    if request.is_json or request.args.get('format') == 'json':
        return jsonify(task.to_dict())
    
    return render_template('task_detail.html', task=task)


@app.route('/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    """Обновить задачу"""
    task = Task.query.get_or_404(task_id)
    project = task.project
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        return jsonify({'error': 'У вас нет доступа к этой задаче'}), 403
    
    data = request.get_json()
    
    if 'title' in data:
        title = data['title'].strip()
        if not title:
            return jsonify({'error': 'Название задачи не может быть пустым'}), 400
        task.title = title
    
    if 'description' in data:
        task.description = data['description'].strip()
    
    if 'status' in data:
        status = data['status']
        if status in ['todo', 'in_progress', 'done']:
            task.status = status
    
    if 'priority' in data:
        priority = data['priority']
        if priority in ['low', 'medium', 'high']:
            task.priority = priority
    
    if 'due_date' in data:
        due_date_str = data['due_date']
        if due_date_str:
            try:
                task.due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        else:
            task.due_date = None
    
    if 'assigned_to' in data:
        assigned_to = data['assigned_to']
        if assigned_to:
            try:
                assigned_user_id = int(assigned_to)
                if User.query.get(assigned_user_id):
                    task.assigned_to = assigned_user_id
                else:
                    task.assigned_to = None
            except (ValueError, TypeError):
                task.assigned_to = None
        else:
            task.assigned_to = None
    
    task.updated_by = current_user.id
    task.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(task.to_dict())


@app.route('/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    """Удалить задачу"""
    task = Task.query.get_or_404(task_id)
    project = task.project
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        return jsonify({'error': 'У вас нет доступа к этой задаче'}), 403
    
    project_id = task.project_id
    db.session.delete(task)
    db.session.commit()
    
    return jsonify({'message': 'Задача успешно удалена'}), 200


@app.route('/tasks/<int:task_id>/move', methods=['POST'])
@login_required
def move_task(task_id):
    """Переместить задачу в другой статус"""
    task = Task.query.get_or_404(task_id)
    project = task.project
    
    # Проверка прав доступа
    if project.created_by != current_user.id:
        return jsonify({'error': 'У вас нет доступа к этой задаче'}), 403
    
    data = request.get_json()
    
    new_status = data.get('status')
    if new_status not in ['todo', 'in_progress', 'done']:
        return jsonify({'error': 'Недопустимый статус'}), 400
    
    task.status = new_status
    task.updated_by = current_user.id
    task.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify(task.to_dict())


# ==================== ПОЛЬЗОВАТЕЛИ ====================

@app.route('/users', methods=['GET'])
@login_required
def get_users():
    """Получить список всех пользователей (для назначения задач)"""
    users = User.query.order_by(User.username).all()
    return jsonify([user.to_dict() for user in users])


# ==================== ОБРАБОТКА ОШИБОК ====================

@app.errorhandler(404)
def not_found(error):
    """Обработка ошибки 404"""
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({'error': 'Ресурс не найден'}), 404
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Обработка ошибки 500"""
    db.session.rollback()
    if request.is_json or request.path.startswith('/api/'):
        return jsonify({'error': 'Внутренняя ошибка сервера'}), 500
    return render_template('500.html'), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
