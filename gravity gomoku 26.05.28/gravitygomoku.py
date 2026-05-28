import sys
import os
import pygame
import multiprocessing
from multiprocessing import Process,Queue,Value
import queue
from enum import Enum, auto

from music_and_ai import MusicController, AIPlayer
from party_mode import Flipper
import ui_components
from ui_components import Button, ViewAssistant
import config
show = {}
show['X'] = "RED"
show['O'] = "YELLOW"
class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    ANIMATING = auto()
    AI_THINKING = auto()
    FULL = auto()
    SETTINGS = auto()
    GAME_OVER = auto()

class Chess:
    def __init__(self,piece='.',available=True,drop_event = None,freezed=False):
        self.piece = piece
        self.available = available
        self.drop_event = drop_event
        self.freezed = freezed
    #availavle = False的棋子可以正常显示，但是不参与胜负判定
    def get_piece(self):
        return self.piece
    def get_event(self):
        return self.drop_event
    def set_available(self,available):
        self.available = available
    def is_freezed(self):
        return self.freezed
class Board:
    def __init__(self, rows=10, cols=10, win_condition=5):
        """
        Initialize the board. By parameterizing rows, cols, and win_condition,
        you leave room to easily change it from Connect-4 to Connect-5 or others.
        """
        self.rows = rows
        self.cols = cols
        self.win_condition = win_condition
        # Use '.' for empty spaces, 'X' and 'O' for players
        self.grid = [[Chess() for _ in range(cols)] for _ in range(rows)]
        self.history =[]
    def get_drop_row(self, col):
        """Returns the row index where a piece would land, or None if full."""
        if col < 0 or col >= self.cols or self.grid[0][col].piece != '.':
            return None
        # Loop backwards from bottom to top
        for r in range(self.rows - 1, -1, -1):
            if self.grid[r][col].piece == '.':
                return r
        return None
    def drop_piece(self, col, piece):
        """
        The Gravity Mechanic: Start from the bottom row and go up.
        Find the first empty slot and place the piece.
        """
        if col < 0 or col >= self.cols:
            return False, "Column out of bounds."
        
        if self.grid[0][col].piece != '.':
            return False, "Column is full."

        # Loop backwards from bottom (self.rows - 1) to top (0)
        for r in range(self.rows - 1, -1, -1):
            if self.grid[r][col].piece == '.':
                self.grid[r][col] = Chess(piece)
                self.history.append((r,col))
                return True, (r, col) # Return success and the coordinate
                
        return False, "Error placing piece."
    def hard_drop_piece(self,row,col,piece):
        if self.grid[row][col].piece == '.':
            if isinstance(piece,str):
                self.grid[row][col] = Chess(piece)
            elif isinstance(piece,Chess):
                self.grid[row][col] = piece
            else:
                return False, "Invalid piece type."
            self.history.append((row,col))
    def undo(self):
        if not self.history:
            return False
        last_r, last_col = self.history.pop()
        self.grid[last_r][last_col].piece = '.' # Clear the piece
        return True
    def check_win(self, row, col, piece):
        """
        Checks if the last dropped piece resulted in a win.
        It checks in 4 directions: Horizontal, Vertical, and two Diagonals.
        """
        directions = [
            (0, 1),   # Horizontal
            (1, 0),   # Vertical
            (1, 1),   # Diagonal down-right
            (1, -1)   # Diagonal down-left
        ]

        for dr, dc in directions:
            count = 1 # Count the piece just placed
            
            # Check one way (e.g., right, down, etc.)
            r, c = row + dr, col + dc
            while 0 <= r < self.rows and 0 <= c < self.cols and self.grid[r][c].piece == piece and self.grid[r][c].available:
                count += 1
                r += dr
                c += dc
                
            # Check the opposite way (e.g., left, up, etc.)
            r, c = row - dr, col - dc
            while 0 <= r < self.rows and 0 <= c < self.cols and self.grid[r][c].piece == piece and self.grid[r][c].available:
                count += 1
                r -= dr
                c -= dc

            if count >= self.win_condition:
                return True
                
        return False
    def show_win_pieces(self, row, col):
        """
        Returns a list of (row, col) tuples that form the winning line.
        """
        piece = self.grid[row][col].piece
        if piece == '.': 
            return [] # 安全判定：如果是空格则直接返回空

        directions = [
            (0, 1),   # Horizontal
            (1, 0),   # Vertical
            (1, 1),   # Diagonal down-right
            (1, -1)   # Diagonal down-left
        ]

        for dr, dc in directions:
            # 每次检查一个新方向时，先把刚落下的这颗子装进列表
            winning_line = [(row, col)] 
            
            # 正向检查
            r, c = row + dr, col + dc
            while 0 <= r < self.rows and 0 <= c < self.cols and self.grid[r][c].piece == piece and self.grid[r][c].available:
                winning_line.append((r, c))
                r += dr
                c += dc
                
            # 反向检查
            r, c = row - dr, col - dc
            while 0 <= r < self.rows and 0 <= c < self.cols and self.grid[r][c].piece == piece and self.grid[r][c].available:
                winning_line.append((r, c))
                r -= dr
                c -= dc

            # 如果这条线上的棋子数量达标，直接返回这组坐标
            if len(winning_line) >= self.win_condition:
                return winning_line
                
        return [] # 如果没赢，返回空列表

    def copy(self):
        board_copy = Board(self.rows, self.cols, self.win_condition)
        for r in range(self.rows):
            for c in range(self.cols):
                old_chess = self.grid[r][c]
                
                board_copy.grid[r][c] = old_chess
        board_copy.history = list(self.history)
        return board_copy
    def get_piece(self,row,col):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col].piece
        return None
    def delete_piece(self,row,col):
        #这里并不会删掉历史记录，所以只能在flipper里调用该函数
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.grid[row][col] = Chess()
    def clear_history(self):
        self.history = []
    def reverse_grid(self):
        self.grid = self.grid[::-1]
    def get_grid(self):
        return [[chess_obj.piece for chess_obj in row] for row in self.grid]
    def modify_grid(self,row,col,piece):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.grid[row][col]= Chess(piece)
    def get_history_move(self):
        if not self.history:
            return None
        return self.history[-1]
    def get_chess_obj(self, row, col):
        """返回具体的 Chess 对象，用于读取 drop_event 等高级属性"""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col]
        return None
    
    def load_grid(self,grid):
        """"Loads a new grid configuration. This can be used for resetting the board or loading from a saved state."""
        #注意：传入的是8*8原始字符数组；暂没法考虑步数和历史记录问题，仅用来测试特点功能
        for r in range(self.rows):
            for c in range(self.cols):
                self.grid[r][c] = Chess(grid[r][c])
        
    def disable_all(self):
        for r in range(self.rows):
            for c in range(self.cols):
                self.grid[r][c].available = False
    
    #加入落子时的一些特殊事件函数
    def bomb(self):
        #读取刚下落的棋子坐标，炸毁3*3范围内的所有棋子
        row,col = self.get_history_move()
        for r in range(max(0,row-1),min(self.rows,row+2)):
            for c in range(max(0,col-1),min(self.cols,col+2)):
                self.modify_grid(r,c,'.')
    def is_freezed(self,r,c):
        return self.grid[r][c].is_freezed()
    def freeze(self,r,c):
        if self.get_piece(r,c) != '.':
            self.grid[r][c].freezed = True
            self.grid[r][c].available = False
def _check_button_available(command,vars):
        if command == "FORWARD" and vars['doubleai_mode']:
            return True
        if command == "RESTART" and not vars['doubleai_mode']:
            return True
        if command == "FLIP" and vars['party_mode']:
            return True
        if command == "BOMB" and vars['party_mode'] and not vars['doubleai_mode']:
            return True
        if command == "FREEZE" and vars['party_mode'] and not vars['doubleai_mode']:
            return True
        return False
class View:
    def __init__(self, board,callbacks_map):
        self.callbacks_map = callbacks_map
        pygame.init()
        pygame.font.init() # Initialize fonts
        self.font = pygame.font.SysFont("monospace", 30, bold=True)
        self.square_size = config.SQUARE_SIZE
        self.radius = int(self.square_size / 2 - config.PIECE_RADIUS_OFFSET)
        # 一个game_btn里的元素有数字和按钮本身，还有按钮的是否有条件绘制，数字会标识按钮应该显示在从左往右第几个位置
        self.btn_col = 3 #当前每一行最多会出现三个按钮
        self.btn_row = 1 #当前最多会出现一行按钮
        self.game_btns = [
            (1,1,Button(0, 0, 10, 10, "Undo", (100, 100, 100), (150, 150, 150), self.font, "UNDO",self.callbacks_map.get("UNDO")),"ALWAYS"),
            (1,2,Button(0, 0, 10, 10, "Restart", (150, 50, 50), (200, 80, 80), self.font, "RESTART",self.callbacks_map.get("RESTART")),"OPTIONAL"),
            (1,3,Button(0,0,10,10,"Back",(150,20,20),(170,10,10),self.font,"BACK",self.callbacks_map.get("BACK")),"ALWAYS"),
            (1,2,Button(0, 0, 10, 10, "Forward", (150, 50, 50), (200, 80, 80), self.font, "FORWARD",self.callbacks_map.get("FORWARD")),"OPTIONAL"),
            (2,1,Button(0, 0, 10, 10, "Flip", config.BTN_WARNING, config.BTN_WARNING_HOVER, self.font, "FLIP",self.callbacks_map.get("FLIP")),"OPTIONAL"),
            (2,2,Button(0, 0, 10, 10, "Bomb", config.BTN_SUCCESS, config.BTN_SUCCESS_HOVER, self.font, "BOMB",self.callbacks_map.get("BOMB")),"OPTIONAL"),
            (2,3,Button(0, 0, 10, 10, "Freeze", config.BTN_PRIMARY, config.BTN_PRIMARY_HOVER, self.font, "FREEZE",self.callbacks_map.get("FREEZE")),"OPTIONAL")
        ]
        self.btn_text = {} #这里会存一些能更改名字的按钮它们的文本
        self.btn_text["party_mode"] = "Party Mode: Off"
        self.btn_text["toggle_music"] = "Music: Track1"
        # Call resize to set up the actual window dimensions and position buttons
        self.resize(board)
        pygame.display.set_caption("Gravity Gomoku")
        self.screen_copied = False

        self.ai_display_time = 0
    def resize(self, board):
        """Adjusts the window size and repositions all buttons based on board dimensions."""
        self.width = board.cols * self.square_size
        self.height = (board.rows + 1 + self.btn_row) * self.square_size 
        
        self.screen = pygame.display.set_mode((self.width, self.height))
        
        # Reposition Game Buttons at the bottom
        
        delta_width = self.width // self.btn_col
        for j,i,btn,condition in self.game_btns:
            btn_y = (board.rows + j) * self.square_size   
            btn.rect.update((i-1)*delta_width, btn_y, delta_width, self.square_size)
        # Initialize/Reposition Menu Buttons
        font_sm = pygame.font.SysFont("monospace", 16, bold=True)
        bw, bh = 240, 40
        cx = self.width // 2 - bw // 2
        
        self.menu_btns = [
            Button(cx, 130, bw, bh, "Player vs Player", (50, 150, 50), (80, 200, 80), font_sm, "START",self.callbacks_map.get("START")),
            Button(cx, 180, bw, bh, "Player vs AI", (80, 30, 80), (120, 70, 120), font_sm, "START_AI",self.callbacks_map.get("START_AI")),
            Button(cx, 230, bw, bh, "AI vs AI", (20, 30, 80), (50, 70, 120), font_sm, "AI_AI",self.callbacks_map.get("AI_AI")),
            # --- NEW MUSIC BUTTON ---
            Button(cx, 280, bw, bh, self.btn_text["toggle_music"], (100, 50, 150), (150, 80, 200), font_sm, "TOGGLE_MUSIC",self.callbacks_map.get("TOGGLE_MUSIC")),
            # (Shift the Y-coordinates of the remaining buttons down by 50)
            Button(cx, 330, bw, bh, self.btn_text["party_mode"], config.BTN_DANGER, config.BTN_DANGER_HOVER, font_sm, "PARTY_MODE",self.callbacks_map.get("PARTY_MODE")),
            Button(cx, 380, bw, bh, "Settings", (100, 100, 150), (150, 150, 200), font_sm, "OPEN_SETTINGS", self.callbacks_map.get("OPEN_SETTINGS"))
        ]
    def display(self, board, state, current_piece, animating_piece,vars):
        self.screen.fill(config.COLOR_BG) # Clear the screen
        if self.screen_copied == True:
            self.screen_copied = False
        
        if state == GameState.MENU:
            # Draw Main Menu Title and Buttons
            title = self.font.render("GRAVITY GOMOKU", True, (255, 255, 0))
            self.screen.blit(title, title.get_rect(center=(self.width/2, 60)))
            
            for btn in self.menu_btns:
                btn.draw(self.screen)
                
            pygame.display.flip()
            return # Skip drawing the board
        if state == GameState.SETTINGS:
            title = self.font.render("SETTINGS", True, (255, 255, 0))
            self.screen.blit(title, title.get_rect(center=(self.width/2, 60)))
            for btn in hasattr(self, 'settings_btns') and self.settings_btns or []:
                btn.draw(self.screen)
            pygame.display.flip()
            return
        
        # 1. Draw the column numbers at the very top
        for c in range(board.cols):
            label = self.font.render(str(c+1), True, (255, 255, 255))
            text_rect = label.get_rect(center=(c * self.square_size + self.square_size/2, self.square_size/2))
            self.screen.blit(label, text_rect)
        
        # Draw game buttons
        for j,i,btn,condition in self.game_btns:
            if condition == "OPTIONAL":
                if not _check_button_available(btn.command,vars):
                    continue 
            btn.draw(self.screen)

        # 2. Draw the board background and placed pieces
        for c in range(board.cols):
            for r in range(board.rows):
                rect_x = c * self.square_size
                rect_y = (r + 1) * self.square_size 
                pygame.draw.rect(self.screen, config.COLOR_BOARD, (rect_x, rect_y, self.square_size, self.square_size))
                piece = board.get_piece(r,c)
                color = (0, 0, 0)
                if piece == 'X': color = config.COLOR_P1
                elif piece == 'O': color = config.COLOR_P2
                    
                center_x = int(rect_x + self.square_size / 2)
                center_y = int(rect_y + self.square_size / 2)
                pygame.draw.circle(self.screen, color, (center_x, center_y), self.radius)
                
                if piece != '.' and board.is_freezed(r,c):
                    self._draw_freeze_effect(board, center_x, center_y)
        
        #3. Draw the hover effect
        if state == GameState.PLAYING and len(animating_piece) == 0 and vars['doubleai_mode'] == False and vars['is_ai_turn'] == False:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            if not vars['freeze']:
                self._draw_hover_effect(board,mouse_x,mouse_y,current_piece,vars)
            else:
                self._draw_freeze_effect(board,mouse_x,mouse_y,alpha=130)
            
                    
        # 4. Draw the falling piece (if we are animating)
        if animating_piece:
            for piece in animating_piece:
                color = config.COLOR_P1 if piece['piece'].piece == 'X' else config.COLOR_P2
                pygame.draw.circle(self.screen, color, (piece['x'], int(piece['y'])), self.radius)
                if piece.get('drop_event'):
                    center_x = piece['x']
                    center_y = int(piece['y'])
                    self.draw_bomb_decoration(self.screen, center_x, center_y)

        # 5. Draw Game Over Overlay
        if state == GameState.GAME_OVER:
            self.draw_win_highlight(board.show_win_pieces(*board.get_history_move()))
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150)) 
            self.screen.blit(overlay, (0, 0))
            
            win_text = self.font.render(f"Player {show[current_piece]} Wins!", True, (255, 255, 255))
            self.screen.blit(win_text, win_text.get_rect(center=(self.width/2, self.height/2)))
        
        if state == GameState.FULL:
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150)) 
            self.screen.blit(overlay, (0, 0))
            
            win_text = self.font.render("The board is full!", True, (255, 255, 255))
            self.screen.blit(win_text, win_text.get_rect(center=(self.width/2, self.height/2)))
    
    def _draw_hover_effect(self,board,mouse_x,mouse_y,current_piece,vars):
        if mouse_y < (board.rows + 1) * self.square_size: 
                col = int(mouse_x / self.square_size)
                target_row = board.get_drop_row(col)   
                if target_row is not None:
                    hover_color = (255, 0, 0) if current_piece == 'X' else (255, 255, 0)
                    hover_center_x = int(col * self.square_size + self.square_size / 2)
                    hover_center_y = (target_row + 1) * self.square_size + self.square_size / 2
                    hover_piece = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
                    pygame.draw.circle(hover_piece, (*hover_color, config.HOVER_ALPHA), (self.radius, self.radius), self.radius)  
                    if vars.get('bomb'):
                        self.draw_bomb_decoration(hover_piece, self.radius, self.radius, config.HOVER_ALPHA)
                    self.screen.blit(hover_piece, (hover_center_x - self.radius, hover_center_y - self.radius))
    def _draw_freeze_effect(self, board, mouse_x, mouse_y,alpha=170):
        # 确保鼠标在棋盘区域内
        if mouse_y < (board.rows + 1) * self.square_size and mouse_y >= self.square_size: 
            col = int(mouse_x / self.square_size)
            row = int(mouse_y / self.square_size) - 1   
            
            # 安全检查：确保计算出的行列在棋盘范围内
            if 0 <= col < board.cols and 0 <= row < board.rows:
                if board.get_piece(row, col) == '.':
                    return  
                # 1. 计算当前格子的左上角坐标
                rect_x = col * self.square_size
                rect_y = (row + 1) * self.square_size
                
                # 2. 创建一个与格子等大的半透明 Surface
                freeze_surface = pygame.Surface((self.square_size, self.square_size), pygame.SRCALPHA)
                
                # 3. 冰冻主题色配置
                # 浅青色/冰蓝色 (R, G, B, Alpha)
                ice_fill_color = (135, 206, 235, alpha)  # Alpha 控制透明度，130 呈现出半透明质感
                ice_border_color = (224, 255, 255, 200) # 边缘反光，偏白且更不透明
                
                # 4. 绘制冰块主体
                freeze_surface.fill(ice_fill_color)
                
                # 5. 绘制冰块反光边框 (线宽为 3)
                pygame.draw.rect(freeze_surface, ice_border_color, (0, 0, self.square_size, self.square_size), 3)
                
                # 6. 将冰块特效贴到屏幕的对应位置
                self.screen.blit(freeze_surface, (rect_x, rect_y))
    def update_settings_btns(self, settings):
        """根据当前参数，动态生成设置界面的按钮"""
        font_sm = pygame.font.SysFont("monospace", 16, bold=True)
        bw, bh = 240, 40
        cx = self.width // 2 - bw // 2
        
        self.settings_btns = [
            Button(cx, 130, bw, bh, f"Board Rows: {settings['rows']}", (50, 150, 50), (80, 200, 80), font_sm, "SET_R", self.callbacks_map.get("SET_R")),
            Button(cx, 180, bw, bh, f"Board Cols: {settings['cols']}", (50, 150, 50), (80, 200, 80), font_sm, "SET_C", self.callbacks_map.get("SET_C")),
            Button(cx, 230, bw, bh, f"Win Cond: {settings['win']}", (50, 150, 50), (80, 200, 80), font_sm, "SET_W", self.callbacks_map.get("SET_W")),
            Button(cx, 280, bw, bh, f"AI Depth: {settings['ai_depth']}", (80, 30, 80), (120, 70, 120), font_sm, "SET_D", self.callbacks_map.get("SET_D")),
            Button(cx, 380, bw, bh, "Restore Defaults", (150, 100, 50), (200, 150, 80), font_sm, "RESTORE", self.callbacks_map.get("RESTORE")),
            Button(cx, 430, bw, bh, "Apply & Back", (150, 50, 50), (200, 80, 80), font_sm, "APPLY", self.callbacks_map.get("APPLY_SETTINGS"))
        ]
    def get_dark_screen_copy(self,alpha=180):
        self.screencopy = self.screen.copy() 
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        self.screencopy.blit(overlay, (0, 0))
   
    def _display_ai_process(self,process,bar_color,delta_time=0):
         self.ai_display_time += pygame.time.get_ticks()
         if(self.ai_display_time >= delta_time):
            self.ai_display_time = 0
            bar_x = 0
            bar_y = int(2/3 * self.square_size)
            bar_width = int(process * self.width)
            bar_height = int(1/3 * self.square_size)
            pygame.draw.rect(self.screen, bar_color, (bar_x, bar_y, bar_width, bar_height))
    def draw_win_highlight(self, winning_pieces):
        """在获胜的五颗（或多颗）棋子上绘制金色光环高亮"""
        if not winning_pieces:
            return
            
        for r, c in winning_pieces:
            # 计算圆心坐标（注意 y 轴要加 1，因为最上面有一行数字）
            center_x = int(c * self.square_size + self.square_size / 2)
            center_y = int((r + 1) * self.square_size + self.square_size / 2)
            
            # 画一个金色的圆环，半径比棋子稍大一点，线宽为 4
            highlight_color =  config.BTN_SUCCESS
            pygame.draw.circle(self.screen, highlight_color, (center_x, center_y), self.radius + 4, 4)
    def draw_bomb_decoration(self, surface, center_x, center_y, alpha=255):
        """在棋子上叠加炸弹的视觉元素（黑色内圈 + 橙色引信）"""
        # 炸弹主体（黑灰色）
        pygame.draw.circle(surface, (50, 50, 50, alpha), (center_x, center_y), int(self.radius * 0.6))
        # 引信火花（橙红色）
        spark_x = center_x + int(self.radius * 0.3)
        spark_y = center_y - int(self.radius * 0.4)
        pygame.draw.circle(surface, (255, 100, 0, alpha), (spark_x, spark_y), int(self.radius * 0.25))
        # 内部高亮核心（亮黄色）
        pygame.draw.circle(surface, (255, 255, 0, alpha), (spark_x, spark_y), int(self.radius * 0.1))
def _process_ai_thinking(ai,board_copy,session_id,res_queue,ai_process):
        ai.process = ai_process 
        col_input = ai.choose_move(board_copy)     
        res_queue.put((session_id,col_input))

class ButtonEvent:
    def __init__(self,controller):
        self.ctr = controller
    # === 游戏主菜单 逻辑集 ===
    def start(self):
        self.ctr.state = GameState.PLAYING
        self.ctr.vars['ai_mode'] = False
        self.ctr.vars['doubleai_mode'] = False
    def start_ai(self):
        self.ctr.vars['doubleai_mode'] = False
        # 替换为 View 原生弹窗
        self.ctr.vars['player_first'] = ui_components.ask_yes_no("Choose Turn", "Do you want to go first?",self.ctr.viewer)
        diff_choice = ui_components.ask_integer(
            "AI Difficulty", 
            "Select AI Level:\n1 : Easy\n2 : Medium\n3 : Hard", 
            minvalue=1, maxvalue=3,viewer=self.ctr.viewer
        )
        if diff_choice is not None:
            difficulty_map = {1: "EASY", 2: "MEDIUM", 3: "HARD"}
            selected_diff = difficulty_map[diff_choice]
            
            ai_piece = self.ctr.players[1] if self.ctr.vars['player_first'] else self.ctr.players[0]
            self.ctr.ai = AIPlayer(ai_piece, selected_diff,self.ctr.board,self.ctr.game_settings.get("ai_depth"))
            
            self.ctr.vars['ai_mode'] = True
            self.ctr.state = GameState.PLAYING
    def ai_ai(self):
        diff_choice1 = ui_components.ask_integer("AI 1 Difficulty", "Select AI 1 Level:\n1 : Easy\n2 : Medium\n3 : Hard", 1, 3,self.ctr.viewer)
        if diff_choice1 is None:
            return
        diff_choice2 = ui_components.ask_integer("AI 2 Difficulty", "Select AI 2 Level:\n1 : Easy\n2 : Medium\n3 : Hard", 1, 3,self.ctr.viewer)
        if diff_choice1 is not None and diff_choice2 is not None:
            difficulty_map = {1: "EASY", 2: "MEDIUM", 3: "HARD"}
            selected_diff1 = difficulty_map[diff_choice1]
            selected_diff2 = difficulty_map[diff_choice2]
            
            self.ctr.ai1 = AIPlayer(self.ctr.players[0], selected_diff1,self.ctr.board,self.ctr.game_settings.get("ai_depth"))
            self.ctr.ai2 = AIPlayer(self.ctr.players[1], selected_diff2,self.ctr.board,self.ctr.game_settings.get("ai_depth"))
            self.ctr.vars['ai_mode'] = False
            self.ctr.vars['doubleai_mode'] = True
            self.ctr.state = GameState.PLAYING
                             
    def toggle_music(self):
        self.ctr.viewer.btn_text["toggle_music"] = self.ctr.music.play_next_music()
        self.ctr.viewer.resize(self.ctr.board) # Trigger a resize to update button text
        
        
    def party_mode(self):
        if  self.ctr.vars['party_mode'] == False:
            self.ctr.vars['party_mode'] = True
            self.ctr.viewer.btn_row = 2 # Increase button rows to make space for party mode buttons
            self.ctr.viewer.btn_text["party_mode"] = "Party Mode: On"
            self.ctr.viewer.resize(self.ctr.board) # Trigger a resize to reposition buttons 
             # Rebind buttons to show/hide based on party mode
        else:
            self.ctr.vars['party_mode'] = False
            self.ctr.viewer.btn_row = 1 # Reset button rows
            self.ctr.viewer.btn_text["party_mode"] = "Party Mode: Off"
            self.ctr.viewer.resize(self.ctr.board)
   # ===  Settings 逻辑集 ===
    def open_settings(self):
        self.ctr.state = GameState.SETTINGS
        # 每次打开设置界面时，刷新一次按钮上显示的数字
        self.ctr.viewer.update_settings_btns(self.ctr.game_settings)

    def set_setting_rows(self):
        val = ui_components.ask_integer("Rows", "Enter board rows (5-15):", 5, 15,viewer=self.ctr.viewer)
        if val: 
            self.ctr.game_settings['rows'] = val
            self.ctr.viewer.update_settings_btns(self.ctr.game_settings)

    def set_setting_cols(self):
        val = ui_components.ask_integer("Cols", "Enter board columns (5-15):", 5, 15,viewer=self.ctr.viewer)
        if val: 
            self.ctr.game_settings['cols'] = val
            self.ctr.viewer.update_settings_btns(self.ctr.game_settings)

    def set_setting_win(self):
        val = ui_components.ask_integer("Win Cond", "Enter win condition (3-7):", 3, 7,viewer=self.ctr.viewer)
        if val: 
            self.ctr.game_settings['win'] = val
            self.ctr.viewer.update_settings_btns(self.ctr.game_settings)

    def set_setting_depth(self):
        val = ui_components.ask_integer("AI Depth", "Enter AI search depth (1-15):", 1, 15,viewer=self.ctr.viewer)
        if val: 
            self.ctr.game_settings['ai_depth'] = val
            self.ctr.viewer.update_settings_btns(self.ctr.game_settings)

    def restore_settings(self):
        self.ctr.game_settings = {'rows': 10, 'cols': 10, 'win': 5, 'ai_depth': 6}
        self.ctr.viewer.update_settings_btns(self.ctr.game_settings)

    def apply_settings(self):
        # 确认应用，用新参数重新生成棋盘，并切回菜单
        s = self.ctr.game_settings
        self.ctr.board = Board(rows=s['rows'], cols=s['cols'], win_condition=s['win'])
        self.ctr.maxturn = s['rows'] * s['cols']
        self.ctr.viewer.resize(self.ctr.board)
        self.ctr.state = GameState.MENU
    # === 游戏中按钮 逻辑集 ===
    def restart(self):
        if not self.ctr.vars['doubleai_mode'] and self.ctr.state in [GameState.PLAYING, GameState.GAME_OVER,GameState.FULL]:
            self.ctr.game_session_id += 1
            self.ctr._clear_ai_queue() # Clear any pending AI moves when restarting
            self.ctr._clear_animation()
            self.ctr.board = Board(rows=self.ctr.board.rows, cols=self.ctr.board.cols, win_condition=self.ctr.board.win_condition)
            self.ctr.current_turn = 0
            self.ctr.state = GameState.PLAYING
    def forward(self):
        if  self.ctr.vars['doubleai_mode'] and self.ctr.state == GameState.PLAYING:               
            self.ctr.state = GameState.AI_THINKING
            board_copy = self.ctr.board.copy()
            self.ctr._start_ai_process(board_copy,self.ctr.game_session_id)
    def back(self):               
        self.ctr.game_session_id += 1
        self.ctr._clear_ai_queue()
        self.ctr._clear_animation()
        self.ctr.board = Board(rows=self.ctr.board.rows, cols=self.ctr.board.cols, win_condition=self.ctr.board.win_condition)
        self.ctr.current_turn = 0
        self.ctr.state = GameState.MENU
    def undo(self):
        if self.ctr.state in[GameState.PLAYING,GameState.FULL]:
            if self.ctr.board.undo():
                self.ctr.current_turn -= 1 
                if self.ctr.state == GameState.FULL: # If we were in FULL state, undoing might free up space
                    self.ctr.state = GameState.PLAYING
            if self.ctr.vars['ai_mode'] == True:
                if self.ctr.board.undo():
                    self.ctr.current_turn -= 1                                 
    def flip(self): 
        if self.ctr.vars['party_mode'] and self.ctr.state == GameState.PLAYING:
            self.ctr.current_turn = 0
            self.ctr.state = "FLIP"
            self.ctr.flipper.flip_board(self.ctr.board)
    def bomb(self):
        if self.ctr.state == GameState.PLAYING:
            if not self.ctr.vars['bomb']:
                self.ctr.vars['bomb'] = True
            else:
                self.ctr.vars['bomb'] = False
    def freeze(self):
        if self.ctr.state == GameState.PLAYING:
            if not self.ctr.vars['freeze']:
                self.ctr.vars['freeze'] = True
            else:
                self.ctr.vars['freeze'] = False
class GameController:
    def __init__(self,r=10,c=10,w=5,players=['X','O']):
        # We can easily change parameters here for different game modes
        self.board = Board(rows=r, cols=c, win_condition=w)
        
        
        self.music = MusicController()
        self.queue = Queue()
        self.flipper = Flipper()
        self.button_eventer = ButtonEvent(self)

        
        callbacks_map = {
            "UNDO": self.button_eventer.undo,
            "RESTART": self.button_eventer.restart,
            "BACK": self.button_eventer.back,
            "FORWARD": self.button_eventer.forward,
            "FLIP": self.button_eventer.flip,
            "BOMB": self.button_eventer.bomb,
            "FREEZE": self.button_eventer.freeze,

            "START": self.button_eventer.start,
            "START_AI": self.button_eventer.start_ai,
            "AI_AI": self.button_eventer.ai_ai,
            "TOGGLE_MUSIC": self.button_eventer.toggle_music,
            "PARTY_MODE": self.button_eventer.party_mode,
            "OPEN_SETTINGS": self.button_eventer.open_settings,
            "SET_R": self.button_eventer.set_setting_rows,
            "SET_C": self.button_eventer.set_setting_cols,
            "SET_W": self.button_eventer.set_setting_win,
            "SET_D": self.button_eventer.set_setting_depth,
            "RESTORE": self.button_eventer.restore_settings,
            "APPLY_SETTINGS": self.button_eventer.apply_settings
        }
        self.viewer = View(self.board,callbacks_map)
        self.viewerassist = ViewAssistant(self.viewer)

        self.maxturn = r * c
        self.players = players
        self.current_turn = 0
        
        self.frame_rate = config.FPS
        self.fall_speed = config.INITIAL_FALL_SPEED # Pixels per frame
        
        self.game_session_id = 0
       
        self.ai_process = Value('d', 0.0)
        
        #把一坨复杂的变量放到一起管理
        self.vars ={}
        self.vars['ai_mode'] = False
        self.vars['doubleai_mode'] = False
        self.vars['is_ai_turn'] = False
        self.vars['player_first'] = False
        self.vars['party_mode'] = False
        self.vars['bomb'] = False
        self.vars['freeze'] = False
        #全局游戏设置的字典
        self.game_settings = {
            'rows': r,
            'cols': c,
            'win': w,
            'ai_depth': 6  # 默认 AI 思考深度
        }

    def _handle_board_event(self, event, view, board):
        # 1. Ask the buttons if they were clicked
        for j,i,btn,condition in view.game_btns:
           if condition == "OPTIONAL":
               if not _check_button_available(btn.command,self.vars):
                   continue
           btn.handle_event(event)
        # 2. Check if the board was clicked
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            posx, posy = event.pos
            return self.viewerassist._get_click_pos(posx,posy,board)
        # Return None if the event wasn't a relevant click (e.g., just moving the mouse)
        return None
    
    def _clear_ai_queue(self):
        """清空队列中的过期计算结果"""
        while True:
            try:
                self.queue.get_nowait()
            except queue.Empty:
                return
    def _create_animating_piece(self,col_input,target_row,piece,animating_piece,row_input = 0):
        x,y,target_y = self.viewerassist._calculate_piece_position(col_input,target_row,row_input)
        new_piece= {
            'col': col_input,
            'row': target_row,
            'piece': piece,
            'x': x,
            'y': y,
            'target_y': target_y,
            'fall_speed': config.INITIAL_FALL_SPEED,
            "drop_event" : piece.get_event()
        }
        animating_piece.append(new_piece)
    def _process_events(self, current_piece):
        # --- 2. EVENT PROCESSING PHASE ---
            for event in pygame.event.get(): # 这里必须要鼠标移动才会出现事件
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                # State: MENU
                if self.state == GameState.MENU:
                    for btn in self.viewer.menu_btns:
                        btn.handle_event(event)
                elif self.state == GameState.SETTINGS:
                    for btn in hasattr(self.viewer, 'settings_btns') and self.viewer.settings_btns or []:
                        btn.handle_event(event)   
                # State: PLAYING or GAME_OVER
                elif self.state in [GameState.PLAYING, GameState.GAME_OVER,GameState.FULL,GameState.AI_THINKING]:
                    action = self._handle_board_event(event, self.viewer, self.board)
                    if isinstance(action, tuple) and self.state == GameState.PLAYING and self.vars['doubleai_mode'] == False:
                        if self.vars['freeze']:
                            if self.board.get_piece(*action) != '.' and not self.board.is_freezed(*action):
                                self.board.freeze(*action)
                                self.vars['freeze'] = False
                                #播放音效（待做）
                            return

                        if not self.vars['is_ai_turn']:
                            col_input = action[1]
                            target_row = self.board.get_drop_row(col_input)   
                            if target_row is not None:
                            #start the animation!
                            #开启炸弹模式的话，这个子就是炸弹
                                self.state = GameState.ANIMATING
                                drop_event = None
                                if self.vars['bomb']:
                                    drop_event = self.board.bomb
                                    self.vars['bomb'] = False # Reset bomb mode after one use
                                self._create_animating_piece(col_input,target_row,Chess(current_piece,drop_event=drop_event),self.animating_piece)
    def _start_ai_process(self,board_copy,session_id):
        self.ai_process.value = 0
        if self.vars['ai_mode']:
            ai = self.ai
        elif self.vars['doubleai_mode']:
            ai = self.ai1 if self.current_turn % 2 == 0 else self.ai2
        p = Process(
            target=_process_ai_thinking, 
            args=(ai,board_copy, session_id, self.queue,self.ai_process), 
            daemon=True
        )
        p.start()
    def _update_animation(self, delta_time):
        if self.state in[ GameState.ANIMATING,"FLIP"] :
            for i in range(len(self.animating_piece) - 1, -1, -1):
                piece = self.animating_piece[i]
                piece['y'] += piece['fall_speed'] * delta_time # Move the piece down
                piece['fall_speed'] += config.GRAVITY_ACCELERATION * delta_time # Simulate acceleration due to gravity
                # Check if it hit the bottom (target row)
                if piece['y'] >= piece['target_y']:
                    self.music.play_soundeffect("DROP") # Play drop sound effect
                    # Snap it into the actual board logic
                    #因为翻转棋盘的存在，这里调用drop_piece会出问题
                    self.board.hard_drop_piece(piece['row'],piece['col'],piece['piece'])
                    self.animating_piece.pop(i)
                    #落子后如果棋子自带特殊事件，先触发它
                    if piece['drop_event']:
                        piece['drop_event']()
                    # Check for win
                    if self.board.check_win(piece['row'], piece['col'], piece['piece'].piece):
                        self.state = GameState.GAME_OVER
                        break
                    else:
                        self.current_turn += 1
                        if self.state != "FLIP":
                            self.state = GameState.PLAYING
                        if self.current_turn >= self.maxturn:
                            self.state = GameState.FULL
    def _clear_animation(self):
        self.animating_piece = []                 
    def _update_logic(self, delta_time, current_piece):
        if self.state == GameState.PLAYING and self.vars['is_ai_turn'] and self.vars['doubleai_mode'] == False:
                # Ask the AI for its column choice
                self.state = GameState.AI_THINKING
                board_copy = self.board.copy()
                self._start_ai_process(board_copy, self.game_session_id)
        elif self.state == "FLIP":
                    self.flipper.handle_flip_event(self.board,self.animating_piece,self._create_animating_piece)
                    if self.flipper.is_flipping_done:
                            self.state = GameState.PLAYING
                            self.flipper = Flipper() # Reset flipper for next time        
        elif self.state == GameState.AI_THINKING:
            try:
                session_id,col_input = self.queue.get_nowait() # Non-blocking check for AI's move
                if session_id != self.game_session_id:
                    return
                if col_input is not None:
                    target_row = self.board.get_drop_row(col_input)
                    if target_row is not None:
                        # Feed the AI's move into the exact same animation logic!
                        self.state = GameState.ANIMATING
                        self._create_animating_piece(col_input, target_row, Chess(current_piece),self.animating_piece)
            except queue.Empty:
                pass  # AI is still thinking; just wait
        # --- 3. ANIMATION LOGIC PHASE ---
        self._update_animation(delta_time)
    def _is_ai_turn(self,state,current_turn,vars):
        if vars['ai_mode'] and state == GameState.PLAYING:
                if vars['player_first'] and (current_turn % 2 == 1):
                    return True
                elif not vars['player_first'] and (current_turn % 2 == 0):
                    return True
        return False
    def _ai_process_display(self):
        if self.state == GameState.AI_THINKING:
            bar_color = config.COLOR_P1 if self.current_turn % 2 == 0 else config.COLOR_P2
            self.viewer._display_ai_process(self.ai_process.value, bar_color, delta_time=0) # Update every 0.5 seconds
    def play(self):
        clock = pygame.time.Clock()
        
        # State Machine Variables ---
        self.state = GameState.MENU 
        self.animating_piece = [] # Will store dict: {'x': int, 'y': float, 'target_y': int, 'piece': str}
        self.vars['doubleai_mode'] = False
        self.vars['is_ai_turn'] = False
        while True:
            current_piece = self.players[self.current_turn % len(self.players)]
            # Determine if it's the AI's turn (only relevant in PLAYING state)
            self.vars['is_ai_turn'] = self._is_ai_turn(self.state,self.current_turn,self.vars)
            # --- 1. RENDER PHASE ---
            self.viewer.display(self.board, self.state, current_piece, self.animating_piece,self.vars)
            self._ai_process_display()
            pygame.display.flip()
            self._process_events(current_piece)
            delta_time = clock.get_time() / 1000
            self._update_logic(delta_time, current_piece)
            # --- 4. WAIT PHASE ---
            clock.tick(self.frame_rate)
# --- Run the Game ---
if __name__ == "__main__":
    multiprocessing.set_start_method('spawn', force=True)
    game = GameController(config.DEFAULT_ROWS,config.DEFAULT_COLS,config.DEFAULT_WIN,['X','O'])

    #game.board.load_grid(config.test_board_horizontal_bug)
    game.play()