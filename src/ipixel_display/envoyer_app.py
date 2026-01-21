import asyncio
import os
from pathlib import Path
from typing import Optional, Dict
from dotenv import load_dotenv

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .display_utils import show_loading_screen
from .envoyer_monitor.api import EnvoyerClient
from .envoyer_monitor.formatter import format_deployment, get_predefined_template


class EnvoyerApp:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.last_status: Optional[str] = None

        # Load .env
        env_paths = [
            Path(".env"),
            Path.home() / ".env",
            Path(__file__).resolve().parents[2] / ".env",
        ]
        for env_path in env_paths:
            if env_path.exists():
                load_dotenv(env_path)
                break

        token = os.getenv("ENVOYER_TOKEN")
        project_id = os.getenv("ENVOYER_PROJECT_ID")
        if token and project_id:
            self.envoyer_client = EnvoyerClient(token, int(project_id))
        else:
            self.envoyer_client = None

    def get_envoyer_status(self) -> Optional[Dict[str, str]]:
        if not self.envoyer_client:
            if self.verbose:
                print("Envoyer client not configured")
            return None

        try:
            deployment = self.envoyer_client.get_latest_deployment(use_cache=False)
            if not deployment:
                return None

            template = get_predefined_template("ipixel")
            if not template:
                return None

            output = format_deployment(deployment, template)
            parts = output.strip().split(": ")
            if len(parts) >= 4:
                version_commit = parts[0].split(" / ")
                if len(version_commit) >= 2:
                    return {
                        "release_version": version_commit[0].strip(),
                        "commit": version_commit[1].strip(),
                        "author": parts[1].strip(),
                        "message": parts[2].strip(),
                        "status": parts[3].strip(),
                    }
            return None
        except Exception as exc:
            if self.verbose:
                print(f"Error fetching Envoyer status: {exc}")
            return None

    def get_status_color(self, status: str) -> str:
        status_lower = status.lower()

        if any(word in status_lower for word in ("deployed", "finished", "successful")):
            return "00ff00"
        if any(word in status_lower for word in ("failed", "error", "cancelled")):
            return "ff0000"
        if any(word in status_lower for word in ("deploying", "building", "uploading", "pending")):
            return "ffaa00"
        return "ffffff"

    async def wait_with_keyboard(self, keyboard: "AsyncKeyboardInput", duration: float, interrupt_check = None) -> bool:
        elapsed = 0.0
        step = 0.1
        while self.running and elapsed < duration:
            key = keyboard.get_key()
            if key == "QUIT":
                self.running = False
                return False
            if interrupt_check and interrupt_check():
                return False
            await asyncio.sleep(step)
            elapsed += step
        return self.running

    async def display_once(self, status_data: Optional[Dict[str, str]] = None, keyboard: Optional["AsyncKeyboardInput"] = None, interrupt_check = None) -> int:
        """
        Display Envoyer status once.
        
        Args:
            status_data: Status dict with keys: release_version, commit, author, message, status.
                        If None, fetches fresh data.
            keyboard: Optional keyboard input handler for interrupt checking.
            interrupt_check: Optional callable that returns True if should interrupt
        
        Returns:
            Duration in seconds that the status was displayed.
        """
        if status_data is None:
            status_data = self.get_envoyer_status()
        
        if not status_data:
            await self.client.send_text(
                "Error: Cannot fetch status",
                animation=0,
                speed=0,
                font="CUSONG",
                color="ff0000",
            )
            if keyboard:
                await self.wait_with_keyboard(keyboard, 10, interrupt_check)
            else:
                await asyncio.sleep(10)
            return 10
        
        release_version = status_data["release_version"]
        status = status_data["status"]
        commit = status_data["commit"]
        author = status_data["author"]
        message = status_data["message"]
        
        scrolling_text = f"{release_version} / {commit}: {author}: {message}: {status}"
        color = self.get_status_color(status)
        
        if status != self.last_status:
            if self.verbose:
                print(f"Status changed: {self.last_status} -> {status}")
            self.last_status = status
        
        # Display static version
        await self.client.send_text(
            release_version,
            animation=0,
            speed=0,
            font="CUSONG",
            color=color,
        )
        if keyboard:
            if not await self.wait_with_keyboard(keyboard, 5, interrupt_check):
                return 5
        else:
            await asyncio.sleep(5)
        
        # Display scrolling text
        await self.client.send_text(
            scrolling_text,
            animation=1,
            speed=50,
            font="CUSONG",
            color=color,
        )
        if keyboard:
            if not await self.wait_with_keyboard(keyboard, 30, interrupt_check):
                return 35
        else:
            await asyncio.sleep(30)
        
        # Display static version again
        await self.client.send_text(
            release_version,
            animation=0,
            speed=0,
            font="CUSONG",
            color=color,
        )
        
        return 35

    async def run(self, keyboard):
        self.running = True

        # Show loading screen IMMEDIATELY with app name
        await show_loading_screen(self.client, "Envoyer")
        await asyncio.sleep(0.5)

        try:
            while self.running:
                await self.display_once(keyboard=keyboard)

        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
            self.last_status = None
