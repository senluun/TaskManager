"""
Автоматизированные тесты для приложения
"""
import pytest
import json
from datetime import datetime, date
from app import app, db
from models import Project, Task, User


@pytest.fixture
def client():
    """Создание тестового клиента"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.drop_all()


@pytest.fixture
def test_user():
    """Создание тестового пользователя"""
    user = User(username='testuser', email='test@example.com', full_name='Test User')
    user.set_password('testpass123')
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def logged_in_client(client, test_user):
    """Клиент с авторизованным пользователем"""
    # Вход через POST запрос
    client.post('/login',
               json={'username': 'testuser', 'password': 'testpass123'},
               follow_redirects=True)
    return client


@pytest.fixture
def sample_project(test_user):
    """Создание тестового проекта"""
    project = Project(
        name='Тестовый проект',
        description='Описание тестового проекта',
        created_by=test_user.id,
        updated_by=test_user.id
    )
    db.session.add(project)
    db.session.commit()
    return project


@pytest.fixture
def sample_task(test_user, sample_project):
    """Создание тестовой задачи"""
    task = Task(
        title='Тестовая задача',
        description='Описание задачи',
        status='todo',
        priority='medium',
        project_id=sample_project.id,
        created_by=test_user.id,
        updated_by=test_user.id
    )
    db.session.add(task)
    db.session.commit()
    return task


# ==================== ТЕСТЫ АВТОРИЗАЦИИ ====================

class TestAuth:
    """Тесты для авторизации"""
    
    def test_register(self, client):
        """Тест регистрации нового пользователя"""
        response = client.post('/register',
                             json={
                                 'username': 'newuser',
                                 'email': 'newuser@example.com',
                                 'password': 'password123',
                                 'full_name': 'New User'
                             })
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['username'] == 'newuser'
        assert data['email'] == 'newuser@example.com'
    
    def test_register_duplicate_username(self, client, test_user):
        """Тест регистрации с дублирующимся именем пользователя"""
        response = client.post('/register',
                             json={
                                 'username': 'testuser',
                                 'email': 'different@example.com',
                                 'password': 'password123'
                             })
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_register_duplicate_email(self, client, test_user):
        """Тест регистрации с дублирующимся email"""
        response = client.post('/register',
                             json={
                                 'username': 'different',
                                 'email': 'test@example.com',
                                 'password': 'password123'
                             })
        assert response.status_code == 400
    
    def test_login(self, client, test_user):
        """Тест входа в систему"""
        response = client.post('/login',
                             json={
                                 'username': 'testuser',
                                 'password': 'testpass123'
                             })
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['username'] == 'testuser'
    
    def test_login_wrong_password(self, client, test_user):
        """Тест входа с неверным паролем"""
        response = client.post('/login',
                             json={
                                 'username': 'testuser',
                                 'password': 'wrongpass'
                             })
        assert response.status_code == 401
    
    def test_logout(self, logged_in_client):
        """Тест выхода из системы"""
        response = logged_in_client.get('/logout', follow_redirects=True)
        assert response.status_code == 200


# ==================== ТЕСТЫ ПРОЕКТОВ ====================

class TestProjects:
    """Тесты для работы с проектами"""
    
    def test_get_projects_requires_auth(self, client):
        """Тест что получение проектов требует авторизации"""
        response = client.get('/projects')
        assert response.status_code == 302  # Редирект на страницу входа
    
    def test_get_projects_empty(self, logged_in_client, test_user):
        """Тест получения пустого списка проектов"""
        response = logged_in_client.get('/projects')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, list)
        assert len(data) == 0
    
    def test_create_project(self, logged_in_client, test_user):
        """Тест создания проекта"""
        response = logged_in_client.post('/projects',
                                        json={'name': 'Новый проект', 'description': 'Описание'})
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['name'] == 'Новый проект'
        assert data['description'] == 'Описание'
        assert data['created_by'] == test_user.id
        assert 'id' in data
    
    def test_create_project_no_name(self, logged_in_client):
        """Тест создания проекта без названия"""
        response = logged_in_client.post('/projects', json={'description': 'Описание'})
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_get_project(self, logged_in_client, sample_project):
        """Тест получения проекта по ID"""
        response = logged_in_client.get(f'/projects/{sample_project.id}')
        assert response.status_code == 200
    
    def test_get_project_not_found(self, logged_in_client):
        """Тест получения несуществующего проекта"""
        response = logged_in_client.get('/projects/999')
        assert response.status_code == 404
    
    def test_update_project(self, logged_in_client, test_user, sample_project):
        """Тест обновления проекта"""
        response = logged_in_client.put(f'/projects/{sample_project.id}',
                                       json={'name': 'Обновленное название', 'description': 'Новое описание'})
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['name'] == 'Обновленное название'
        assert data['description'] == 'Новое описание'
        assert data['updated_by'] == test_user.id
    
    def test_delete_project(self, logged_in_client, sample_project):
        """Тест удаления проекта"""
        response = logged_in_client.delete(f'/projects/{sample_project.id}')
        assert response.status_code == 200
        # Проверка, что проект удален
        project = Project.query.get(sample_project.id)
        assert project is None


# ==================== ТЕСТЫ ЗАДАЧ ====================

class TestTasks:
    """Тесты для работы с задачами"""
    
    def test_create_task(self, logged_in_client, test_user, sample_project):
        """Тест создания задачи"""
        response = logged_in_client.post(f'/projects/{sample_project.id}/tasks',
                                        json={
                                            'title': 'Новая задача',
                                            'description': 'Описание задачи',
                                            'status': 'todo',
                                            'priority': 'high'
                                        })
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['title'] == 'Новая задача'
        assert data['status'] == 'todo'
        assert data['priority'] == 'high'
        assert data['project_id'] == sample_project.id
        assert data['created_by'] == test_user.id
    
    def test_create_task_no_title(self, logged_in_client, sample_project):
        """Тест создания задачи без названия"""
        response = logged_in_client.post(f'/projects/{sample_project.id}/tasks',
                                        json={'description': 'Описание'})
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_get_tasks(self, logged_in_client, sample_project, sample_task):
        """Тест получения списка задач проекта"""
        response = logged_in_client.get(f'/projects/{sample_project.id}/tasks?format=json')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]['id'] == sample_task.id
    
    def test_get_task(self, logged_in_client, sample_task):
        """Тест получения задачи по ID"""
        response = logged_in_client.get(f'/tasks/{sample_task.id}?format=json')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['id'] == sample_task.id
        assert data['title'] == sample_task.title
    
    def test_update_task(self, logged_in_client, test_user, sample_task):
        """Тест обновления задачи"""
        response = logged_in_client.put(f'/tasks/{sample_task.id}',
                                      json={'title': 'Обновленное название', 'status': 'in_progress'})
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['title'] == 'Обновленное название'
        assert data['status'] == 'in_progress'
        assert data['updated_by'] == test_user.id
    
    def test_move_task(self, logged_in_client, test_user, sample_task):
        """Тест перемещения задачи в другой статус"""
        response = logged_in_client.post(f'/tasks/{sample_task.id}/move',
                                        json={'status': 'done'})
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'done'
        assert data['updated_by'] == test_user.id
    
    def test_delete_task(self, logged_in_client, sample_task):
        """Тест удаления задачи"""
        task_id = sample_task.id
        response = logged_in_client.delete(f'/tasks/{task_id}')
        assert response.status_code == 200
        # Проверка, что задача удалена
        task = Task.query.get(task_id)
        assert task is None


# ==================== ИНТЕГРАЦИОННЫЕ ТЕСТЫ ====================

class TestIntegration:
    """Интеграционные тесты"""
    
    def test_full_workflow(self, logged_in_client, test_user):
        """Тест полного цикла работы: создание проекта -> создание задачи -> обновление -> удаление"""
        # Создание проекта
        response = logged_in_client.post('/projects',
                                        json={'name': 'Проект для теста', 'description': 'Описание'})
        assert response.status_code == 201
        project_data = json.loads(response.data)
        project_id = project_data['id']
        
        # Создание задачи
        response = logged_in_client.post(f'/projects/{project_id}/tasks',
                                        json={'title': 'Задача 1', 'status': 'todo'})
        assert response.status_code == 201
        task_data = json.loads(response.data)
        task_id = task_data['id']
        
        # Обновление задачи
        response = logged_in_client.put(f'/tasks/{task_id}',
                                       json={'status': 'in_progress'})
        assert response.status_code == 200
        
        # Перемещение задачи
        response = logged_in_client.post(f'/tasks/{task_id}/move',
                                        json={'status': 'done'})
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'done'
        
        # Удаление задачи
        response = logged_in_client.delete(f'/tasks/{task_id}')
        assert response.status_code == 200
        
        # Удаление проекта
        response = logged_in_client.delete(f'/projects/{project_id}')
        assert response.status_code == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
