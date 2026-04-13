import random
import js

# from utils import q, q_text, set_timeout
# from draw import draw_tiles, canvas
CLEAR_THRESHOLD = 9
DROP_INTERVAL = 600
ROWS = 15
COLS = 12
CELL_SIZE = 30
COLORS = ["#d1495b", "#4d9de0", "#35a148", "#a05195", "#f2c14e"]

game = {
    "board": [],
    "piece": None,
    "score": 0,
    "cleared_blocks": 0,
    "game_over": False
}

#
# utils.py
#
def q(query):
    return js.document.querySelector(query)

def q_text(query, text):
    q(query).innerText = text
    
def set_timeout(f, ms):
    return js.setTimeout(f, ms)

#
# otimono_utils.py
#

def create_piece():
    color_index = random.randrange(len(COLORS))
    orientation = random.choice(["縦", "横"])
    start_col = COLS // 2
    if orientation == "横":
        cells = [(0, start_col), (0, start_col + 1)]
    else:
        cells = [(0, start_col), (1, start_col)]
        
    return {"cells": cells, "color_index": color_index}
        
def move_piece(piece, drow, dcol):
    new_cells = [(r + drow, c + dcol) for r, c in piece["cells"]]
    if can_place(new_cells):
        piece["cells"] = sorted(new_cells)
        return True
    return False

def get_rotated_cells(piece):
    cells = piece["cells"]
    anchor, other = cells[0], cells[1]
    if anchor[0] == other[0]:
        candidate = [anchor, (anchor[0] + 1, anchor[1])]
    else:
        candidate = [anchor, (anchor[0], anchor[1] + 1)]
        
    return candidate

def rotate_piece(piece):
    rotated = get_rotated_cells(piece)
    if can_place(rotated):
        piece["cells"] = rotated
        
def can_place(cells):
    for r, c in cells:
        if c < 0 or c >= COLS or r < 0 or r >= ROWS:
            return False
        if game["board"][r][c] is not None:
            return False
        
    return True

def lock_piece():
    piece = game["piece"]
    for r, c in piece["cells"]:
        if 0 <= r < ROWS and 0 <= c < COLS:
            game["board"][r][c] = piece["color_index"]
    game["piece"] = None

def flood_fill(r, c, color, group):
    if (r, c) in group:
        return
    if c < 0 or c >= COLS or r < 0 or r >= ROWS:
        return
    if game["board"][r][c] != color:
        return
    group.add((r, c))
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        flood_fill(r + dr, c + dc, color, group)
        
def find_groups():
    to_clear = set()
    visited = set()
    for r in range(ROWS):
        for c in range(COLS):
            if (r, c) in visited or game["board"][r][c] is None:
                continue
            group = set()
            flood_fill(r, c, game["board"][r][c], group)
            visited.update(group)
            if len(group) >= CLEAR_THRESHOLD:
                to_clear.update(group)
    return to_clear

def apply_gravity():
    for c in range(COLS):
        stack = []
        for r in range(ROWS - 1, -1, -1):
            color = game["board"][r][c]
            if color is not None:
                stack.append(color)
        idx = 0
        for r in range(ROWS - 1, -1, -1):
            if idx < len(stack):
                game["board"][r][c] = stack[idx]
                idx += 1
            else:
                game["board"][r][c] = None
                
#
# draw.py
#

canvas = q("#game-canvas")
ctx = canvas.getContext("2d")

def draw():
    ctx.fillStyle = "#101010"
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    for r in range(ROWS):
        for c in range(COLS):
            color_index = game["board"][r][c]
            if color_index is not None:
                draw_cell(r, c, COLORS[color_index])
                
    ctx.strokeStyle = "rgba(255, 255, 255, 0.4)"
    ctx.lineWidth = 1
    for r in range(ROWS + 1):
        ctx.beginPath()
        ctx.moveTo(0, r * CELL_SIZE)
        ctx.lineTo(canvas.width, r * CELL_SIZE)
        ctx.stroke()
    for c in range(COLS + 1):
        ctx.beginPath()
        ctx.moveTo(c * CELL_SIZE, 0)
        ctx.lineTo(c * CELL_SIZE, canvas.height)
        ctx.stroke()
        
    piece = game["piece"]
    if piece is not None:
        for r, c in piece["cells"]:
            draw_cell(r, c, COLORS[piece["color_index"]])
            
def draw_cell(r, c, color):
    x, y, p = c * CELL_SIZE, r * CELL_SIZE, 2
    ctx.fillStyle = color
    ctx.fillRect(x + p, y + p, CELL_SIZE - p * 2, CELL_SIZE - p * 2)
    ctx.strokeStyle = "rgba(255, 255, 255, 0.15)"    
    ctx.strokeRect(x + p, y + p, CELL_SIZE - p * 2, CELL_SIZE - p * 2)
    
def update_panels():
    q_text("#score", str(game["score"]))
    q_text("#cleared", str(game["cleared_blocks"]))

#
# main.py
#

def reset_game():
    game["board"] = [[None for _ in range(COLS)] for _ in range(ROWS)]
    fill_initial_blocks()
    game["game_over"] = False
    game["score"] = game["cleared_blocks"] = 0
    game["piece"] = None
    q_text("#message", "")
    draw()
    update_panels()
    start_timer()
    
def start_timer():
    if game["game_over"]:
        return
    tick()
    set_timeout(start_timer, DROP_INTERVAL)
    
def tick():
    if game["piece"] is None:
        spawn_new_piece()
        if game["game_over"]:
            return
    moved = move_piece(game["piece"], 1, 0)
    if not moved:
        lock_piece()
        resolve_board()
        spawn_new_piece()
    draw()
        
def spawn_new_piece():
    candidate = create_piece()
    if can_place(candidate["cells"]):
        game["piece"] = candidate
    else:
        game["piece"] = None
        game["game_over"] = True
        q_text("#message", "Game Over! Rキーで再スタート")

def resolve_board():
    total_cleared = 0
    while True:
        groups = find_groups()
        if not groups:
            break
        for r, c in groups:
            game["board"][r][c] = None
            total_cleared += len(groups)
        game["score"] += len(groups) * 10
        game["cleared_blocks"] += len(groups)
        apply_gravity()
    if total_cleared:
        update_panels()
            
def fill_initial_blocks():
    for r in range(ROWS - 3, ROWS):
        for c in range(COLS):
            game["board"][r][c] = random.randrange(len(COLORS))   

reset_game()

#
# ui.py
#

def handle_key(event):
    key_handlers = {
        "ArrowLeft": on_move_left,
        "ArrowRight": on_move_right,
        "ArrowDown": lambda e: tick(),
        "ArrowUp": on_rotate,
        " ": hard_drop_piece,
        "r": on_restart_game
    }
    
    if event.key in key_handlers:
        event.preventDefault()
        key_handlers[event.key](event)
        
js.document.addEventListener("keydown", handle_key)

def move_h(dcol):
    if game["piece"] is not None and not game["game_over"]:
        move_piece(game["piece"], 0, dcol)
        draw()
        
def on_rotate(event):
    if game["piece"] is not None and not game["game_over"]:
        rotate_piece(game["piece"])
        draw()
        
def on_restart_game(event):
    if game["game_over"]:
        reset_game()
        
def hard_drop_piece(event):
    while move_piece(game["piece"], 1, 0):
        pass
    
on_move_left = lambda e: move_h(-1)
on_move_right = lambda e: move_h(1)

q("#btn-rotate").addEventListener("click", on_rotate)
q("#btn-left").addEventListener("click", on_move_left)
q("#btn-right").addEventListener("click", on_move_right)
q("#game-canvas").addEventListener("click", hard_drop_piece)
