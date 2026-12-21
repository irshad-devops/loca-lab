import os

# --------------------------------------------------
# 1. Superset security
# --------------------------------------------------

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]

# --------------------------------------------------
# 2. Local PostgreSQL metadata database
# --------------------------------------------------

SQLALCHEMY_DATABASE_URI = os.environ["SUPERSET_DB_CONN"]

# --------------------------------------------------
# 3. Application security
# --------------------------------------------------

WTF_CSRF_ENABLED = True
TALISMAN_ENABLED = False
