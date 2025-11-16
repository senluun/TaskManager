// Глобальные переменные
let currentProjectId = null;
let draggedTask = null;

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    initializeDragAndDrop();
    initializeModals();
    
    // Предотвращаем drag для кнопок внутри карточек задач
    document.querySelectorAll('.task-actions button').forEach(button => {
        button.addEventListener('dragstart', function(e) {
            e.preventDefault();
            e.stopPropagation();
            return false;
        });
    });
});

// ==================== МОДАЛЬНЫЕ ОКНА ====================

function initializeModals() {
    // Закрытие модального окна при клике вне его
    window.onclick = function(event) {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            if (event.target === modal) {
                closeModal(modal);
            }
        });
    };
}

function closeModal(modal) {
    modal.classList.remove('show');
    // Очистка формы
    const form = modal.querySelector('form');
    if (form) {
        form.reset();
        const hiddenInputs = form.querySelectorAll('input[type="hidden"]');
        hiddenInputs.forEach(input => {
            if (input.id !== 'projectId' && input.id !== 'taskId') {
                input.value = '';
            } else {
                input.value = '';
            }
        });
    }
}

// ==================== ПРОЕКТЫ ====================

function openCreateProjectModal() {
    const modal = document.getElementById('projectModal');
    document.getElementById('modalTitle').textContent = 'Создать проект';
    document.getElementById('projectId').value = '';
    document.getElementById('projectForm').reset();
    modal.classList.add('show');
}

function closeProjectModal() {
    const modal = document.getElementById('projectModal');
    closeModal(modal);
}

function editProject(projectId) {
    fetch(`/projects/${projectId}?format=json`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Ошибка загрузки проекта');
            }
            return response.json();
        })
        .then(project => {
            const modal = document.getElementById('projectModal');
            document.getElementById('modalTitle').textContent = 'Редактировать проект';
            document.getElementById('projectId').value = project.id;
            document.getElementById('projectName').value = project.name;
            document.getElementById('projectDescription').value = project.description || '';
            modal.classList.add('show');
        })
        .catch(error => {
            console.error('Ошибка при загрузке проекта:', error);
            alert('Не удалось загрузить данные проекта');
        });
}

function saveProject(event) {
    event.preventDefault();
    
    const form = event.target;
    const projectId = document.getElementById('projectId').value;
    const formData = {
        name: document.getElementById('projectName').value,
        description: document.getElementById('projectDescription').value
    };
    
    const url = projectId ? `/projects/${projectId}` : '/projects';
    const method = projectId ? 'PUT' : 'POST';
    
    fetch(url, {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData)
    })
    .then(response => {
        if (response.ok) {
            return response.json();
        }
        return response.json().then(err => Promise.reject(err));
    })
    .then(data => {
        closeProjectModal();
        location.reload(); // Перезагрузка страницы для обновления списка
    })
    .catch(error => {
        alert(error.error || 'Произошла ошибка при сохранении проекта');
    });
}

function deleteProject(projectId) {
    if (!confirm('Вы уверены, что хотите удалить этот проект? Все задачи в проекте также будут удалены.')) {
        return;
    }
    
    fetch(`/projects/${projectId}`, {
        method: 'DELETE'
    })
    .then(response => {
        if (response.ok) {
            location.reload();
        } else {
            return response.json().then(err => Promise.reject(err));
        }
    })
    .catch(error => {
        alert(error.error || 'Произошла ошибка при удалении проекта');
    });
}

// ==================== ЗАДАЧИ ====================

function openCreateTaskModal() {
    const modal = document.getElementById('taskModal');
    document.getElementById('taskModalTitle').textContent = 'Создать задачу';
    document.getElementById('taskId').value = '';
    document.getElementById('taskForm').reset();
    document.getElementById('taskStatus').value = 'todo';
    document.getElementById('taskPriority').value = 'medium';
    
    // Очистка полей назначения пользователя
    const assignedInput = document.getElementById('taskAssignedTo');
    const assignedIdInput = document.getElementById('taskAssignedToId');
    if (assignedInput) assignedInput.value = '';
    if (assignedIdInput) assignedIdInput.value = '';
    
    modal.classList.add('show');
}

function closeTaskModal() {
    const modal = document.getElementById('taskModal');
    closeModal(modal);
}

function editTask(taskId) {
    fetch(`/tasks/${taskId}?format=json`)
        .then(response => response.json())
        .then(task => {
            const modal = document.getElementById('taskModal');
            document.getElementById('taskModalTitle').textContent = 'Редактировать задачу';
            document.getElementById('taskId').value = task.id;
            document.getElementById('taskTitle').value = task.title;
            document.getElementById('taskDescription').value = task.description || '';
            document.getElementById('taskStatus').value = task.status;
            document.getElementById('taskPriority').value = task.priority;
            document.getElementById('taskDueDate').value = task.due_date || '';
            
            // Установка назначенного пользователя
            const assignedInput = document.getElementById('taskAssignedTo');
            const assignedIdInput = document.getElementById('taskAssignedToId');
            if (task.assignee_username && assignedInput) {
                assignedInput.value = task.assignee_username;
                if (assignedIdInput && task.assigned_to) {
                    assignedIdInput.value = task.assigned_to;
                }
            } else if (assignedInput) {
                assignedInput.value = '';
                if (assignedIdInput) {
                    assignedIdInput.value = '';
                }
            }
            
            modal.classList.add('show');
        })
        .catch(error => {
            console.error('Ошибка при загрузке задачи:', error);
            alert('Не удалось загрузить данные задачи');
        });
}

function saveTask(event) {
    event.preventDefault();
    
    const form = event.target;
    const taskId = document.getElementById('taskId').value;
    const projectId = typeof PROJECT_ID !== 'undefined' ? PROJECT_ID : currentProjectId;
    
    if (!projectId) {
        alert('Ошибка: не указан проект');
        return;
    }
    
    const assignedToId = document.getElementById('taskAssignedToId')?.value || null;
    
    const formData = {
        title: document.getElementById('taskTitle').value,
        description: document.getElementById('taskDescription').value,
        status: document.getElementById('taskStatus').value,
        priority: document.getElementById('taskPriority').value,
        due_date: document.getElementById('taskDueDate').value || null,
        assigned_to: assignedToId || null
    };
    
    const url = taskId ? `/tasks/${taskId}` : `/projects/${projectId}/tasks`;
    const method = taskId ? 'PUT' : 'POST';
    
    fetch(url, {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData)
    })
    .then(response => {
        if (response.ok) {
            return response.json();
        }
        return response.json().then(err => Promise.reject(err));
    })
    .then(data => {
        closeTaskModal();
        location.reload(); // Перезагрузка страницы для обновления списка
    })
    .catch(error => {
        alert(error.error || 'Произошла ошибка при сохранении задачи');
    });
}

function viewTask(taskId) {
    fetch(`/tasks/${taskId}?format=json`)
        .then(response => response.json())
        .then(task => {
            const modal = document.getElementById('viewTaskModal');
            const content = document.getElementById('viewTaskContent');
            const editBtn = document.getElementById('editTaskFromViewBtn');
            
            document.getElementById('viewTaskTitle').textContent = task.title;
            editBtn.dataset.taskId = task.id;
            
            // Форматирование даты
            let dueDateText = 'Не указан';
            if (task.due_date) {
                const date = new Date(task.due_date);
                dueDateText = date.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });
            }
            
            // Форматирование статуса
            const statusMap = {
                'todo': 'К выполнению',
                'in_progress': 'В работе',
                'done': 'Выполнено'
            };
            
            // Форматирование приоритета
            const priorityMap = {
                'low': '🟢 Низкий',
                'medium': '🟡 Средний',
                'high': '🔴 Высокий'
            };
            
            content.innerHTML = `
                <div class="view-task-field">
                    <label>Название:</label>
                    <div class="view-task-value">${escapeHtml(task.title)}</div>
                </div>
                <div class="view-task-field">
                    <label>Описание:</label>
                    <div class="view-task-value">${task.description ? escapeHtml(task.description) : '<em>Нет описания</em>'}</div>
                </div>
                <div class="view-task-row">
                    <div class="view-task-field">
                        <label>Статус:</label>
                        <div class="view-task-value">${statusMap[task.status] || task.status}</div>
                    </div>
                    <div class="view-task-field">
                        <label>Приоритет:</label>
                        <div class="view-task-value">${priorityMap[task.priority] || task.priority}</div>
                    </div>
                </div>
                <div class="view-task-row">
                    <div class="view-task-field">
                        <label>Срок выполнения:</label>
                        <div class="view-task-value">${dueDateText}</div>
                    </div>
                    <div class="view-task-field">
                        <label>Назначено:</label>
                        <div class="view-task-value">${task.assignee_username ? escapeHtml(task.assignee_username) : '<em>Не назначено</em>'}</div>
                    </div>
                </div>
                <div class="view-task-field">
                    <label>Создатель:</label>
                    <div class="view-task-value">${task.creator_username ? escapeHtml(task.creator_username) : 'Неизвестно'}</div>
                </div>
            `;
            
            modal.classList.add('show');
        })
        .catch(error => {
            console.error('Ошибка при загрузке задачи:', error);
            alert('Не удалось загрузить данные задачи');
        });
}

function closeViewTaskModal() {
    const modal = document.getElementById('viewTaskModal');
    closeModal(modal);
}

function editTaskFromView() {
    const taskId = document.getElementById('editTaskFromViewBtn').dataset.taskId;
    closeViewTaskModal();
    if (taskId) {
        editTask(taskId);
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function deleteTask(taskId) {
    if (!confirm('Вы уверены, что хотите удалить эту задачу?')) {
        return;
    }
    
    fetch(`/tasks/${taskId}`, {
        method: 'DELETE'
    })
    .then(response => {
        if (response.ok) {
            location.reload();
        } else {
            return response.json().then(err => Promise.reject(err));
        }
    })
    .catch(error => {
        alert(error.error || 'Произошла ошибка при удалении задачи');
    });
}

// ==================== DRAG AND DROP ====================

function initializeDragAndDrop() {
    const columns = document.querySelectorAll('.kanban-column');
    const taskCards = document.querySelectorAll('.task-card');
    
    columns.forEach(column => {
        column.addEventListener('dragover', handleDragOver);
        column.addEventListener('drop', handleDrop);
        column.addEventListener('dragleave', handleDragLeave);
    });
    
    taskCards.forEach(card => {
        card.addEventListener('dragstart', handleDragStart);
        card.addEventListener('dragend', handleDragEnd);
    });
}

function handleDragStart(event) {
    // Если drag начался с кнопки, отменяем
    if (event.target.tagName === 'BUTTON' || event.target.closest('button')) {
        event.preventDefault();
        return false;
    }
    
    // Находим ближайшую карточку задачи, даже если drag начался с дочернего элемента
    draggedTask = event.target.closest('.task-card');
    if (!draggedTask) {
        event.preventDefault();
        return false;
    }
    
    draggedTask.classList.add('dragging');
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/html', draggedTask.outerHTML);
    return true;
}

function handleDragEnd(event) {
    // Удаляем класс dragging со всех карточек задач
    document.querySelectorAll('.task-card.dragging').forEach(card => {
        card.classList.remove('dragging');
    });
    
    const columns = document.querySelectorAll('.kanban-column');
    columns.forEach(col => col.classList.remove('drag-over'));
    
    // НЕ сбрасываем draggedTask здесь, так как он нужен в handleDrop
    // draggedTask будет сброшен в handleDrop после обработки
}

function handleDragOver(event) {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
    const column = event.currentTarget;
    column.classList.add('drag-over');
}

function handleDragLeave(event) {
    event.currentTarget.classList.remove('drag-over');
}

function handleDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    const column = event.currentTarget;
    column.classList.remove('drag-over');
    
    if (!draggedTask) {
        console.error('draggedTask не установлена');
        return;
    }
    
    const newStatus = column.dataset.status;
    const taskId = draggedTask.dataset.taskId;
    
    if (!taskId || !newStatus) {
        console.error('Отсутствует taskId или newStatus', { taskId, newStatus });
        // Удаляем класс dragging даже при ошибке
        if (draggedTask) {
            draggedTask.classList.remove('dragging');
        }
        draggedTask = null;
        return;
    }
    
    // Проверяем, что задача не перемещается в ту же колонку
    const currentColumn = draggedTask.closest('.kanban-column');
    if (currentColumn && currentColumn.dataset.status === newStatus) {
        // Удаляем класс dragging
        draggedTask.classList.remove('dragging');
        draggedTask = null;
        return;
    }
    
    // Сохраняем ссылку на задачу перед асинхронным запросом
    const taskElement = draggedTask;
    const originalColumn = taskElement.closest('.kanban-column');
    
    // Обновление статуса задачи на сервере
    fetch(`/tasks/${taskId}/move`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status: newStatus })
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(err => {
                console.error('Ошибка сервера:', err);
                throw new Error(err.error || 'Ошибка при перемещении задачи');
            });
        }
        return response.json();
    })
    .then(data => {
        // Удаляем класс dragging перед перемещением
        if (taskElement) {
            taskElement.classList.remove('dragging');
        }
        
        // Перемещение карточки в новую колонку
        const taskList = column.querySelector('.task-list');
        if (taskList && taskElement) {
            taskList.appendChild(taskElement);
            
            // Обновление счетчиков
            updateTaskCounts();
        }
    })
    .catch(error => {
        console.error('Ошибка при перемещении задачи:', error);
        
        // Удаляем класс dragging даже при ошибке
        if (taskElement) {
            taskElement.classList.remove('dragging');
        }
        
        alert(error.message || 'Не удалось переместить задачу');
        // Перезагрузка страницы в случае ошибки
        location.reload();
    })
    .finally(() => {
        // Всегда сбрасываем draggedTask в конце
        draggedTask = null;
    });
}

function updateTaskCounts() {
    const columns = document.querySelectorAll('.kanban-column');
    columns.forEach(column => {
        const status = column.dataset.status;
        const count = column.querySelectorAll('.task-card').length;
        const countElement = document.getElementById(`count-${status}`);
        if (countElement) {
            countElement.textContent = count;
        }
    });
}

