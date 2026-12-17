"""Data model for birding observations."""

from typing import Optional


class Record:
    """One bird sighting: species, date, location, count, notes."""

    def __init__(
        self,
        species: str,
        date: str,
        location: str,
        count: int = 0,
        notes: str = "",
        region: Optional[str] = None,
    ) -> None:
        self.species = species.strip()
        self.date = date.strip()
        self.location = location.strip()
        self.count = int(count)
        self.notes = notes.strip()
        self.region = region.strip() if region else self.location.split(",")[0].strip()

    def to_dict(self) -> dict:
        return {
            "species": self.species,
            "date": self.date,
            "location": self.location,
            "count": self.count,
            "notes": self.notes,
            "region": self.region,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Record":
        return cls(
            species=str(data.get("species", "")),
            date=str(data.get("date", "")),
            location=str(data.get("location", "")),
            count=int(data.get("count", 0) or 0),
            notes=str(data.get("notes", "")),
            region=data.get("region"),
        )

    @property
    def duplicate_key(self) -> tuple[str, str]:
        """The identity used to detect duplicates: same species on the same date."""
        return (self.species.lower(), self.date)
