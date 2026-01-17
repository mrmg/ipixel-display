import asyncio
import subprocess
from typing import Optional, Dict
from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput


class EnvoyerApp:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.running = False
        self.last_status: Optional[str] = None

    def get_envoyer_status(self) -> Optional[Dict[str, str]]:
        try:
            result = subprocess.run(
                ["envoyer-monitor", "--format", "ipixel", "--quiet"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0 and result.stdout.strip():
                parts = result.stdout.strip().split(": ")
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
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as exc:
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

    async def wait_with_keyboard(self, keyboard: "AsyncKeyboardInput", duration: float) -> bool:
        elapsed = 0.0
        step = 0.1
        while self.running and elapsed < duration:
            key = keyboard.get_key()
            if key == "QUIT":
                self.running = False
                return False
            await asyncio.sleep(step)
            elapsed += step
        return self.running

    async def run(self, keyboard):
        self.running = True

        await self.client.send_text(
            "Loading...",
            animation=0,
            speed=0,
            font="CUSONG",
            color="ffffff",
        )

        try:
            while self.running:
                status_data = self.get_envoyer_status()

                if status_data:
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

                    await self.client.send_text(
                        release_version,
                        animation=0,
                        speed=0,
                        font="CUSONG",
                        color=color,
                    )
                    if not await self.wait_with_keyboard(keyboard, 30):
                        break

                    await self.client.send_text(
                        scrolling_text,
                        animation=1,
                        speed=50,
                        font="CUSONG",
                        color=color,
                    )
                    if not await self.wait_with_keyboard(keyboard, 30):
                        break

                    await self.client.send_text(
                        release_version,
                        animation=0,
                        speed=0,
                        font="CUSONG",
                        color=color,
                    )
                else:
                    await self.client.send_text(
                        "Error: Cannot fetch status",
                        animation=0,
                        speed=0,
                        font="CUSONG",
                        color="ff0000",
                    )
                    if not await self.wait_with_keyboard(keyboard, 10):
                        break

        except KeyboardInterrupt:
            pass
        finally:
            self.running = False
            self.last_status = None
