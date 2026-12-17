"""pyodbc connection factory for SQL Server Windows Authentication."""
import pyodbc


class Database:
    def __init__(self, config):
        self.driver = config.get("sqlserver", "driver")
        self.server = config.get("sqlserver", "server")
        self.database = config.get("sqlserver", "database")
        self.trusted_connection = config.get("sqlserver", "trusted_connection", "yes")
        self.trust_server_certificate = config.get("sqlserver", "trust_server_certificate", "yes")
        self.timeout = config.getint("sqlserver", "timeout_seconds", 5)

    @property
    def connection_string(self):
        return (
            f"DRIVER={{{self.driver}}};SERVER={self.server};DATABASE={self.database};"
            f"Trusted_Connection={self.trusted_connection};"
            f"TrustServerCertificate={self.trust_server_certificate}"
        )

    def connect(self):
        return pyodbc.connect(self.connection_string, timeout=self.timeout)
