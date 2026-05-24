# ========================================== 
# GRAVITY GOMOKU - CONFIGURATION FILE 
# ========================================== 

# --- Game & Display Settings --- 
FPS = 60 
SQUARE_SIZE = 60 
PIECE_RADIUS_OFFSET = 5  # Subtracted from half of square size 
DEFAULT_ROWS = 8 
DEFAULT_COLS = 8 
DEFAULT_WIN = 5 

# --- Physics Settings --- 
INITIAL_FALL_SPEED = 200     # Pixels per second 
GRAVITY_ACCELERATION = 2000  # Pixels per second squared 

# --- Audio Settings --- 
SFX_VOLUME = 0.5 
BGM_VOLUME = 0.3 

# --- Colors (RGB) --- 
COLOR_BG = (0, 0, 0)         # Black 
COLOR_BOARD = (0, 0, 255)    # Blue 
COLOR_TEXT = (255, 255, 255) # White 
COLOR_P1 = (255, 0, 0)       # Red ('X') 
COLOR_P2 = (255, 255, 0)     # Yellow ('O') 
HOVER_ALPHA = 156            # Transparency for hover effect 
OVERLAY_ALPHA = 150          # Transparency for Game Over screen 

# --- Button Colors (RGB) ---
# Default / Primary (常规主按钮，如：Start, Confirm, Forward)
BTN_PRIMARY = (0, 122, 204)          # 深海蓝
BTN_PRIMARY_HOVER = (51, 153, 255)   # 悬停：亮蓝

# Success / Action (积极操作，如：Play, Resume)
BTN_SUCCESS = (40, 167, 69)          # 森林绿
BTN_SUCCESS_HOVER = (33, 136, 56)    # 悬停：深绿

# Danger / Destructive (危险或重置操作，如：Quit, Restart)
BTN_DANGER = (220, 53, 69)           # 警示红
BTN_DANGER_HOVER = (200, 35, 51)     # 悬停：深红

# Warning (警告或回退操作，如：Undo)
BTN_WARNING = (255, 193, 7)          # 亮橙黄
BTN_WARNING_HOVER = (224, 168, 0)    # 悬停：深橙

# Neutral / Secondary (次要或中立操作，如：Back, Settings)
BTN_NEUTRAL = (108, 117, 125)        # 工业灰
BTN_NEUTRAL_HOVER = (90, 98, 104)    # 悬停：深灰

# Info (信息类按钮，如：Help, Rules)
BTN_INFO = (23, 162, 184)            # 青色
BTN_INFO_HOVER = (19, 132, 150)      # 悬停：深青

# Disabled (禁用的按钮)
BTN_DISABLED = (150, 150, 150)       # 浅灰
BTN_DISABLED_HOVER = (150, 150, 150) # 禁用状态悬停不变色

# --- AI & Scoring Settings --- 
AI_DEPTH_HARD = 6            # How many moves ahead the Hard AI looks 

# AI Scoring Weights 
SCORE_WIN = 10000000 
SCORE_IMMEDIATE_THREAT = 50000 
SCORE_PHANTOM_THREAT = 5000 
SCORE_STRUCTURE = 500 

SCORE_BLOCK_URGENT = -80000 
SCORE_PHANTOM_BLOCK = -8000 
SCORE_OPP_STRUCTURE = -800 

SCORE_CENTER_COL = 150 
SCORE_ADJACENT_COL = 50 

test_board_horizontal_bug = [
        # 翻转前：这是一盘刻意构造的悬空局
        ['.', '.', 'X', '.', '.', '.', '.', '.'], # Row 0
        ['.', '.', 'O', '.', '.', '.', '.', '.'], # Row 1
        ['.', '.', 'X', '.', '.', '.', '.', '.'], # Row 2
        ['.', '.', 'X', 'O', 'O', 'O', 'O', '.'], # Row 3
        ['.', '.', '.', 'X', 'X', 'X', 'X', '.'], # Row 4
        ['.', '.', 'X', '.', '.', '.', '.', '.'], # Row 5
        ['.', '.', '.', '.', '.', '.', '.', '.'], # Row 6
        ['.', '.', '.', '.', '.', '.', '.', '.']  # Row 7
    ]