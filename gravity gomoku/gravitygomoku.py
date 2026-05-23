import sys
import pygame
import multiprocessing
from multiprocessing import Process,Queue,Value
import queue
from music_and_ai import MusicController, AIPlayer
import config
show = {}
show['X'] = "RED"
show['O'] = "YELLOW"
class Button:
    def __init__(self, x, y, width, height, text, default_color, hover_color, font, command=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.default_color = default_color
        self.hover_color = hover_color
        self.font = font
        self.command = command  # What to return or execute when clicked
    def draw(self, screen):
        """Draws the button, handling hover effects automatically."""
        # Get mouse position to check for hover
        mouse_pos = pygame.mouse.get_pos()
        if self.rect.collidepoint(mouse_pos):
            current_color = self.hover_color
        else:
            current_color = self.default_color
            
        pygame.draw.rect(screen, current_color, self.rect)
        
        # Render text in the center
        text_surf = self.font.render(self.text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)
    def handle_event(self, event):
        """Checks if THIS specific button was clicked."""
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: # Left click
            if self.rect.collidepoint(event.pos):
                return self.command # Return the command associated with this button
        return None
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
        self.grid = [['.' for _ in range(cols)] for _ in range(rows)]
        self.history =[]
    def get_drop_row(self, col):
        """Returns the row index where a piece would land, or None if full."""
        if col < 0 or col >= self.cols or self.grid[0][col] != '.':
            return None
        # Loop backwards from bottom to top
        for r in range(self.rows - 1, -1, -1):
            if self.grid[r][col] == '.':
                return r
        return None
    def drop_piece(self, col, piece):
        """
        The Gravity Mechanic: Start from the bottom row and go up.
        Find the first empty slot and place the piece.
        """
        if col < 0 or col >= self.cols:
            return False, "Column out of bounds."
        
        if self.grid[0][col] != '.':
            return False, "Column is full."

        # Loop backwards from bottom (self.rows - 1) to top (0)
        for r in range(self.rows - 1, -1, -1):
            if self.grid[r][col] == '.':
                self.grid[r][col] = piece
                self.history.append((r,col))
                return True, (r, col) # Return success and the coordinate
                
        return False, "Error placing piece."
    def undo(self):
        if not self.history:
            return False
        last_r, last_col = self.history.pop()
        self.grid[last_r][last_col] = '.' # Clear the piece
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
            while 0 <= r < self.rows and 0 <= c < self.cols and self.grid[r][c] == piece:
                count += 1
                r += dr
                c += dc
                
            # Check the opposite way (e.g., left, up, etc.)
            r, c = row - dr, col - dc
            while 0 <= r < self.rows and 0 <= c < self.cols and self.grid[r][c] == piece:
                count += 1
                r -= dr
                c -= dc

            if count >= self.win_condition:
                return True
                
        return False
    def copy(self):
        BoardCopy = Board(self.rows, self.cols, self.win_condition)
        BoardCopy.grid = [row[:] for row in self.grid] # Deep copy of the grid
        return BoardCopy
class View:
    def __init__(self, board):
        pygame.init()
        pygame.font.init() # Initialize fonts
        self.font = pygame.font.SysFont("monospace", 30, bold=True)
        self.square_size = config.SQUARE_SIZE
        self.radius = int(self.square_size / 2 - config.PIECE_RADIUS_OFFSET)
        # 一个game_btn里的元素有数字和按钮本身，还有按钮的是否有条件绘制，数字会标识按钮应该显示在从左往右第几个位置
        self.btn_col = 3 #当前最多会出现三个按钮
        self.game_btns = [
            (1,Button(0, 0, 10, 10, "Undo", (100, 100, 100), (150, 150, 150), self.font, "UNDO"),"ALWAYS"),
            (2,Button(0, 0, 10, 10, "Restart", (150, 50, 50), (200, 80, 80), self.font, "RESTART"),"OPTIONAL"),
            (3,Button(0,0,10,10,"Back",(150,20,20),(170,10,10),self.font,"BACK"),"ALWAYS"),
            (2,Button(0, 0, 10, 10, "Forward", (150, 50, 50), (200, 80, 80), self.font, "FORWARD"),"OPTIONAL")
        ]
        # Call resize to set up the actual window dimensions and position buttons
        self.resize(board)
        pygame.display.set_caption("Gravity Gomoku")
        self.screen_copied = False

        self.ai_display_time = 0
    def resize(self, board):
        """Adjusts the window size and repositions all buttons based on board dimensions."""
        self.width = board.cols * self.square_size
        self.height = (board.rows + 2) * self.square_size 
        
        self.screen = pygame.display.set_mode((self.width, self.height))
        
        # Reposition Game Buttons at the bottom
        btn_y = (board.rows + 1) * self.square_size
        delta_width = self.width // self.btn_col
        for i,btn,condition in self.game_btns:   
            btn.rect.update((i-1)*delta_width, btn_y, delta_width, self.square_size)
        # Initialize/Reposition Menu Buttons
        font_sm = pygame.font.SysFont("monospace", 16, bold=True)
        bw, bh = 240, 40
        cx = self.width // 2 - bw // 2
        
        self.menu_btns = [
            Button(cx, 130, bw, bh, "Player vs Player", (50, 150, 50), (80, 200, 80), font_sm, "START"),
            Button(cx, 180, bw, bh, "Player vs AI", (80, 30, 80), (120, 70, 120), font_sm, "START_AI"),
            Button(cx, 230, bw, bh, "AI vs AI", (20, 30, 80), (50, 70, 120), font_sm, "AI_AI"),
            # --- NEW MUSIC BUTTON ---
            Button(cx, 280, bw, bh, "Music: Track", (100, 50, 150), (150, 80, 200), font_sm, "TOGGLE_MUSIC"),
            # (Shift the Y-coordinates of the remaining buttons down by 50)
            Button(cx, 330, bw, bh, "Mode: 6x6 (Win 4)", (50, 50, 150), (80, 80, 200), font_sm, "SET_6"),
            Button(cx, 380, bw, bh, "Mode: 10x10 (Win 5)", (50, 50, 150), (80, 80, 200), font_sm, "SET_10"),
            Button(cx, 430, bw, bh, "Mode: Custom...", (150, 100, 50), (200, 150, 80), font_sm, "SET_CUSTOM")
        ]
    def _check_button_available(self,command,double_ai,is_ai_turn):
        if command == "FORWARD" and double_ai:
            return True
        if command == "RESTART" and not double_ai:
            return True
        return False
    def display(self, board, state, current_piece=None, animating_piece=None, double_ai=False,is_ai_turn=False):
        self.screen.fill(config.COLOR_BG) # Clear the screen
        if self.screen_copied == True:
            self.screen_copied = False
        if state == "MENU":
            # Draw Main Menu Title and Buttons
            title = self.font.render("GRAVITY GOMOKU", True, (255, 255, 0))
            self.screen.blit(title, title.get_rect(center=(self.width/2, 60)))
            
            for btn in self.menu_btns:
                btn.draw(self.screen)
                
            pygame.display.flip()
            return # Skip drawing the board
        
        # ... [KEEP YOUR EXISTING BOARD DRAWING CODE EXACTLY AS IT IS] ...
        # (Draw column numbers, undo/restart buttons, grid, falling pieces, game over overlay)
        
        # 1. Draw the column numbers at the very top
        for c in range(board.cols):
            label = self.font.render(str(c+1), True, (255, 255, 255))
            text_rect = label.get_rect(center=(c * self.square_size + self.square_size/2, self.square_size/2))
            self.screen.blit(label, text_rect)
        
        # Draw game buttons
        for i,btn,condition in self.game_btns:
            if condition == "OPTIONAL":
                if not self._check_button_available(btn.command,double_ai,is_ai_turn):
                    continue 
            btn.draw(self.screen)
        # 2. Draw the board background and placed pieces
        for c in range(board.cols):
            for r in range(board.rows):
                rect_x = c * self.square_size
                rect_y = (r + 1) * self.square_size 
                pygame.draw.rect(self.screen, config.COLOR_BOARD, (rect_x, rect_y, self.square_size, self.square_size))
                
                piece = board.grid[r][c]
                color = (0, 0, 0)
                if piece == 'X': color = config.COLOR_P1
                elif piece == 'O': color = config.COLOR_P2
                    
                center_x = int(rect_x + self.square_size / 2)
                center_y = int(rect_y + self.square_size / 2)
                pygame.draw.circle(self.screen, color, (center_x, center_y), self.radius)
        #3. Draw the hover effect
        if state == "PLAYING" and animating_piece == None and double_ai == False and is_ai_turn == False:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            if mouse_y < (board.rows + 1) * self.square_size: 
                col = int(mouse_x / self.square_size)
                target_row = board.get_drop_row(col)   
                if target_row is not None:
                    hover_color = (255, 0, 0) if current_piece == 'X' else (255, 255, 0)
                    hover_center_x = int(col * self.square_size + self.square_size / 2)
                    hover_center_y = (target_row + 1) * self.square_size + self.square_size / 2
                    hover_piece = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
                    pygame.draw.circle(hover_piece, (*hover_color, config.HOVER_ALPHA), (self.radius, self.radius), self.radius)  
                    self.screen.blit(hover_piece, (hover_center_x - self.radius, hover_center_y - self.radius))
        # 4. Draw the falling piece (if we are animating)
        if animating_piece:
            color = (255, 0, 0) if animating_piece['piece'] == 'X' else (255, 255, 0)
            pygame.draw.circle(self.screen, color, (animating_piece['x'], int(animating_piece['y'])), self.radius)

        # 5. Draw Game Over Overlay
        if state == "GAME_OVER":
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150)) 
            self.screen.blit(overlay, (0, 0))
            
            win_text = self.font.render(f"Player {show[current_piece]} Wins!", True, (255, 255, 255))
            self.screen.blit(win_text, win_text.get_rect(center=(self.width/2, self.height/2)))
        
        if state == "FULL":
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150)) 
            self.screen.blit(overlay, (0, 0))
            
            win_text = self.font.render("The board is full!", True, (255, 255, 255))
            self.screen.blit(win_text, win_text.get_rect(center=(self.width/2, self.height/2)))
    def _get_click_col(self,posx,posy,board):
        if posy < (board.rows + 1) * self.square_size: 
            col = int(posx / self.square_size)
            return col
    def ask_yes_no(self, title, prompt_text):
        """Pygame 原生的 Yes/No 弹窗"""
        clock = pygame.time.Clock()
        # 弹窗中间创建两个临时按钮
        btn_yes = Button(self.width//2 - 110, self.height//2 + 20, 100, 40, "Yes", (50, 150, 50), (80, 200, 80), self.font)
        btn_no = Button(self.width//2 + 10, self.height//2 + 20, 100, 40, "No", (150, 50, 50), (200, 80, 80), self.font)
        
        font_sm = pygame.font.SysFont("monospace", 16)

        if not self.screen_copied:
            self.get_dark_screen_copy() # Capture the current screen to use as a dimmed background for the upcoming dialogs
            self.screen_copied = True
        self.screen.fill((0, 0, 0)) # Clear the screen
        self.screen.blit(self.screencopy, (0, 0)) # Draw the darkened background
        # 画弹窗背景
        dialog_rect = pygame.Rect(self.width//2 - 150, self.height//2 - 80, 300, 160)
        pygame.draw.rect(self.screen, (50, 50, 50), dialog_rect)
        pygame.draw.rect(self.screen, (255, 255, 255), dialog_rect, 2) # 白色边框

        # 画文字
        title_surf = self.font.render(title, True, (255, 255, 0))
        self.screen.blit(title_surf, title_surf.get_rect(center=(self.width//2, self.height//2 - 50)))
        
        prompt_surf = font_sm.render(prompt_text, True, (255, 255, 255))
        self.screen.blit(prompt_surf, prompt_surf.get_rect(center=(self.width//2, self.height//2 - 10)))

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                # 检查按钮点击
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if btn_yes.rect.collidepoint(event.pos): return True
                    if btn_no.rect.collidepoint(event.pos): return False
            
            # 画按钮
            btn_yes.draw(self.screen)
            btn_no.draw(self.screen)

            pygame.display.flip()
            clock.tick(config.FPS)
    def get_dark_screen_copy(self,alpha=180):
        self.screencopy = self.screen.copy() 
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        self.screencopy.blit(overlay, (0, 0))
    def ask_integer(self, title, prompt_text, minvalue, maxvalue):
        """Pygame 原生的数字输入弹窗（修复版：带光标、焦点追踪和按键连发）"""
        clock = pygame.time.Clock()
        input_string = ""
        font_sm = pygame.font.SysFont("monospace", 16)

        btn_ok = Button(self.width//2 - 110, self.height//2 + 60, 100, 40, "OK", (50, 150, 50), (80, 200, 80), self.font)
        btn_cancel = Button(self.width//2 + 10, self.height//2 + 60, 100, 40, "Cancel", (150, 50, 50), (200, 80, 80), self.font)

        input_rect = pygame.Rect(self.width//2 - 50, self.height//2 + 15, 100, 35)
        
        # --- UI 状态变量 ---
        active = False  # 追踪输入框是否处于“激活（焦点）”状态
        
        if not self.screen_copied:
            self.get_dark_screen_copy() # Capture the current screen to use as a dimmed background for the upcoming dialogs
            self.screen_copied = True
        self.screen.fill((0, 0, 0)) # Clear the screen 
        self.screen.blit(self.screencopy, (0, 0)) # Draw the darkened background
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                
                # --- 鼠标点击检测 ---
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # 1. 检查是否点中了输入框
                    if input_rect.collidepoint(event.pos):
                        active = True
                    else:
                        active = False

                    # 2. 检查按钮
                    if btn_ok.rect.collidepoint(event.pos):
                        try:
                            val = int(input_string)
                            if minvalue <= val <= maxvalue:
                                return val
                        except ValueError:
                            pass
                    if btn_cancel.rect.collidepoint(event.pos):
                        return None
                
                # --- 键盘输入检测 (只在激活状态下生效) ---
                if event.type == pygame.KEYDOWN:
                    # --- 1. 控制键检测 (退格、回车、ESC) ---
                    if event.key == pygame.K_ESCAPE:
                        return None
                    # 支持主键盘回车和小键盘回车
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        try:
                            val = int(input_string)
                            if minvalue <= val <= maxvalue: 
                                return val
                        except ValueError:
                            pass
                    
                    # 退格键仍属于控制键，在这里处理
                    if active and event.key == pygame.K_BACKSPACE:
                        input_string = input_string[:-1]

                # --- 2. 文本输入检测 (兼容输入法上屏) ---
                if event.type == pygame.TEXTINPUT:
                    if active:
                        # event.text 包含了输入法最终提交的字符串
                        # 遍历输入（防范输入法一次性提交多个字符）
                        for char in event.text:
                            # 严格过滤：必须是数字，且总长度不超限
                            if char.isdigit() and len(input_string) < 3:
                                input_string += char

            # --- 渲染阶段 ---

            # 3. 画弹窗背景
            dialog_rect = pygame.Rect(self.width//2 - 150, self.height//2 - 120, 300, 240)
            pygame.draw.rect(self.screen, (50, 50, 50), dialog_rect)
            pygame.draw.rect(self.screen, (255, 255, 255), dialog_rect, 2)

            # 4. 画标题和提示词
            title_surf = self.font.render(title, True, (255, 255, 0))
            self.screen.blit(title_surf, title_surf.get_rect(center=(self.width//2, self.height//2 - 90)))

            lines = prompt_text.split('\n')
            for i, line in enumerate(lines):
                prompt_surf = font_sm.render(line, True, (255, 255, 255))
                self.screen.blit(prompt_surf, prompt_surf.get_rect(center=(self.width//2, self.height//2 - 50 + i*20)))

            # 5. 重点渲染：状态化输入框
            box_color = (255, 255, 255) if active else (200, 200, 200) # 激活变纯白，失去焦点变灰
            pygame.draw.rect(self.screen, box_color, input_rect)
            if active:
                pygame.draw.rect(self.screen, (255, 100, 100), input_rect, 3) # 激活时加上红色高亮边框

            display_str = input_string
            # 画文字居中
            input_surf = self.font.render(display_str, True, (0, 0, 0))
            self.screen.blit(input_surf, input_surf.get_rect(center=input_rect.center))

            # 6. 画按钮
            btn_ok.draw(self.screen)
            btn_cancel.draw(self.screen)

            pygame.display.flip()
            clock.tick(config.FPS)
    def _display_ai_process(self,process,bar_color,delta_time=0):
         self.ai_display_time += pygame.time.get_ticks()
         if(self.ai_display_time >= delta_time):
            self.ai_display_time = 0
            bar_x = 0
            bar_y = int(2/3 * self.square_size)
            bar_width = int(process * self.width)
            bar_height = int(1/3 * self.square_size)
            pygame.draw.rect(self.screen, bar_color, (bar_x, bar_y, bar_width, bar_height))
def _process_ai_thinking(ai,board_copy,session_id,res_queue,ai_process):
        ai.process = ai_process 
        col_input = ai.choose_move(board_copy)     
        res_queue.put((session_id,col_input))
class GameController:
    def __init__(self,r=10,c=10,w=5,players=['X','O']):
        # We can easily change parameters here for different game modes
        self.board = Board(rows=r, cols=c, win_condition=w)
        self.maxturn = r * c
        self.players = players
        self.current_turn = 0
        self.viewer = View(self.board)
        self.frame_rate = config.FPS
        self.fall_speed = config.INITIAL_FALL_SPEED # Pixels per frame
        self.music = MusicController()
        self.game_session_id = 0
        self.queue = Queue()
        self.ai_process = Value('d', 0.0)
    def _handle_board_event(self, event, view, board):
        # 1. Ask the buttons if they were clicked
        for i,btn,condition in view.game_btns:
           if condition == "OPTIONAL":
               if not view._check_button_available(btn.command,self.doubleai_mode,self.is_ai_turn):
                   continue
           action = btn.handle_event(event)
           if action: return action
        # 2. Check if the board was clicked
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            posx, posy = event.pos
            return view._get_click_col(posx,posy,board)
        # Return None if the event wasn't a relevant click (e.g., just moving the mouse)
        return None
    def _process_menu_events(self,event):
        for btn in self.viewer.menu_btns:
            action = btn.handle_event(event)       
            if action == "START":
                self.state = "PLAYING"
                self.ai_mode = False
                self.doubleai_mode = False
            elif action == "START_AI":
                self.doubleai_mode = False
                # 替换为 View 原生弹窗
                self.player_first = self.viewer.ask_yes_no("Choose Turn", "Do you want to go first?")
                diff_choice = self.viewer.ask_integer(
                    "AI Difficulty", 
                    "Select AI Level:\n1 : Easy\n2 : Medium\n3 : Hard", 
                    minvalue=1, maxvalue=3
                )
                if diff_choice is not None:
                    difficulty_map = {1: "EASY", 2: "MEDIUM", 3: "HARD"}
                    selected_diff = difficulty_map[diff_choice]
                    
                    ai_piece = self.players[1] if self.player_first else self.players[0]
                    self.ai = AIPlayer(ai_piece, selected_diff,self.board)
                    
                    self.ai_mode = True
                    self.state = "PLAYING"
            elif action == "AI_AI":
                diff_choice1 = self.viewer.ask_integer("AI 1 Difficulty", "Select AI 1 Level:\n1 : Easy\n2 : Medium\n3 : Hard", 1, 3)
                if diff_choice1 is None:
                    return
                diff_choice2 = self.viewer.ask_integer("AI 2 Difficulty", "Select AI 2 Level:\n1 : Easy\n2 : Medium\n3 : Hard", 1, 3)
                if diff_choice1 is not None and diff_choice2 is not None:
                    difficulty_map = {1: "EASY", 2: "MEDIUM", 3: "HARD"}
                    selected_diff1 = difficulty_map[diff_choice1]
                    selected_diff2 = difficulty_map[diff_choice2]
                    
                    self.ai1 = AIPlayer(self.players[0], selected_diff1,self.board)
                    self.ai2 = AIPlayer(self.players[1], selected_diff2,self.board)
                    
                    self.ai_mode = False
                    self.doubleai_mode = True
                    self.state = "PLAYING"
            elif action == "SET_6":
                self.board = Board(rows=6, cols=6, win_condition=4)
                self.maxturn = 6 * 6
                self.viewer.resize(self.board)                           
            elif action == "SET_10":
                self.board = Board(rows=10, cols=10, win_condition=5)
                self.maxturn = 10 * 10
                self.viewer.resize(self.board)                           
            elif action == "SET_CUSTOM":
               # 替换为 View 原生弹窗
                r = self.viewer.ask_integer("Rows", "Enter rows (5-15):", minvalue=5, maxvalue=15)
                if r:
                    c = self.viewer.ask_integer("Cols", "Enter columns (5-15):", minvalue=5, maxvalue=15)
                    if c:
                        w = self.viewer.ask_integer("Win", "Enter win condition (3-7):", minvalue=3, maxvalue=7)
                        if w:
                            self.board = Board(rows=r, cols=c, win_condition=w)
                            self.viewer.resize(self.board)
                            self.maxturn = r * c
            elif action == "TOGGLE_MUSIC":
                # Move to the next track, loop back to 0 if at the end
                self.music.current_track_index = (self.music.current_track_index + 1) % len(self.music.playlist)
                if not self.music.playlist: return
                # Update the text on that specific button (it's the 3rd button, index 2)
                track_name = self.music.playlist[self.music.current_track_index]
                if track_name == "Off":
                    btn.text = "Music: Off"
                else:
                    # Just show "Track 1" instead of "assets/track1.mp3"
                    btn.text = f"Music: Track {self.music.current_track_index + 1}"
                    
                # Actually change the audio playing
                self.music.play_current_music()
    def _clear_ai_queue(self):
        """清空队列中的过期计算结果"""
        while True:
            try:
                self.queue.get_nowait()
            except queue.Empty:
                return
    def _create_animating_piece(self,col_input,target_row,current_piece):
        self.animating_piece = {
            'col': col_input,
            'row': target_row,
            'piece': current_piece,
            'x': int(col_input * self.viewer.square_size + self.viewer.square_size / 2),
            'y': self.viewer.square_size / 2, # Start at the top (numbers row)
            'target_y': (target_row + 1) * self.viewer.square_size + self.viewer.square_size / 2
        }
    def _process_events(self, current_piece):
        # --- 2. EVENT PROCESSING PHASE ---
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                # State: MENU
                if self.state == "MENU":
                    self._process_menu_events(event)
                
                # State: PLAYING or GAME_OVER
                elif self.state in ["PLAYING", "GAME_OVER","FULL","AI_THINKING"]:
                    action = self._handle_board_event(event, self.viewer, self.board)

                    if action == "RESTART" and not self.doubleai_mode and self.state in ["PLAYING", "GAME_OVER","FULL"]:
                        self.game_session_id += 1
                        self._clear_ai_queue() # Clear any pending AI moves when restarting
                        self.board = Board(rows=self.board.rows, cols=self.board.cols, win_condition=self.board.win_condition)
                        self.current_turn = 0
                        self.state = "PLAYING"
                    elif action == "FORWARD" and self.doubleai_mode and self.state == "PLAYING":
                        self.state = "AI_THINKING"
                        board_copy = self.board.copy()
                        self._start_ai_process(board_copy,self.game_session_id)
                    elif action == "BACK":
                        self.game_session_id += 1
                        self._clear_ai_queue()
                        self.board = Board(rows=self.board.rows, cols=self.board.cols, win_condition=self.board.win_condition)
                        self.current_turn = 0
                        self.state = "MENU"
                    elif action == "UNDO" and self.state in["PLAYING","FULL"]:
                        if self.board.undo():
                            self.current_turn -= 1 
                            if self.state == "FULL": # If we were in FULL state, undoing might free up space
                                self.state = "PLAYING"
                        if self.ai_mode == True:
                            if self.board.undo():
                                self.current_turn -= 1 
                    
                    # If clicked a column and it's our turn to play
                    elif isinstance(action, int) and self.state == "PLAYING" and self.doubleai_mode == False:
                        if not self.is_ai_turn:
                            col_input = action
                            target_row = self.board.get_drop_row(col_input)   
                            if target_row is not None:
                            #start the animation!
                                self.state = "ANIMATING"
                                self._create_animating_piece(col_input,target_row,current_piece)
    def _start_ai_process(self,board_copy,session_id):
        self.ai_process.value = 0
        if self.ai_mode:
            ai = self.ai
        elif self.doubleai_mode:
            ai = self.ai1 if self.current_turn % 2 == 0 else self.ai2
        p = Process(
            target=_process_ai_thinking, 
            args=(ai,board_copy, session_id, self.queue,self.ai_process), 
            daemon=True
        )
        p.start()
    def _update_animation(self, delta_time):
        if self.state == "ANIMATING" and self.animating_piece:
            self.animating_piece['y'] += self.fall_speed * delta_time # Move the piece down
            self.fall_speed += config.GRAVITY_ACCELERATION * delta_time # Simulate acceleration due to gravity
            # Check if it hit the bottom (target row)
            if self.animating_piece['y'] >= self.animating_piece['target_y']:
                self.music.play_soundeffect("DROP") # Play drop sound effect
                # Snap it into the actual board logic
                self.board.drop_piece(self.animating_piece['col'], self.animating_piece['piece'])
                self.fall_speed = config.INITIAL_FALL_SPEED # Reset fall speed for next time
                # Check for win
                if self.board.check_win(self.animating_piece['row'], self.animating_piece['col'], self.animating_piece['piece']):
                    self.state = "GAME_OVER"
                else:
                    self.current_turn += 1
                    self.state = "PLAYING"
                    if self.current_turn >= self.maxturn:
                        self.state = "FULL"
                
                self.animating_piece = None # Clear the animation
    def _update_logic(self, delta_time, current_piece):
        if self.state == "PLAYING" and getattr(self, 'is_ai_turn', False):
                # Ask the AI for its column choice
                self.state = "AI_THINKING"
                board_copy = self.board.copy()
                self._start_ai_process(board_copy, self.game_session_id)
                
        elif self.state == "AI_THINKING":
            try:
                session_id,col_input = self.queue.get_nowait() # Non-blocking check for AI's move
                if session_id != self.game_session_id:
                    return
                if col_input is not None:
                    target_row = self.board.get_drop_row(col_input)
                    if target_row is not None:
                        # Feed the AI's move into the exact same animation logic!
                        self.state = "ANIMATING"
                        self._create_animating_piece(col_input, target_row, current_piece)
            except queue.Empty:
                pass  # AI is still thinking; just wait
        # --- 3. ANIMATION LOGIC PHASE ---
        self._update_animation(delta_time)
    def _is_ai_turn(self,ai_mode,state,player_first,current_turn):
        if ai_mode and state == "PLAYING":
                if player_first and (current_turn % 2 == 1):
                    return True
                elif not player_first and (current_turn % 2 == 0):
                    return True
        return False
    def _ai_process_display(self):
        if self.state == "AI_THINKING":
            bar_color = config.COLOR_P1 if self.current_turn % 2 == 0 else config.COLOR_P2
            self.viewer._display_ai_process(self.ai_process.value, bar_color, delta_time=0) # Update every 0.5 seconds
    def play(self):
        clock = pygame.time.Clock()
        
        # State Machine Variables ---
        self.state = "MENU" # Can be: "MENU", "PLAYING", "ANIMATING", "GAME_OVER"
        self.animating_piece = None # Will store dict: {'x': int, 'y': float, 'target_y': int, 'piece': str}
        self.doubleai_mode = False
        self.is_ai_turn = False
        while True:
            current_piece = self.players[self.current_turn % len(self.players)]
            # Determine if it's the AI's turn (only relevant in PLAYING state)
            self.is_ai_turn = self._is_ai_turn(getattr(self, 'ai_mode', False), self.state, getattr(self, 'player_first', False), self.current_turn)
            
            # --- 1. RENDER PHASE ---
            self.viewer.display(self.board, self.state, current_piece, self.animating_piece,self.doubleai_mode,is_ai_turn=self.is_ai_turn)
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
    game.play()