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