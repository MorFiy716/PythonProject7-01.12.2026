from models import db, Task, Project, User

class TaskRepository:
    @staticmethod
    def get_all_filtered(status=None, assignee_id=None):
        query = Task.query
        if status:
            query = query.filter(Task.status == status)
        if assignee_id:
            query = query.filter(Task.assignee_id == assignee_id)
        return query

    @staticmethod
    def get_by_id(task_id):
        return Task.query.get(task_id)

    @staticmethod
    def update_status(task, new_status):
        task.status = new_status
        db.session.commit()
        return task

class ProjectRepository:
    @staticmethod
    def get_all():
        return Project.query