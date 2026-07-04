from importlib import import_module
from pathlib import Path


class Domain:
    def __init__(self, name):
        self.name = name
        self.package = f"domains.{name}"
        self.base_path = Path(__file__).parents[1] / "domains" / name
        if not self.base_path.exists():
            raise ValueError(f"Domain is not configured: {name}")

        self.transform = import_module(f"{self.package}.transform")
        self.queries = import_module(f"{self.package}.queries")
        self.intents = import_module(f"{self.package}.intents")
        self.schema_path = self.base_path / "schema.sql"


def load_domain(name):
    return Domain(name)
