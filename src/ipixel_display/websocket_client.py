import asyncio
from typing import Optional, Union
from pypixelcolor.lib.device_session import DeviceSession
from pypixelcolor.commands import send_text as send_text_cmd
from pypixelcolor.commands import send_image as send_image_cmd
from pypixelcolor.commands import set_brightness as set_brightness_cmd
from pypixelcolor.commands import set_fun_mode
from .ascii_display import AsciiDisplayAdapter


class WebSocketDisplayClient:
    def __init__(self, device_address: str, verbose: bool = False, ascii_enabled: bool = False, ascii_only: bool = False):
        self.device_address = device_address
        self.verbose = verbose
        self.session: Optional[DeviceSession] = None
        self.ascii_display = AsciiDisplayAdapter(enabled=ascii_enabled, mirror_mode=not ascii_only)
        self.ascii_only = ascii_only
        
    async def connect(self):
        # Initialize ASCII display if enabled
        if self.ascii_display.enabled:
            self.ascii_display.clear_screen()
            self.ascii_display.clear()
            self.ascii_display.render()
        
        # Skip hardware connection in ascii-only mode
        if self.ascii_only:
            if self.verbose:
                print("Running in ASCII-only mode (no hardware connection)")
            return None
        
        if self.verbose:
            print(f"Connecting to device at {self.device_address}...")
        
        self.session = DeviceSession(self.device_address)
        device_info = await self.session.connect()
        
        if self.verbose:
            print(f"Connected! Device: {device_info.width}x{device_info.height}")
        
        return device_info
    
    async def disconnect(self):
        if self.session:
            await self.session.disconnect()
            if self.verbose:
                print("Disconnected from device")
    
    async def send_text(
        self, 
        text: str, 
        animation: int = 1, 
        speed: int = 100, 
        color: str = "ffffff",
        font: Optional[str] = None,
        char_height: Optional[int] = None
    ):
        # For ASCII display, render text to buffer
        if self.ascii_display.enabled:
            # Convert hex color to RGB
            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)
            
            # Clear buffer and render text centered
            self.ascii_display.clear((0, 0, 0))
            self.ascii_display.render_text(text, x=2, y=7, color=(r, g, b))
            self.ascii_display.set_log_message(f"Text: {text}")
            self.ascii_display.render()
        
        # Skip hardware in ascii-only mode
        if self.ascii_only:
            return None
        
        if not self.session:
            raise RuntimeError("Not connected to device")
        
        kwargs = {
            "text": text,
            "animation": animation,
            "speed": speed,
            "color": color
        }
        
        if font is not None:
            kwargs["font"] = font
        
        if char_height is not None:
            kwargs["char_height"] = char_height
        
        result = await self.session.execute_command(
            send_text_cmd.send_text,
            **kwargs
        )
        
        if self.verbose:
            print(f"Sent text: {text[:50]}... (font={font}, height={char_height})")
        
        return result
    
    async def send_image(self, image_data: Union[str, bytes]):
        # Update ASCII display if enabled
        if self.ascii_display.enabled:
            self.ascii_display.load_from_image(image_data)
            self.ascii_display.render()
        
        # Skip hardware in ascii-only mode
        if self.ascii_only:
            return None
        
        if not self.session:
            raise RuntimeError("Not connected to device")
        
        # If data is bytes, we must write to a temp file because pypixelcolor 
        # commands expect a file path and check .exists()
        temp_path = None
        if isinstance(image_data, bytes):
            import tempfile
            import os
            with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
                tmp.write(image_data)
                temp_path = tmp.name
            image_to_send = temp_path
        else:
            image_to_send = image_data

        try:
            result = await self.session.execute_command(
                send_image_cmd.send_image,
                image_to_send
            )
        finally:
            if temp_path:
                try:
                    import os
                    os.unlink(temp_path)
                except Exception:
                    pass
        
        if self.verbose:
            print(f"Sent image: {image_data if isinstance(image_data, str) else '<bytes>'}")
        
        return result
    
    async def set_brightness(self, level: int):
        # Skip hardware in ascii-only mode
        if self.ascii_only:
            return None
        
        if not self.session:
            raise RuntimeError("Not connected to device")
        
        result = await self.session.execute_command(
            set_brightness_cmd.set_brightness,
            level
        )
        
        if self.verbose:
            print(f"Set brightness to {level}")
        
        return result
    
    async def set_pixel(self, x: int, y: int, color: str):
        # Update ASCII display if enabled
        if self.ascii_display.enabled:
            self.ascii_display.set_pixel_hex(x, y, color)
            self.ascii_display.render()
        
        # Skip hardware in ascii-only mode
        if self.ascii_only:
            return None
        
        if not self.session:
            raise RuntimeError("Not connected to device")
        
        result = await self.session.execute_command(
            set_fun_mode.set_pixel,
            x=x,
            y=y,
            color=color
        )
        
        return result
    
    async def clear_screen(self):
        """Clear the screen by sending a blank black image."""
        import tempfile
        import os
        from PIL import Image
        
        # Create blank 64x20 black image
        img = Image.new('RGB', (64, 20), color=(0, 0, 0))
        
        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
            img.save(tmp.name, format='BMP')
            tmp_path = tmp.name
        
        try:
            await self.send_image(tmp_path)
        finally:
            try:
                os.unlink(tmp_path)
            except FileNotFoundError:
                pass
    
    def set_log_message(self, message: str):
        """Set a message to display on the reserved log line (ASCII mode only).
        
        Args:
            message: Message to display on the log line
        """
        if self.ascii_display.enabled:
            self.ascii_display.set_log_message(message)
            self.ascii_display.render()
    
    async def __aenter__(self):
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Show OFFLINE message before disconnecting
        try:
            await self.send_text("OFFLINE", animation=0, color="ff0000")
            # Give a brief moment for the message to be sent
            await asyncio.sleep(0.5)
        except Exception as e:
            # Don't let errors during cleanup propagate
            if self.verbose:
                print(f"Warning: Could not send OFFLINE message: {e}")

        await self.disconnect()
