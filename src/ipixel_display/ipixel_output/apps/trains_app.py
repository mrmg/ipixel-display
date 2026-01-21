"""Train times app - displays departure information."""

import subprocess
from typing import List
from ..app_interface import DisplayApp


class TrainsApp(DisplayApp):
    """Displays train departure times."""
    
    def __init__(self, from_station: str = "PAD", to_station: str = "RDG"):
        super().__init__("Trains", "Train departure times")
        self.from_station = from_station
        self.to_station = to_station
        self.last_data = []
    
    async def fetch_data(self) -> List[str]:
        """Fetch and format train data."""
        try:
            result = subprocess.run(
                [
                    "train-times",
                    "--from", self.from_station,
                    "--to", self.to_station,
                    "--num", "3",
                    "--format", "led-legacy-duo"
                ],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout:
                lines = result.stdout.strip().split('\n')
                self.last_data = lines
                return lines
            else:
                return self.last_data or ["No trains available"]
        
        except subprocess.TimeoutExpired:
            return self.last_data or ["Timeout fetching trains"]
        except FileNotFoundError:
            return ["train-times not installed"]
        except Exception as e:
            return [f"Error: {str(e)[:40]}"]
