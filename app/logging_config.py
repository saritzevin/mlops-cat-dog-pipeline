import logging
import json
import sys


class JsonFormatter(logging.Formatter):
    def format(self, record):
        if isinstance(record.msg, dict):
            log_record = record.msg
        else:
            log_record = {"message": record.getMessage()}

        log_record["level"] = record.levelname
        log_record["logger"] = record.name

        return json.dumps(log_record)


logger = logging.getLogger("mlops_pipeline")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())

logger.handlers = [handler]