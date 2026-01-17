import asyncio
from typing import List, Optional
from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput
from .snake_game import SnakeGame
from .life_game import LifeGame
from .runner_game import RunnerGame
from .envoyer_app import EnvoyerApp
from .football_app import FootballApp
from .trains_app import TrainsApp
from .quote_app import QuoteApp


class MenuItem:
    def __init__(self, name: str, display_text: str, color: str = "ffffff", children: Optional[List['MenuItem']] = None):
        self.name = name
        self.display_text = display_text
        self.color = color
        self.children = children if children is not None else []
    
    def get_display_text(self) -> str:
        return self.display_text
    
    def get_color(self) -> str:
        return self.color
    
    def has_children(self) -> bool:
        return len(self.children) > 0


class MenuSystem:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.current_index = 0
        self.menu_stack: List[List[MenuItem]] = []  # Stack of menu levels
        
        # Create nested menu structure
        data_menu = MenuItem("data", "<data>", "00ffff", children=[
            MenuItem("envoyer", "<envoy>", "ff0000"),
            MenuItem("football", "<foot>", "00ff00", children=[
                MenuItem("football_live", "<live>", "ff0000"),
                MenuItem("football_demo", "<demo>", "00ff00"),
            ]),
            MenuItem("trains", "<train>", "0000ff"),
            MenuItem("quote", "<quote>", "ffff00"),
        ])
        
        games_menu = MenuItem("games", "<games>", "ff00ff", children=[
            MenuItem("snake", "<snake>", "ffff00"),
            MenuItem("life", "<life>", "00ffff"),
            MenuItem("runner", "<runner>", "ff8800"),
        ])
        
        auto_menu = MenuItem("auto", "<auto>", "ff66ff")
        
        self.items: List[MenuItem] = [data_menu, games_menu, auto_menu]
        
    def get_current_menu(self) -> List[MenuItem]:
        if self.menu_stack:
            return self.menu_stack[-1]
        return self.items
    
    def navigate_left(self):
        current_menu = self.get_current_menu()
        self.current_index = (self.current_index - 1) % len(current_menu)
        if self.verbose:
            print(f"Navigated to: {self.get_current_item().name}")
    
    def navigate_right(self):
        current_menu = self.get_current_menu()
        self.current_index = (self.current_index + 1) % len(current_menu)
        if self.verbose:
            print(f"Navigated to: {self.get_current_item().name}")
    
    def get_current_item(self) -> MenuItem:
        current_menu = self.get_current_menu()
        return current_menu[self.current_index]
    
    def enter_submenu(self):
        item = self.get_current_item()
        if item.has_children():
            self.menu_stack.append(item.children)
            self.current_index = 0
            if self.verbose:
                print(f"Entered submenu: {item.name}")
            return True
        return False
    
    def exit_submenu(self):
        if self.menu_stack:
            self.menu_stack.pop()
            self.current_index = 0
            if self.verbose:
                print("Exited submenu")
            return True
        return False
    
    def get_menu_level(self) -> int:
        return len(self.menu_stack)
    
    async def display_current(self):
        item = self.get_current_item()
        
        await self.client.send_text(
            item.get_display_text(), 
            animation=0,
            speed=0,
            font="CUSONG",
            color=item.get_color()
        )
    
    async def handle_enter(self, keyboard):
        current_item = self.get_current_item()
        
        if current_item.has_children():
            self.enter_submenu()
            await self.display_current()
        else:
            await self.launch_app(keyboard)
    
    async def launch_app(self, keyboard):
        current_item = self.get_current_item()
        
        if current_item.name == "snake":
            game = SnakeGame(self.client)
            await game.run(keyboard)
            await self.display_current()
        elif current_item.name == "life":
            game = LifeGame(self.client, verbose=self.verbose)
            await game.run(keyboard)
            await self.display_current()
        elif current_item.name == "runner":
            game = RunnerGame(self.client, verbose=self.verbose)
            await game.run(keyboard)
            await self.display_current()
        elif current_item.name == "envoyer":
            app = EnvoyerApp(self.client, verbose=self.verbose)
            await app.run(keyboard)
            await self.display_current()
        elif current_item.name == "football_demo":
            app = FootballApp(self.client, verbose=self.verbose)
            await app.run(keyboard, mode="demo")
            await self.display_current()
        elif current_item.name == "football_live":
            app = FootballApp(self.client, verbose=self.verbose)
            await app.run(keyboard, mode="live")
            await self.display_current()
        elif current_item.name == "trains":
            app = TrainsApp(self.client, verbose=self.verbose)
            await app.run(keyboard)
            await self.display_current()
        elif current_item.name == "quote":
            app = QuoteApp(self.client, verbose=self.verbose)
            await app.run(keyboard)
            await self.display_current()
        elif current_item.name == "auto":
            from .auto_mode import AutoModeOrchestrator
            orchestrator = AutoModeOrchestrator(self.client, verbose=self.verbose)
            await orchestrator.run(keyboard)
            await self.display_current()
        else:
            await self.client.send_text(
                f"Launch {current_item.name}",
                animation=0,
                speed=0,
                font="CUSONG",
                color="ffffff"
            )
            await asyncio.sleep(2)
            await self.display_current()
    
    async def run(self):
        keyboard = AsyncKeyboardInput()
        await keyboard.start()
        
        await self.display_current()
        
        try:
            while True:
                key = keyboard.get_key()
                
                if key == 'LEFT':
                    self.navigate_left()
                    await self.display_current()
                elif key == 'RIGHT':
                    self.navigate_right()
                    await self.display_current()
                elif key == 'UP':
                    if self.exit_submenu():
                        await self.display_current()
                elif key == 'DOWN':
                    if self.enter_submenu():
                        await self.display_current()
                elif key == 'ENTER':
                    await self.handle_enter(keyboard)
                elif key == 'QUIT':
                    if not self.exit_submenu():
                        break
                    await self.display_current()
                
                await asyncio.sleep(0.1)
        
        except KeyboardInterrupt:
            pass
        finally:
            await keyboard.stop()
