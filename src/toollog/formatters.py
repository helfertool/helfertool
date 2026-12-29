import json
import logging

from datetime import datetime, timezone

from .utils import get_extras_with_replacement


class TextFormatter(logging.Formatter):
    """
    Customer formatter that outputs log lines like this:

    INFO user created (user="hertle" added_user="foo")
    """

    def format(self, record):
        if not hasattr(record, "extras"):
            extras = get_extras_with_replacement(record)
            extras = ['{}="{}"'.format(k, v) for k, v in extras.items()]
            extras = " ".join(extras)

            setattr(record, "extras", extras)

        return super().format(record)


class JsonFormatter(logging.Formatter):
    """
    Formatter that outputs one JSON object per line:

    {"time": "2026-01-01T12:00:00.000+00:00", "level": "INFO", "logger": "helfertool.account",
     "message": "user created", "user": "hertle", "added_user": "foo"}
    """

    def format(self, record):
        data = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # do not overwrite the attributes from above
        for key, value in get_extras_with_replacement(record).items():
            data.setdefault(key, value)

        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)

        # objects that are not supported by JSON are converted to strings
        return json.dumps(data, default=str, ensure_ascii=False)
