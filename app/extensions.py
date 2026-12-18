
import os

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


db = SQLAlchemy()

login_manager = LoginManager()
csrf = CSRFProtect()

# Rate limiting.
# memory:// is suitable for local development only.
# Production should use a shared Redis instance.
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=os.environ.get(
        "RATELIMIT_STORAGE_URI", "memory://"
    ),
    headers_enabled=True
)

login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to continue."
login_manager.login_message_category = "warning"

# Strong session protection.
login_manager.session_protection = "strong"
