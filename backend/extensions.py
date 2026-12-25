from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

# Расширения создаются без приложения и подключаются в фабрике через init_app()
db = SQLAlchemy()
cors = CORS()
migrate = Migrate()
