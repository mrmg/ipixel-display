"""Envoyer monitor app - displays deployment status."""

import subprocess
from typing import List, Union, Sequence
from ..app_interface import DisplayApp


class EnvoyerApp(DisplayApp):
    """Displays Envoyer deployment status."""
    
    def __init__(self):
        super().__init__("Envoyer", "Deployment status")
        self.last_data = []
    
    async def fetch_data(self) -> Sequence[Union[str, dict]]:
        """Fetch and format Envoyer data."""
        try:
            result = subprocess.run(
                ["envoyer-monitor", "--format", "led-compact"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout:
                lines = result.stdout.strip().split('\n')
                self.last_data = lines
                return lines
            else:
                return self.last_data or ["No deployments"]
        
        except subprocess.TimeoutExpired:
            return self.last_data or ["Timeout fetching status"]
        except FileNotFoundError:
            return ["envoyer-monitor not installed"]
        except Exception as e:
            return [f"Error: {str(e)[:40]}"]
