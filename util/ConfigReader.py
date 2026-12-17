"""Read project-local settings from config.ini."""
from configparser import ConfigParser
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config.ini"


class ConfigReader:
    def __init__(self, path=CONFIG_PATH):
        self.path = Path(path)
        self.parser = ConfigParser()
        if not self.parser.read(self.path, encoding="utf-8"):
            raise FileNotFoundError(f"Configuration file not found: {self.path}")

    def get(self, section, key, fallback=None):
        return self.parser.get(section, key, fallback=fallback)

    def getint(self, section, key, fallback=None):
        return self.parser.getint(section, key, fallback=fallback)

    def getdecimal(self, section, key, fallback=None):
        from decimal import Decimal
        value = self.get(section, key, fallback)
        return Decimal(value) if value not in (None, "") else None
