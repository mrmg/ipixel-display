import asyncio
import random
import tempfile
import os
from pathlib import Path
from typing import List, Tuple, Dict, Optional
from PIL import Image
from .websocket_client import WebSocketDisplayClient

WIDTH = 64
HEIGHT = 20
CHAR_WIDTH = 3
CHAR_HEIGHT = 5
CHAR_SPACING = 1
FONT_PATH = "font_spritesheet.png"
ALT_FONT_PATH = "ipixel_output/src/ipixel_output/font_spritesheet.png"
CHARS_PER_ROW = 16
MAX_ANSWER_CHARS = 14

QUESTION_BANK = [
    {"q": "What is the largest planet in solar system?", "a": "Jupiter", "b": "Saturn", "c": "Earth", "d": "Mars", "correct": "a"},
    {"q": "Capital city of France?", "a": "Berlin", "b": "Paris", "c": "Madrid", "d": "Rome", "correct": "b"},
    {"q": "Chemical formula for water?", "a": "CO2", "b": "O2", "c": "H2O", "d": "N2", "correct": "c"},
    {"q": "Fastest land animal?", "a": "Cheetah", "b": "Lion", "c": "Leopard", "d": "Tiger", "correct": "a"},
    {"q": "Which is the longest river?", "a": "Amazon", "b": "Nile", "c": "Yangtze", "d": "Mississippi", "correct": "b"},
    {"q": "Smallest ocean on Earth?", "a": "Indian", "b": "Atlantic", "c": "Arctic", "d": "Pacific", "correct": "c"},
    {"q": "Mount Everest is in?", "a": "Himalayas", "b": "Alps", "c": "Andes", "d": "Rockies", "correct": "a"},
    {"q": "Capital of Australia?", "a": "Sydney", "b": "Canberra", "c": "Melbourne", "d": "Perth", "correct": "b"},
    {"q": "Speed of light is?", "a": "Slow", "b": "Medium", "c": "Fast", "d": "Instant", "correct": "c"},
    {"q": "What color is Mars?", "a": "Red", "b": "Blue", "c": "Green", "d": "Yellow", "correct": "a"},
    {"q": "Value of Pi rounded?", "a": "2.14", "b": "3.14", "c": "4.14", "d": "5.14", "correct": "b"},
    {"q": "How many bones in human body?", "a": "196", "b": "206", "c": "216", "d": "186", "correct": "b"},
    {"q": "Chemical symbol for gold?", "a": "Au", "b": "Ag", "c": "Go", "d": "Gd", "correct": "a"},
    {"q": "Boiling point of water?", "a": "90C", "b": "100C", "c": "110C", "d": "120C", "correct": "b"},
    {"q": "How many layers does Earth have?", "a": "2", "b": "3", "c": "4", "d": "5", "correct": "b"},
    {"q": "A light year measures?", "a": "Time", "b": "Distance", "c": "Speed", "d": "Brightness", "correct": "b"},
    {"q": "Binary uses digits?", "a": "0,1", "b": "1,2", "c": "0,2", "d": "1,10", "correct": "a"},
    {"q": "Diamonds are made of?", "a": "Silicon", "b": "Carbon", "c": "Oxygen", "d": "Nitrogen", "correct": "b"},
    {"q": "How many continents?", "a": "5", "b": "6", "c": "7", "d": "8", "correct": "c"},
    {"q": "Shakespeare was a?", "a": "Poet", "b": "Artist", "c": "Musician", "d": "Scientist", "correct": "a"},
    {"q": "Roman numeral I equals?", "a": "1", "b": "5", "c": "10", "d": "50", "correct": "a"},
    {"q": "Planets in solar system?", "a": "7", "b": "8", "c": "9", "d": "10", "correct": "b"},
    {"q": "DNA shape is a?", "a": "Circle", "b": "Helix", "c": "Square", "d": "Triangle", "correct": "b"},
    {"q": "Capital of the UK?", "a": "Birmingham", "b": "London", "c": "Manchester", "d": "Edinburgh", "correct": "b"},
    {"q": "Coffee comes from?", "a": "Beans", "b": "Leaves", "c": "Seeds", "d": "Roots", "correct": "a"},
    {"q": "Spider has how many legs?", "a": "6", "b": "8", "c": "10", "d": "12", "correct": "b"},
    {"q": "Chemical symbol for iron?", "a": "Ir", "b": "In", "c": "Fe", "d": "Fr", "correct": "c"},
    {"q": "Human heart has chambers?", "a": "2", "b": "3", "c": "4", "d": "5", "correct": "c"},
    {"q": "Rainbow has how many colors?", "a": "6", "b": "7", "c": "8", "d": "9", "correct": "b"},
    {"q": "USA has how many states?", "a": "48", "b": "50", "c": "52", "d": "54", "correct": "b"},
    {"q": "Gravity is a force that?", "a": "Pushes", "b": "Pulls", "c": "Spins", "d": "Floats", "correct": "b"},
    {"q": "Photosynthesis occurs in?", "a": "Animals", "b": "Plants", "c": "Bacteria", "d": "Fungi", "correct": "b"},
    {"q": "Square has how many sides?", "a": "3", "b": "4", "c": "5", "d": "6", "correct": "b"},
    {"q": "Capital of Japan?", "a": "Osaka", "b": "Tokyo", "c": "Kyoto", "d": "Hiroshima", "correct": "b"},
    {"q": "Primary light source?", "a": "Moon", "b": "Sun", "c": "Earth", "d": "Stars", "correct": "b"},
    {"q": "Largest ocean on Earth?", "a": "Pacific", "b": "Atlantic", "c": "Indian", "d": "Arctic", "correct": "a"},
    {"q": "Honey is made by?", "a": "Wasps", "b": "Bees", "c": "Ants", "d": "Beetles", "correct": "b"},
    {"q": "Chemical symbol oxygen?", "a": "Ox", "b": "O", "c": "O2", "d": "Oy", "correct": "b"},
    {"q": "Tallest mammal is?", "a": "Elephant", "b": "Giraffe", "c": "Bear", "d": "Moose", "correct": "b"},
    {"q": "Ice is what state?", "a": "Liquid", "b": "Gas", "c": "Solid", "d": "Plasma", "correct": "c"},
    {"q": "Triangle has sides?", "a": "2", "b": "3", "c": "4", "d": "5", "correct": "b"},
    {"q": "Capital of China?", "a": "Shanghai", "b": "Beijing", "c": "Guangzhou", "d": "Shenzhen", "correct": "b"},
    {"q": "Mercury at room temp?", "a": "Solid", "b": "Liquid", "c": "Gas", "d": "Plasma", "correct": "b"},
    {"q": "Sahara is a large?", "a": "Desert", "b": "Ocean", "c": "Mountain", "d": "Forest", "correct": "a"},
    {"q": "Hydrogen atomic number?", "a": "1", "b": "2", "c": "3", "d": "4", "correct": "a"},
    {"q": "Titanic sank in year?", "a": "1902", "b": "1912", "c": "1922", "d": "1932", "correct": "b"},
    {"q": "Fastest thing is?", "a": "Sound", "b": "Light", "c": "Wind", "d": "Rocket", "correct": "b"},
    {"q": "Absolute zero Kelvin?", "a": "-273C", "b": "-373C", "c": "-173C", "d": "-73C", "correct": "a"},
    {"q": "Smallest particle?", "a": "Atom", "b": "Electron", "c": "Quark", "d": "Photon", "correct": "c"},
    {"q": "Einstein famous E=?", "a": "mv2", "b": "mc2", "c": "ma2", "d": "mgh", "correct": "b"},
]


class QuizGame:
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        self.client = client
        self.verbose = verbose
        self.font_map = self._load_font_map()
        self.running = True
        self.score = 0
        self.total_questions = 10
        self.current_question = 0
        self.questions = []

    def _load_font_map(self):
        path = Path(__file__).parent / FONT_PATH
        if not path.exists():
            path = Path(__file__).resolve().parents[1] / ALT_FONT_PATH
        img = Image.open(path)
        pixels = img.load()
        font_map = {}
        chars_row1 = "1234567890ABCDEFGHIJK</%"
        chars_row2 = "LMNOPQRSTUVWXYZ:,.!?&>\\-"
        all_chars = [(chars_row1, 0), (chars_row2, 5)]
        for chars, start_y in all_chars:
            for i, char in enumerate(chars):
                bitmap = []
                x_offset = i * CHAR_WIDTH
                for y in range(CHAR_HEIGHT):
                    row = []
                    for x in range(CHAR_WIDTH):
                        try:
                            px = pixels[x_offset + x, start_y + y]
                            if isinstance(px, int):
                                is_on = px > 0
                            elif isinstance(px, (tuple, list)):
                                is_on = px[0] > 0 or px[1] > 0 or px[2] > 0
                            else:
                                is_on = False
                        except Exception:
                            is_on = False
                        row.append(1 if is_on else 0)
                    bitmap.append(row)
                font_map[char] = bitmap
        font_map[' '] = [[0, 0] for _ in range(CHAR_HEIGHT)]
        return font_map

    def _text_width(self, text: str) -> int:
        if not text:
            return 0
        total = 0
        text_upper = text.upper()
        for i, char in enumerate(text_upper):
            if char not in self.font_map:
                char = '?'
            bitmap = self.font_map[char]
            char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
            total += char_width
            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in {':', ' ', '.'} and next_char not in {':', ' ', '.'}:
                    total += CHAR_SPACING
        return total

    def _render_text(self, img: Image.Image, text: str, x: int, y: int, color: tuple):
        pixels = img.load()
        text_upper = text.upper()
        current_x = x
        for i, char in enumerate(text_upper):
            if char not in self.font_map:
                char = '?'
            bitmap = self.font_map[char]
            char_width = len(bitmap[0]) if bitmap else CHAR_WIDTH
            for row_idx, row in enumerate(bitmap):
                for col_idx, pixel in enumerate(row):
                    if pixel:
                        px = current_x + col_idx
                        py = y + row_idx
                        if 0 <= px < img.width and 0 <= py < img.height:
                            pixels[px, py] = color
            if i < len(text_upper) - 1:
                next_char = text_upper[i + 1]
                if char not in {':', ' ', '.'} and next_char not in {':', ' ', '.'}:
                    current_x += CHAR_SPACING
            current_x += char_width

    def _select_questions(self):
        self.questions = random.sample(QUESTION_BANK, self.total_questions)
        self.current_question = 0
        self.score = 0

    def _split_question(self, text: str) -> Tuple[str, str]:
        if len(text) <= CHARS_PER_ROW:
            return (text, "")
        
        words = text.split()
        line1 = ""
        line2 = ""
        
        for word in words:
            if len(line1) + len(word) + (1 if line1 else 0) <= CHARS_PER_ROW:
                line1 += (" " if line1 else "") + word
            else:
                line2 += (" " if line2 else "") + word
        
        if len(line2) > CHARS_PER_ROW:
            line2 = line2[:CHARS_PER_ROW]
        
        return (line1, line2)

    def _render_question(self, question_data: Dict[str, str], current_option: str, result_state: Optional[str] = None) -> Image.Image:
        img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 0))
        
        line1, line2 = self._split_question(question_data["q"])
        
        self._render_text(img, line1, 0, 0, (255, 255, 255))
        
        if line2:
            self._render_text(img, line2, 0, 6, (255, 255, 255))
        
        answer_text = f"< {question_data[current_option.lower()]} >"
        answer_width = self._text_width(answer_text)
        answer_x = (WIDTH - answer_width) // 2
        
        answer_y = 13
        answer_height = CHAR_HEIGHT
        
        if result_state == 'correct':
            bg_color = (0, 128, 0)
            text_color = (0, 0, 0)
        elif result_state == 'wrong':
            bg_color = (128, 0, 0)
            text_color = (0, 0, 0)
        else:
            bg_color = (32, 32, 32)
            text_color = (255, 255, 0)
        
        pixels = img.load()
        for y in range(answer_y - 1, HEIGHT):
            for x in range(WIDTH):
                if 0 <= y < HEIGHT:
                    pixels[x, y] = bg_color
        
        self._render_text(img, answer_text, answer_x, answer_y, text_color)
        
        return img

    def _render_result(self, correct: bool, score: int, total: int) -> Image.Image:
        if correct:
            img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 64, 0))
        else:
            img = Image.new('RGB', (WIDTH, HEIGHT), color=(64, 0, 0))
        
        score_text = f"{score}/{total}"
        score_width = self._text_width(score_text)
        x = (WIDTH - score_width) // 2
        y = (HEIGHT - CHAR_HEIGHT) // 2
        
        self._render_text(img, score_text, x, y, (255, 255, 255))
        return img

    def _render_score(self) -> Image.Image:
        img = Image.new('RGB', (WIDTH, HEIGHT), color=(0, 0, 64))
        
        score_text = f"SCORE: {self.score}/{self.total_questions}"
        score_width = self._text_width(score_text)
        x = (WIDTH - score_width) // 2
        
        self._render_text(img, score_text, x, 7, (255, 255, 0))
        return img

    async def _send_image(self, img: Image.Image):
        with tempfile.NamedTemporaryFile(suffix=".bmp", delete=False) as tmp:
            img.save(tmp.name, format='BMP')
            tmp_path = tmp.name
        try:
            await self.client.send_image(tmp_path)
        finally:
            try:
                os.unlink(tmp_path)
            except FileNotFoundError:
                pass

    async def run(self, keyboard):
        self._select_questions()
        
        if self.verbose:
            print(f"Quiz game started - {self.total_questions} questions")
        
        for idx, question in enumerate(self.questions):
            self.current_question = idx + 1
            
            answer = None
            options = ['a', 'b', 'c', 'd']
            current_index = 0
            
            img = self._render_question(question, options[current_index])
            await self._send_image(img)
            
            while answer is None:
                key = keyboard.get_key()
                
                if key == 'QUIT':
                    self.running = False
                    return
                elif key == 'LEFT':
                    current_index = (current_index - 1) % 4
                    img = self._render_question(question, options[current_index])
                    await self._send_image(img)
                elif key == 'RIGHT':
                    current_index = (current_index + 1) % 4
                    img = self._render_question(question, options[current_index])
                    await self._send_image(img)
                elif key == 'ENTER':
                    answer = options[current_index]
                
                await asyncio.sleep(0.05)
            
            correct = (answer == question["correct"])
            if correct:
                self.score += 1
            
            if self.verbose:
                print(f"Q{self.current_question}: {'Correct' if correct else 'Wrong'} - Score: {self.score}/{self.current_question}")
            
            result_state = 'correct' if correct else 'wrong'
            result_img = self._render_question(question, answer, result_state)
            await self._send_image(result_img)
            await asyncio.sleep(2.0)
        
        score_img = self._render_score()
        await self._send_image(score_img)
        
        if self.verbose:
            print(f"Quiz complete - Final score: {self.score}/{self.total_questions}")
        
        while True:
            key = keyboard.get_key()
            if key == 'QUIT':
                break
            await asyncio.sleep(0.1)
