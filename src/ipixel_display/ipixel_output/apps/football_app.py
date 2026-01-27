"""Football data app - displays live match information."""

import subprocess
import json
from typing import List, Union, Sequence
from ..app_interface import DisplayApp


class FootballApp(DisplayApp):
    """Displays live football match data."""
    
    def __init__(self):
        super().__init__("Football", "Live match data")
        self.last_data = []
    
    async def fetch_data(self) -> Sequence[Union[str, dict]]:
        """Fetch and format football data."""
        try:
            result = subprocess.run(
                ["football-data", "--competition", "PL", "--format", "led-compact"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout:
                lines = result.stdout.strip().split('\n')
                self.last_data = lines
                return lines
            else:
                return self.last_data or ["No data available"]
        
        except subprocess.TimeoutExpired:
            return self.last_data or ["Timeout fetching data"]
        except FileNotFoundError:
            return ["football-data not installed"]
        except Exception as e:
            return [f"Error: {str(e)[:40]}"]
