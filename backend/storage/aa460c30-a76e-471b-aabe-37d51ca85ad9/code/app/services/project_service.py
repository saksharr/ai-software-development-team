from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Project

engine = create_engine('sqlite:///database.db')
Session = sessionmaker(bind=engine)

def get_project(project_id):
    if project_id is None:
        return None
    session = Session()
    project = session.query(Project).filter_by(id=project_id).first()
    session.close()
    return project