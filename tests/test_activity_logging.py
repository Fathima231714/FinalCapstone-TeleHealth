import unittest
from datetime import datetime
from unittest.mock import Mock

from exception.Errors import MongoLoggingError
from mongodb.ActivityLogService import ActivityLogService


class TestActivityLogging(unittest.TestCase):
    def setUp(self):
        self.repository = Mock()
        self.now = datetime(2026, 12, 7, 10, 0)
        self.service = ActivityLogService(self.repository, clock=lambda: self.now)

    def test_successful_operation_inserts_expected_activity_document(self):
        record = Mock(appointment_id=51)
        result = self.service.run_and_log(lambda: record, "APPOINTMENT_BOOKED", lambda value: value.appointment_id, "Operator", lambda value: {"appointment_id": value.appointment_id})
        self.assertIs(result, record)
        document = self.repository.insert.call_args.args[0]
        self.assertEqual(document["operation_name"], "APPOINTMENT_BOOKED")
        self.assertEqual(document["related_record_id"], 51)
        self.assertEqual(document["performed_by"], "Operator")
        self.assertEqual(document["timestamp"], self.now)
        self.assertEqual(document["details"], {"appointment_id": 51})
        self.assertEqual(set(document), {"operation_name", "related_record_id", "performed_by", "timestamp", "details"})

    def test_failed_business_operation_is_not_logged(self):
        def failure():
            raise RuntimeError("SQL transaction rolled back")
        with self.assertRaisesRegex(RuntimeError, "rolled back"):
            self.service.run_and_log(failure, "APPOINTMENT_BOOKED", 51, "Operator", {})
        self.repository.insert.assert_not_called()

    def test_mongo_failure_reports_that_business_operation_already_ran(self):
        self.repository.insert.side_effect = ConnectionError("Mongo is offline")
        with self.assertRaises(MongoLoggingError):
            self.service.run_and_log(lambda: Mock(appointment_id=51), "APPOINTMENT_BOOKED", lambda row: row.appointment_id, "Operator", {})


if __name__ == "__main__":
    unittest.main()
