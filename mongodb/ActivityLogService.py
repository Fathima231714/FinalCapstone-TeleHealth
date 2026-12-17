from collections.abc import Mapping
from datetime import datetime
from exception.Errors import MongoLoggingError


class ActivityLogService:
    def __init__(self, repository, clock=None):
        self.repository = repository
        self.clock = clock or datetime.now

    def log_success(self, operation_name, related_record_id, performed_by, details):
        if not operation_name or not related_record_id or not performed_by or not isinstance(details, Mapping):
            raise ValueError("Activity requires an operation, record ID, operator, and details dictionary.")
        document = {
            "operation_name": str(operation_name),
            "related_record_id": related_record_id,
            "performed_by": str(performed_by),
            "timestamp": self.clock(),
            "details": dict(details),
        }
        try:
            self.repository.insert(document)
        except Exception as error:
            raise MongoLoggingError(f"Business change committed, but MongoDB activity logging failed: {error}") from error
        return document

    def run_and_log(self, action, operation_name, record_id, performed_by, details):
        result = action()
        key = record_id(result) if callable(record_id) else record_id
        data = details(result) if callable(details) else details
        self.log_success(operation_name, key, performed_by, data)
        return result
