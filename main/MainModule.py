"""Menu-driven entry point for the Telehealth Appointment and e-Prescription Platform."""
from dataclasses import asdict, is_dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pprint import pformat

from dao.SqlClinicDAO import SqlClinicDAO
from entity.Appointment import Appointment
from entity.Doctor import Doctor
from entity.Invoice import Invoice
from entity.Patient import Patient
from entity.PatientAllergy import PatientAllergy
from entity.PrescriptionMedicine import PrescriptionMedicine
from entity.Speciality import Speciality
from exception.Errors import TelehealthError
from mongodb.ActivityLogRepository import ActivityLogRepository
from mongodb.ActivityLogService import ActivityLogService
from mongodb.MongoDBConnection import MongoDBConnection
from service.ClinicService import ClinicService
from util.ConfigReader import ConfigReader
from util.Database import Database


def ask_int(label):
    while True:
        try:
            return int(input(f"{label}: ").strip())
        except ValueError:
            print("Enter a whole number.")


def ask_decimal(label):
    while True:
        try:
            return Decimal(input(f"{label}: ").strip())
        except (InvalidOperation, ValueError):
            print("Enter a valid amount.")


def ask_text(label, optional=False):
    value = input(f"{label}{' (optional)' if optional else ''}: ").strip()
    if not value and not optional:
        print("This value is required.")
        return ask_text(label, optional)
    return value or None


def ask_date(label):
    while True:
        try:
            return datetime.strptime(input(f"{label} (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
        except ValueError:
            print("Use YYYY-MM-DD.")


def ask_datetime(label):
    while True:
        try:
            return datetime.fromisoformat(input(f"{label} (YYYY-MM-DD HH:MM): ").strip())
        except ValueError:
            print("Use YYYY-MM-DD HH:MM, for example 2026-12-15 09:30.")


def display(value):
    if value is None:
        print("No record found.")
    elif is_dataclass(value):
        print(pformat(asdict(value), sort_dicts=False))
    else:
        print(pformat(value, sort_dicts=False))


def display_many(rows):
    if not rows:
        print("No records found.")
        return
    for row in rows:
        display(row)
        print("-" * 45)


def do_logged(activity, action, operation, key, performer, details):
    try:
        result = activity.run_and_log(action, operation, key, performer, details)
        print("Operation completed and logged.")
        display(result)
    except Exception as error:
        print(f"Operation failed: {error}")


def patient_menu(service, dao, activity, performer):
    while True:
        print("\nPatient Operations\n1. Register patient\n2. List patients\n3. Record patient medicine allergy\n0. Back")
        choice = input("Select: ").strip()
        if choice == "0":
            return
        if choice == "1":
            record = Patient(None, ask_text("First name"), ask_text("Last name"), ask_text("Gender (Male/Female/Other)"), ask_date("Date of birth"), ask_text("Phone"), ask_text("Email"), ask_text("Address", True))
            do_logged(activity, lambda: service.register_patient(record), "PATIENT_REGISTERED", lambda r: r.patient_id, performer, lambda r: {"patient_id": r.patient_id})
        elif choice == "2":
            display_many(dao.list_patients())
        elif choice == "3":
            allergy = PatientAllergy(ask_int("Patient ID"), ask_int("Medicine ID"), ask_text("Allergy description", True))
            do_logged(activity, lambda: service.record_patient_allergy(allergy), "PATIENT_ALLERGY_RECORDED", lambda r: r.patient_id, performer, lambda r: {"patient_id": r.patient_id, "medicine_id": r.medicine_id})
        else:
            print("Choose one of the listed options.")


def doctor_menu(service, dao, activity, performer):
    while True:
        print("\nDoctor Operations\n1. Register doctor\n2. List doctors\n3. Assign speciality to doctor\n0. Back")
        choice = input("Select: ").strip()
        if choice == "0":
            return
        if choice == "1":
            doctor = Doctor(None, ask_text("First name"), ask_text("Last name"), ask_text("Qualification"), ask_text("License number"), ask_text("Phone"), ask_text("Email"), ask_decimal("Consultation fee"))
            do_logged(activity, lambda: service.register_doctor(doctor), "DOCTOR_REGISTERED", lambda r: r.doctor_id, performer, lambda r: {"doctor_id": r.doctor_id})
        elif choice == "2":
            display_many(dao.list_doctors())
        elif choice == "3":
            doctor_id = ask_int("Doctor ID")
            speciality_id = ask_int("Speciality ID")
            do_logged(activity, lambda: service.assign_speciality(doctor_id, speciality_id), "DOCTOR_SPECIALITY_ASSIGNED", doctor_id, performer, {"doctor_id": doctor_id, "speciality_id": speciality_id})
        else:
            print("Choose one of the listed options.")


def speciality_menu(service, dao, activity, performer):
    while True:
        print("\nSpeciality Operations\n1. Add speciality\n2. List specialities\n0. Back")
        choice = input("Select: ").strip()
        if choice == "0":
            return
        if choice == "1":
            speciality = Speciality(None, ask_text("Speciality name"), ask_text("Description", True))
            do_logged(activity, lambda: service.create_speciality(speciality), "SPECIALITY_CREATED", lambda r: r.speciality_id, performer, lambda r: {"speciality_id": r.speciality_id})
        elif choice == "2":
            display_many(dao.list_specialities())
        else:
            print("Choose one of the listed options.")


def appointment_menu(service, dao, activity, performer):
    while True:
        print("\nAppointment Operations\n1. Book appointment\n2. Reschedule appointment\n3. Cancel appointment\n4. Complete consultation\n5. List appointments\n0. Back")
        choice = input("Select: ").strip()
        if choice == "0":
            return
        if choice == "1":
            patient_id = ask_int("Patient ID")
            doctor_id = ask_int("Doctor ID")
            speciality_id = ask_int("Speciality ID")
            start, end = ask_datetime("Start time"), ask_datetime("End time")
            kind = (ask_text("Appointment type (Regular/FollowUp)") or "Regular").strip()
            parent_id = ask_int("Completed appointment ID for follow-up") if kind == "FollowUp" else None
            appointment = Appointment(None, patient_id, doctor_id, speciality_id, start, end, "Booked", kind, parent_id)
            do_logged(activity, lambda: service.book_appointment(appointment), "APPOINTMENT_BOOKED", lambda r: r.appointment_id, performer, lambda r: {"appointment_id": r.appointment_id, "patient_id": r.patient_id, "doctor_id": r.doctor_id})
        elif choice == "2":
            appointment_id = ask_int("Appointment ID")
            start, end = ask_datetime("New start time"), ask_datetime("New end time")
            do_logged(activity, lambda: service.reschedule_appointment(appointment_id, start, end), "APPOINTMENT_RESCHEDULED", lambda r: r.appointment_id, performer, lambda r: {"appointment_id": r.appointment_id})
        elif choice == "3":
            appointment_id = ask_int("Appointment ID")
            do_logged(activity, lambda: service.cancel_appointment(appointment_id), "APPOINTMENT_CANCELLED", lambda r: r.appointment_id, performer, lambda r: {"appointment_id": r.appointment_id, "cancellation_fee": str(r.cancellation_fee)})
        elif choice == "4":
            appointment_id = ask_int("Appointment ID")
            notes = ask_text("Consultation notes", True)
            do_logged(activity, lambda: service.complete_consultation(appointment_id, notes), "CONSULTATION_COMPLETED", lambda r: r.appointment_id, performer, lambda r: {"appointment_id": r.appointment_id})
        elif choice == "5":
            display_many(dao.list_appointments())
        else:
            print("Choose one of the listed options.")


def prescription_menu(service, dao, activity, performer):
    while True:
        print("\nPrescription Operations\n1. Create prescription and add medicines\n2. List active medicines\n0. Back")
        choice = input("Select: ").strip()
        if choice == "0":
            return
        if choice == "1":
            appointment_id = ask_int("Completed appointment ID")
            notes = ask_text("Prescription notes", True)
            display_many(dao.list_medicines())
            medicines = []
            while True:
                medicine_id = ask_int("Medicine ID (0 to finish)")
                if medicine_id == 0:
                    break
                medicines.append(PrescriptionMedicine(0, medicine_id, ask_text("Dosage"), ask_text("Frequency"), ask_int("Duration in days"), ask_text("Instructions", True)))
            do_logged(activity, lambda: service.create_prescription(appointment_id, notes, medicines), "PRESCRIPTION_CREATED", lambda r: r.prescription_id, performer, lambda r: {"prescription_id": r.prescription_id, "appointment_id": r.appointment_id})
        elif choice == "2":
            display_many(dao.list_medicines())
        else:
            print("Choose one of the listed options.")


def invoice_menu(service, dao, activity, performer):
    while True:
        print("\nInvoice Operations\n1. Generate invoice for completed appointment\n2. List invoices\n3. Mark invoice paid\n0. Back")
        choice = input("Select: ").strip()
        if choice == "0":
            return
        if choice == "1":
            appointment_id = ask_int("Appointment ID")
            do_logged(activity, lambda: service.generate_invoice(appointment_id), "INVOICE_GENERATED", lambda r: r.invoice_id, performer, lambda r: {"invoice_id": r.invoice_id, "appointment_id": r.appointment_id, "total_amount": str(r.total_amount)})
        elif choice == "2":
            display_many(dao.list_invoices())
        elif choice == "3":
            invoice_id = ask_int("Invoice ID")
            do_logged(activity, lambda: service.mark_invoice_paid(invoice_id), "INVOICE_PAID", lambda r: r.invoice_id, performer, lambda r: {"invoice_id": r.invoice_id})
        else:
            print("Choose one of the listed options.")


def history_menu(service):
    patient_id = ask_int("Patient ID")
    display(service.patient_history(patient_id))


def report_menu(service):
    reports = {
        "1": ("Appointments per doctor per ISO week", "appointments_per_doctor_week"),
        "2": ("Most prescribed medicines", "most_prescribed_medicines"),
        "3": ("Revenue per speciality", "revenue_per_speciality"),
    }
    print("\nReports\n1. Appointments per doctor per week\n2. Most prescribed medicines\n3. Revenue per speciality\n0. Back")
    choice = input("Select: ").strip()
    if choice in reports:
        display_many(service.run_report(reports[choice][1]))


def activity_log_menu(repository):
    logs = repository.list_recent()
    if not logs:
        print("No activity entries yet.")
    for document in logs:
        document["_id"] = str(document["_id"])
        display(document)


def main():
    config = ConfigReader()
    database = Database(config)
    # Check SQL connectivity before accepting menu commands.
    connection = database.connect()
    connection.close()
    mongo = MongoDBConnection(config)
    try:
        mongo.verify_connection()
        dao = SqlClinicDAO(database)
        fee = config.getdecimal("business", "cancellation_fee_amount")
        service = ClinicService(dao, fee)
        activity_repo = ActivityLogRepository(mongo)
        activity = ActivityLogService(activity_repo)
        performer = ask_text("Performed by (operator name for activity history)")
        actions = {
            "1": ("Patient Operations", lambda: patient_menu(service, dao, activity, performer)),
            "2": ("Doctor Operations", lambda: doctor_menu(service, dao, activity, performer)),
            "3": ("Speciality Operations", lambda: speciality_menu(service, dao, activity, performer)),
            "4": ("Appointment Operations", lambda: appointment_menu(service, dao, activity, performer)),
            "5": ("Prescription Operations", lambda: prescription_menu(service, dao, activity, performer)),
            "6": ("Invoice Operations", lambda: invoice_menu(service, dao, activity, performer)),
            "7": ("Patient History", lambda: history_menu(service)),
            "8": ("Reports", lambda: report_menu(service)),
            "9": ("Activity Log", lambda: activity_log_menu(activity_repo)),
        }
        while True:
            print("\n=== Telehealth Appointment and e-Prescription ===")
            for key, (label, _) in actions.items():
                print(f"{key}. {label}")
            print("10. Exit")
            choice = input("Select: ").strip()
            if choice == "10":
                print("Goodbye.")
                return
            selected = actions.get(choice)
            if selected:
                try:
                    selected[1]()
                except TelehealthError as error:
                    print(f"Operation failed: {error}")
                except Exception as error:
                    print(f"Operation failed: {error}")
            else:
                print("Choose one of the listed options.")
    finally:
        mongo.close()


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nTelehealth application closed.")
    except Exception as error:
        print(f"Telehealth could not start: {error}")
