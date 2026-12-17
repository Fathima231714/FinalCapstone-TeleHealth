# Telehealth automated test execution

- Runner: Python `unittest`
- Command: `py -B -m unittest discover -s tests -v`
- Result: **36 tests passed, 0 failures, 0 errors**
- Tests use mocked DAO/repository dependencies; they do not write to TelehealthDB or MongoDB.
- The service and console modules import successfully, and `SqlClinicDAO` satisfies its abstract DAO interface.
- A read-only SQL connection check returned `TelehealthDB`.
- MongoDB could not be pinged during the final check because the local Docker container was stopped. No activity documents were written; start Docker and configure the Telehealth MongoDB address before running the console application.

Run the tests again from the project folder:

```powershell
py -m unittest discover -s tests -v
```
