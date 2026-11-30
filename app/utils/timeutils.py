import os
from datetime import datetime
from zoneinfo import ZoneInfo

APP_TZ = ZoneInfo(os.environ.get('APP_TIMEZONE', 'Asia/Kolkata'))


def now():
    return datetime.now(APP_TZ).replace(tzinfo=None)


utcnow = now 