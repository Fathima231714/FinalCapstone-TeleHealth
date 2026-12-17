# Telehealth Appointment and e-Prescription Platform

Python console capstone using the existing SQL Server `TelehealthDB`. SQL Server is the primary store; MongoDB is used only for one `activity_log` collection. The application has no login. It asks for an operator name solely to attribute activity events.

## Run

1. Start SQL Server Express (`.\SQLEXPRESS`) and Docker Desktop. If MongoDB is stopped, start the existing container with `docker start retail-mongodb`.
2. Open PowerShell in this folder:

   ```powershell
   cd C:\Users\USER\OneDrive\Documents\Telehealth_Appointment_Project
   ```

3. Install Python dependencies once:

   ```powershell
   py -m pip install -r requirements.txt
   ```

4. Check `config.ini`. SQL Server defaults to Windows Authentication at `.\SQLEXPRESS`, database `TelehealthDB`. MongoDB defaults to `mongodb://localhost:27017/`, database `TelehealthActivityDB`, collection `activity_log`. If your existing MongoDB collection is under another database or URI, set those values here. The program only references `activity_log`.
5. Start the console:

   ```powershell
   py -m main.MainModule
   ```

   Enter an operator name when asked; this is not a login. Select **10** to exit.

## Menu

1. Patient registration, list, and medicine allergy recording.
2. Doctor registration, list, and speciality assignment.
3. Add/list specialities.
4. Book, reschedule, cancel, complete, and list appointments.
5. Create a prescription with one or more medicines; list active medicines.
6. Generate invoices, list invoices, and mark invoices paid.
7. View a patient's appointment and prescription history.
8. Run the three SQL reports from the supplied report script.
9. View recent MongoDB activity events.
10. Exit.

The cancellation fee defaults to 300.00 because that amount appears in the supplied sample invoices; it is configurable in `config.ini`. Follow-up invoices are free when the follow-up appointment is within seven days of its completed parent appointment.

## Database notes

The project was matched to the live TelehealthDB catalog and the supplied SQL files. The live database is wider than the setup script for several text columns; service validation uses the script's narrower limits for fresh-install compatibility. Do not rerun the setup/sample-data SQL against the existing database. See [Database_Schema_Notes.md](docs/Database_Schema_Notes.md).

MongoDB logging happens after each successful SQL write. MongoDB creates the database and collection on the first activity insert if they do not already exist. Each document contains `operation_name`, `related_record_id`, `performed_by`, `timestamp`, and `details`. No patient names, contact information, or consultation notes are copied into activity documents.

## Tests

Unit tests mock the DAO interface and do not require SQL Server or MongoDB:

```powershell
py -m unittest discover -s tests -v
```

The tests cover booking overlaps, invalid patients/doctors, allergy prevention, cancellation/follow-up fees, prescription validation, and report routing.
