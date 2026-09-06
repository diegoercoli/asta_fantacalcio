import json
from dataclasses import dataclass, asdict


@dataclass
class StatisticheSummary:
    """Custom object to hold summary statistics"""
    id_calciatore: int
    media_voto: float
    fanta_media_voto: float
    n_seasons : int
    gol: int

    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return asdict(self)

    def to_json(self):
        """Convert to JSON string"""
        return json.dumps(self.to_dict())