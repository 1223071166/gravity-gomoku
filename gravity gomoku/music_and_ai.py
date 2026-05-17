import config
import pygame
import os
import random
import math
class MusicController:
    def __init__(self):
        pygame.mixer.init()
        self.base_path = os.path.dirname(__file__)
        drop_path = os.path.join(self.base_path, "chess_drop.wav")
        doudizhu_path = os.path.join(self.base_path, "doudizhu.mp3")
        gomoku_path = os.path.join(self.base_path, "gomoku.mp3")
        try:
            self.sfx_drop = pygame.mixer.Sound(drop_path)
            #self.sfx_win = pygame.mixer.Sound("win.wav")
            # Lower the volume a bit (0.0 to 1.0)
            self.sfx_drop.set_volume(config.SFX_VOLUME) 
        except FileNotFoundError:
            print("Warning: SFX files not found. Sounds disabled.")
            self.sfx_drop = None
            #self.sfx_win = None
        # 2. Setup Background Music Playlist
        self.playlist = [doudizhu_path,gomoku_path, "Off"]
        self.current_track_index = 0
        self.play_current_music() # Start the first track
    def play_current_music(self):
        """Helper method to handle the music streaming."""
        track = self.playlist[self.current_track_index]
        if track == "Off":
            pygame.mixer.music.stop()
        else:
            try:
                pygame.mixer.music.load(track)
                pygame.mixer.music.play(-1) # -1 means loop infinitely
                pygame.mixer.music.set_volume(config.BGM_VOLUME) # Keep BGM quieter than SFX
            except pygame.error:
                print(f"Warning: Could not load music file {track}")
    def play_soundeffect(self, effect_name):
        """Plays a sound effect by name."""
        if effect_name == "DROP" and self.sfx_drop:
            self.sfx_drop.play()
class AIPlayer:
    def __init__(self, piece,difficulty="EASY"):
        self.piece = piece
        self.difficulty = difficulty
        self.opponent_piece = 'O' if piece == 'X' else 'X'
    def is_playable(self, board, r, c):
        """Checks if a specific coordinate is a valid drop target right now."""
        # It's playable if it's on the very bottom row
        if r == board.rows - 1:
            return True
        # Or if the space directly below it is NOT empty
        if board.grid[r+1][c] != '.':
            return True
        return False
    def evaluate_window(self, board, window_coords, piece, opponent_piece, win_length):
        """Scores a line, differentiating between immediate threats and future threats."""
        score = 0
        
        window = [board.grid[r][c] for r, c in window_coords]
        
        piece_count = window.count(piece)
        empty_count = window.count('.')
        opp_count = window.count(opponent_piece)

        # AI OFFENSE
        if piece_count == win_length:
            score += config.SCORE_WIN  # Absolute win (Increased to prevent any math overlaps)
            
        elif piece_count == win_length - 1 and empty_count == 1:
            empty_index = window.index('.')
            empty_r, empty_c = window_coords[empty_index]
            
            if self.is_playable(board, empty_r, empty_c):
                score += config.SCORE_IMMEDIATE_THREAT   # Immediate threat (I can win next turn)
            else:
                score += config.SCORE_PHANTOM_THREAT    # Phantom threat (Good setup, forces opponent to be careful)
                
        elif piece_count == win_length - 2 and empty_count == 2:
            score += config.SCORE_STRUCTURE         # Building structure

        # AI DEFENSE
        if opp_count == win_length - 1 and empty_count == 1:
            empty_index = window.index('.')
            empty_r, empty_c = window_coords[empty_index]
            
            if self.is_playable(board, empty_r, empty_c):
                score += config.SCORE_BLOCK_URGENT   # RED ALERT: Must block! (Slightly higher than AI's 50k to prioritize survival)
            else:
                # Phantom Threat.
                # We give this a solid negative score to recognize the danger, 
                # but Minimax will handle avoiding playing directly underneath it.
                score += config.SCORE_PHANTOM_BLOCK   
                
        elif opp_count == win_length - 2 and empty_count == 2:
            score += config.SCORE_OPP_STRUCTURE         # Opponent is building structure

        return score
    def score_position(self, board):
        score = 0
        win_length = board.win_condition

        # 1. Center column preference & Positional weights
        # Heavily increased. Center control is vital in gravity games.
        center_col = board.cols // 2
        for r in range(board.rows):
            if board.grid[r][center_col] == self.piece:
                score += config.SCORE_CENTER_COL  # Strongly encourage playing in the absolute center
            elif board.grid[r][center_col] == self.opponent_piece:
                score -= config.SCORE_CENTER_COL

        # Optional: Add slight weight for columns adjacent to the center
        # to encourage clustering pieces near the middle.
        for c in [center_col - 1, center_col + 1]:
            if 0 <= c < board.cols:
                for r in range(board.rows):
                    if board.grid[r][c] == self.piece:
                        score += config.SCORE_ADJACENT_COL
                    elif board.grid[r][c] == self.opponent_piece:
                        score -= config.SCORE_ADJACENT_COL

        # 2. Horizontal Scoring
        for r in range(board.rows):
            for c in range(board.cols - win_length + 1):
                window_coords = [(r, c+i) for i in range(win_length)]
                score += self.evaluate_window(board, window_coords, self.piece, self.opponent_piece, win_length)

        # 3. Vertical Scoring
        for c in range(board.cols):
            for r in range(board.rows - win_length + 1):
                window_coords = [(r+i, c) for i in range(win_length)]
                score += self.evaluate_window(board, window_coords, self.piece, self.opponent_piece, win_length)

        # 4. Positive Diagonal Scoring
        for r in range(board.rows - win_length + 1):
            for c in range(board.cols - win_length + 1):
                window_coords = [(r+i, c+i) for i in range(win_length)]
                score += self.evaluate_window(board, window_coords, self.piece, self.opponent_piece, win_length)

        # 5. Negative Diagonal Scoring
        for r in range(board.rows - win_length + 1):
            for c in range(board.cols):
                if c - win_length + 1 >= 0:
                    window_coords = [(r+i, c-i) for i in range(win_length)]
                    score += self.evaluate_window(board, window_coords, self.piece, self.opponent_piece, win_length)

        return score
    def minimax(self, board, depth, alpha, beta, maximizingPlayer):
        # 1. Check if the game is over or we reached our depth limit
        valid_cols = [c for c in range(board.cols) if board.get_drop_row(c) is not None]
        is_terminal = len(valid_cols) == 0
        
        # Did someone just win on the previous turn?
        if len(board.history) > 0:
            last_r, last_c = board.history[-1]
            last_piece = board.grid[last_r][last_c]
            if board.check_win(last_r, last_c, last_piece):
                if last_piece == self.piece:
                    return (None, 1000000000) # AI wins! Huge score
                elif last_piece == self.opponent_piece:
                    return (None, -1000000000) # Human wins! Terrible score
                    
        if depth == 0 or is_terminal:
            if is_terminal:
                return (None, 0) # Tie game
            else:
                return (None, self.score_position(board)) # Guess the score

        # 2. AI's Turn (Maximizing Score)
        if maximizingPlayer:
            value = -math.inf
            best_col = random.choice(valid_cols) # Fallback
            for col in valid_cols:
                # Simulate the move
                board.drop_piece(col, self.piece)
                # Dive into the future (now it's the human's turn to minimize)
                new_score = self.minimax(board, depth - 1, alpha, beta, False)[1]
                # Take the piece back!
                board.undo()
                
                if new_score > value:
                    value = new_score
                    best_col = col
                # Alpha-Beta Pruning: Stop searching if we found a better branch already
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
            return best_col, value

        # 3. Human's Turn (Minimizing Score)
        else:
            value = math.inf
            best_col = random.choice(valid_cols)
            for col in valid_cols:
                board.drop_piece(col, self.opponent_piece)
                new_score = self.minimax(board, depth - 1, alpha, beta, True)[1]
                board.undo()
                
                if new_score < value:
                    value = new_score
                    best_col = col
                beta = min(beta, value)
                if alpha >= beta:
                    break
            return best_col, value
    def choose_move(self, board):
        valid_cols = []
        for c in range(board.cols):
            if board.get_drop_row(c) is not None:
                valid_cols.append(c)
                
        if not valid_cols:
            return None
        """Placeholder AI: Just drops the piece in the first non-full column it finds."""
        if self.difficulty == "EASY":
            return random.choice(valid_cols)
        if self.difficulty == "MEDIUM":
            # Step one: Check if AI can win in the next move
            for c in valid_cols:
                r = board.get_drop_row(c)
                if board.check_win(r,c,self.piece):
                    return c
            # Step two: Check if opponent can win in the next move, and block it
            for c in valid_cols:
                r = board.get_drop_row(c)
                if board.check_win(r,c,self.opponent_piece):
                    return c
            return random.choice(valid_cols)
        if self.difficulty == "HARD":
            DEPTH = 4 
            # Start the minimax calculation
            col, minimax_score = self.minimax(board, DEPTH, -math.inf, math.inf, True)
            if col is not None:
                return col
            else:
                return random.choice(valid_cols) # Failsafe