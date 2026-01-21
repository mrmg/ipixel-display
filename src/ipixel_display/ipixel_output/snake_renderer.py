"""
Renderer for snake game state to display format.
Converts game state into visual representation for ipixel display.
"""

from typing import List, Tuple, Dict


def render_snake_game(game_state: Dict) -> List[Dict]:
    """
    Convert snake game state to display rows.
    
    Returns list of row dicts with text content for display.
    """
    snake = game_state['snake']
    food = game_state['food']
    score = game_state['score']
    game_over = game_state['game_over']
    grid_size = game_state['grid_size']
    
    grid_width = game_state['grid_width']
    grid_height = game_state['grid_height']
    
    rows = []
    
    for y in range(grid_height):
        row_text = ""
        for x in range(grid_width):
            if (x, y) == food:
                row_text += "🟡"
            elif (x, y) in snake:
                if (x, y) == snake[0]:
                    row_text += "🟢"
                else:
                    row_text += "🟩"
            else:
                row_text += "  "
        
        rows.append({"text": row_text})
    
    status_line = f"Score: {score}"
    if game_over:
        status_line += " [GAME OVER]"
    
    rows.append({"text": status_line})
    
    return rows
