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
    def play_next_music(self):
        # Move to the next track, loop back to 0 if at the end
        self.current_track_index = (self.current_track_index + 1) % len(self.playlist)
        if not self.playlist: return
        # Update the text on that specific button (it's the 3rd button, index 2)
        track_name = self.playlist[self.current_track_index]
        #play the next audio
        self.play_current_music()
        if track_name == "Off":
            return "Music: Off"
        else:
            # Just show "Track 1" instead of "assets/track1.mp3"
            return f"Music: Track {self.current_track_index + 1}"
        
    def play_soundeffect(self, effect_name):
        """Plays a sound effect by name."""
        if effect_name == "DROP" and self.sfx_drop:
            self.sfx_drop.play()
class AIPlayer:
    def __init__(self, piece,difficulty="EASY",board=None,depth=config.AI_DEPTH_HARD):
        self.piece = piece
        self.difficulty = difficulty
        self.opponent_piece = 'O' if piece == 'X' else 'X'
        self.depth = depth
        #self.process.value = 0.0
        self.zobrist_table = {}
        self.tt = {} # 置换表 Transposition Table
        self.init_zobrist(board.rows, board.cols)
        self.EXACT = 0       # 精确值
        self.LOWERBOUND = 1  # 发生 Beta 剪枝，存的是下界
        self.UPPERBOUND = 2  # 发生 Alpha 剪枝，存的是上界
        self.count = 0
    def init_zobrist(self, rows, cols):
        """为每个格子的黑白棋状态生成一个 64 位随机整数"""
        for r in range(rows):
            for c in range(cols):
                self.zobrist_table[(r, c, self.piece)] = random.getrandbits(64)
                self.zobrist_table[(r, c, self.opponent_piece)] = random.getrandbits(64)

    def get_initial_hash(self, board):
        """只在搜索起点调用一次，计算当前棋盘的初始哈希值"""
        h = 0
        for r in range(board.rows):
            for c in range(board.cols):
                p = board.get_piece(r,c)
                if p != '.':
                    h ^= self.zobrist_table[(r, c, p)]
        return h
    def is_playable(self, board, r, c):
        """Checks if a specific coordinate is a valid drop target right now."""
        # It's playable if it's on the very bottom row
        if r == board.rows - 1:
            return True
        # Or if the space directly below it is NOT empty
        if board.get_piece(r+1,c) != '.':
            return True
        return False
    def score_position(self, board):
        score = 0
        win_length = board.win_condition
        grid = board.get_grid()  # 缓存局部变量，减少属性访问开销
        rows = board.rows
        cols = board.cols

        # 1. 阵型权重 (将中心和相邻列的计算合并为一次遍历)
        center_col = cols // 2
        for r in range(rows):
            for c in range(cols):
                piece = grid[r][c]
                if piece == '.':
                    continue
                
                # 计算权重分
                weight = 0
                if c == center_col:
                    weight = config.SCORE_CENTER_COL
                elif abs(c - center_col) == 1:
                    weight = config.SCORE_ADJACENT_COL
                
                if weight > 0:
                    if piece == self.piece:
                        score += weight
                    else:
                        score -= weight

        # 2. 统一的方向遍历，不再生成 List，直接传步长 (dr, dc)
        # 水平 (Horizontal) dr=0, dc=1
        for r in range(rows):
            for c in range(cols - win_length + 1):
                score += self.evaluate_window_fast(board, r, c, 0, 1, win_length)

        # 3. 垂直 (Vertical) dr=1, dc=0
        for c in range(cols):
            for r in range(rows - win_length + 1):
                score += self.evaluate_window_fast(board, r, c, 1, 0, win_length)

        # 4. 正对角线 (Positive Diagonal) dr=1, dc=1
        for r in range(rows - win_length + 1):
            for c in range(cols - win_length + 1):
                score += self.evaluate_window_fast(board, r, c, 1, 1, win_length)

        # 5. 负对角线 (Negative Diagonal) dr=1, dc=-1
        for r in range(rows - win_length + 1):
            for c in range(win_length - 1, cols):
                score += self.evaluate_window_fast(board, r, c, 1, -1, win_length)

        return score
    def evaluate_windows_around(self, board, r, c):
        """仅评估包含坐标 (r, c) 的所有窗口的总分"""
        win_length = board.win_condition
        rows = board.rows
        cols = board.cols
        score = 0
        
        # 1. 水平方向 (Horizontal, dr=0, dc=1)
        # 窗口起点 start_c 可以从 c - win_length + 1 到 c
        for i in range(win_length):
            start_r = r
            start_c = c - i
            # 确保整个窗口在棋盘内
            if 0 <= start_c and start_c + win_length <= cols:
                score += self.evaluate_window_fast(board, start_r, start_c, 0, 1, win_length)
                
        # 2. 垂直方向 (Vertical, dr=1, dc=0)
        for i in range(win_length):
            start_r = r - i
            start_c = c
            if 0 <= start_r and start_r + win_length <= rows:
                score += self.evaluate_window_fast(board, start_r, start_c, 1, 0, win_length)
                
        # 3. 正对角线 (Positive Diagonal, dr=1, dc=1) '\'
        for i in range(win_length):
            start_r = r - i
            start_c = c - i
            if (0 <= start_r and start_r + win_length <= rows and 
                0 <= start_c and start_c + win_length <= cols):
                score += self.evaluate_window_fast(board, start_r, start_c, 1, 1, win_length)
                
        # 4. 负对角线 (Negative Diagonal, dr=1, dc=-1) '/'
        for i in range(win_length):
            start_r = r - i
            start_c = c + i  # 向左下遍历，起点在右上方
            # 注意负对角线的越界条件：列向左走，所以最左端 start_c - win_length + 1 必须 >= 0
            if (0 <= start_r and start_r + win_length <= rows and 
                0 <= start_c - win_length + 1 and start_c < cols):
                score += self.evaluate_window_fast(board, start_r, start_c, 1, -1, win_length)
                
        return score
    def get_move_delta(self, board, r, c, piece):
        """计算在 (r, c) 落子 piece 后，棋盘总分产生的变化量 (Delta)"""
        # --- 1. 计算位置权重的增量 ---
        pos_delta = 0
        center_col = board.cols // 2
        weight = 0
        if c == center_col:
            weight = config.SCORE_CENTER_COL
        elif abs(c - center_col) == 1:
            weight = config.SCORE_ADJACENT_COL
            
        if weight > 0:
            if piece == self.piece:
                pos_delta += weight
            else:
                pos_delta -= weight

        # --- 2. 计算连线分数的增量 ---
        # 此时棋子已经在 (r, c) 上了（因为 board.drop_piece 已经执行）
        # 我们先算出有这颗棋子时的分数
        score_after = self.evaluate_windows_around(board, r, c)
        
        # 然后我们把这颗棋子“虚空拿走”，算一下没有它时的分数
        board.modify_grid(r, c, '.')  # 临时把这个格子清空，注意不是 undo，因为我们不想改变历史记录和其他状态
        score_before = self.evaluate_windows_around(board, r, c)
        
        # 算完赶紧把棋子放回去，保持棋盘状态不变
        board.modify_grid(r, c, piece)
        
        return pos_delta + (score_after - score_before)
    def evaluate_window_fast(self, board, start_r, start_c, dr, dc, win_length):
        """高效评分函数：避免创建列表，利用步长遍历，废线提前剪枝"""
        piece_count = 0
        opp_count = 0
        empty_count = 0
        empty_r, empty_c = -1, -1

        grid = board.get_grid() # 缓存

        # 直接遍历窗口内的元素
        for i in range(win_length):
            r = start_r + i * dr
            c = start_c + i * dc
            val = grid[r][c]

            if val == self.piece:
                piece_count += 1
            elif val == self.opponent_piece:
                opp_count += 1
            else:
                empty_count += 1
                empty_r, empty_c = r, c

            # --- 优化点 3: 废线剪枝 (Dead-line Pruning) ---
            # 如果这条线里同时有黑棋和白棋，谁都不可能在这条线上连成五子
            # 直接返回 0，省去后续所有判断！
            if piece_count > 0 and opp_count > 0:
                return 0

        score = 0

        # AI OFFENSE (只能走到这里说明 opp_count == 0)
        if piece_count > 0:
            if piece_count == win_length:
                score += config.SCORE_WIN
            elif piece_count == win_length - 1 and empty_count == 1:
                if self.is_playable(board, empty_r, empty_c):
                    score += config.SCORE_IMMEDIATE_THREAT
                else:
                    score += config.SCORE_PHANTOM_THREAT
            elif piece_count == win_length - 2 and empty_count == 2:
                score += config.SCORE_STRUCTURE
                
        # AI DEFENSE (只能走到这里说明 piece_count == 0)
        elif opp_count > 0:
            if opp_count == win_length - 1 and empty_count == 1:
                if self.is_playable(board, empty_r, empty_c):
                    score += config.SCORE_BLOCK_URGENT  
                else:
                    score += config.SCORE_PHANTOM_BLOCK 
            elif opp_count == win_length - 2 and empty_count == 2:
                score += config.SCORE_OPP_STRUCTURE     

        # (注：上面的 डिफेंस 部分，我改成了 -=。如果你之前的代码里 config.SCORE_OPP_STRUCTURE 已经是负数了，请改回 += 。一般防守分在 AI 视角应该是负分或减去敌方得分)
        return score
    def minimax(self, board, depth, alpha, beta, maximizingPlayer, start_depth=None, l1_idx=0, l1_total=1, current_score=None,current_hash=None):
        if start_depth is None:
            start_depth = depth
            self.process.value = 0.0
            self.tt.clear() # 每次新的 Minimax 搜索都清空置换表

        # 【核心步骤 A】：只有在第一次进入 Minimax 时，做一次全盘扫描，之后全靠 Delta 增量推算！
        if current_score is None:
            current_score = self.score_position(board)
            current_hash = self.get_initial_hash(board)

        alpha_orig = alpha # 记录初始 alpha，用于最后判断节点类型
        beta_orig = beta
        if current_hash in self.tt:
            entry = self.tt[current_hash]
            # 只有当缓存的深度 >= 当前需要的深度时，缓存的分数才足够精确
            if entry['depth'] >= depth:
                if entry['flag'] == self.EXACT:
                    return entry['best_col'], entry['value']
                elif entry['flag'] == self.LOWERBOUND:
                    alpha = max(alpha, entry['value'])
                elif entry['flag'] == self.UPPERBOUND:
                    beta = min(beta, entry['value'])
                
                # 如果利用缓存的上/下界引发了剪枝，直接返回缓存的最佳步
                if alpha >= beta:
                    return entry['best_col'], entry['value']
                
        # 1. 检查游戏结束与否 
        valid_cols = [c for c in range(board.cols) if board.get_drop_row(c) is not None]
        center_col = board.cols // 2
        #valid_cols.sort(key=lambda col: abs(center_col - col)) # Move Ordering 
        
        is_terminal = len(valid_cols) == 0
        #Check if anybody has won in the last move (if there is a last move)
        last_move = board.get_history_move()
        if last_move is not None:
            last_r, last_c = last_move
            last_piece = board.get_piece(last_r,last_c)
            if board.check_win(last_r, last_c, last_piece):
                if last_piece == self.piece:
                    return (None, 1000000000)
                else:
                    return (None, -1000000000)
        #边界条件
        if depth == 0 or is_terminal:
            if is_terminal:
                return (None, 0)
            else:
               
                return (None, current_score)
        
        # --- 优化：利用 TT 辅助 Move Ordering ---
        # 如果缓存里有这个盘面的记录（即使深度不够导致上面没 return），
        # 我们依然可以把缓存记录的“当时觉得最好的一步”排在最前面，极大提升剪枝率！
        tt_best_col = self.tt[current_hash]['best_col'] if current_hash in self.tt else None
        
        center_col = board.cols // 2
        # 排序权重：如果是 TT 缓存的最佳步，给最高优先级；否则按靠近中心排序
        valid_cols.sort(key=lambda col: -100 if col == tt_best_col else abs(center_col - col))

        # 2. 模拟回合
        current_piece = self.piece if maximizingPlayer else self.opponent_piece
        best_col = valid_cols[0] # 默认

        if maximizingPlayer:
            value = -math.inf
            is_l1 = (depth == start_depth)
            current_l1_total = len(valid_cols) if is_l1 else l1_total

            for i, col in enumerate(valid_cols):
                # 获取它将落在哪一行
                r = board.get_drop_row(col)
                
                # 落下棋子
                board.drop_piece(col, current_piece)
                
                # 【核心步骤 C】：计算这一步带来的分数差，生成新的 current_score
                delta = self.get_move_delta(board, r, col, current_piece)
                next_score = current_score + delta
                next_hash = current_hash ^ self.zobrist_table[(r, col, current_piece)]
                next_l1_idx = i if is_l1 else l1_idx
                # 把 next_score 传给下一层
                new_score = self.minimax(board, depth - 1, alpha, beta, False, start_depth, next_l1_idx, current_l1_total, next_score,next_hash)[1]
                
                board.undo()
                
                if new_score > value:
                    value = new_score
                    best_col = col
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
                    
            if is_l1:
                self.process.value = 1.0
            
            
        else:
            value = math.inf
            is_l2 = (depth == start_depth - 1)
            l2_total = max(1, len(valid_cols))

            for j, col in enumerate(valid_cols):
                if is_l2 and l1_total > 0:
                    self.process.value = (l1_idx / l1_total) + ((j / l2_total) * (1 / l1_total))

                r = board.get_drop_row(col)
                board.drop_piece(col, current_piece)
                
                # 【同理】：防御层也计算增量
                delta = self.get_move_delta(board, r, col, current_piece)
                next_score = current_score + delta
                next_hash = current_hash ^ self.zobrist_table[(r, col, current_piece)]
                new_score = self.minimax(board, depth - 1, alpha, beta, True, start_depth, l1_idx, l1_total, next_score,next_hash)[1]
                board.undo()
                
                if new_score < value:
                    value = new_score
                    best_col = col
                beta = min(beta, value)
                if alpha >= beta:
                    break
            
        flag = self.EXACT
        if value <= alpha_orig:
            flag = self.UPPERBOUND  # 没能提升下界，说明实际值比算的还要小或等于（发生 Alpha 剪枝）
        elif value >= beta_orig:
            flag = self.LOWERBOUND  # 超过了上界，说明实际值比算的还要大或等于（发生 Beta 剪枝）

        self.tt[current_hash] = {
            'depth': depth,
            'flag': flag,
            'value': value,
            'best_col': best_col
        }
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
            DEPTH = self.depth
            # Start the minimax calculation
            col, minimax_score = self.minimax(board, DEPTH, -math.inf, math.inf, True)
            self.process.value = 1.0
            if col is not None:
                return col
            else:
                return random.choice(valid_cols) # Failsafe