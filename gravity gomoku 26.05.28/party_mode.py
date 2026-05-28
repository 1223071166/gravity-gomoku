class Chess:
    def __init__(self,piece='.',available=True,drop_event = None):
        self.piece = piece
        self.available = available
        self.drop_event = drop_event
    #availavle = False的棋子可以正常显示，但是不参与胜负判定
    def get_piece(self):
        return self.piece
    def get_event(self):
        return self.drop_event
class Flipper:
    #在落子的时候，我们应该认为上面的子是无效的。但它们在下落前还是需要照常显示
    #如果悔棋怎么办？需首先清空下棋历史记录的所有步数
    def __init__(self):
        pass

    def flip_board(self,board):
        # Flip the board vertically
        board.reverse_grid()
        self.r = [board.rows -1 ] * board.cols # 表示第c列的棋子从下往上算到第几行了
        self.is_flipping_done = False
        #clear the history
        board.clear_history()
        board.disable_all() # 这样应该能让空中的子不参与胜负判断
    def handle_flip_event(self,board,animating_piece,add_animation_callback):
        #首先读取一下当前进行的动画，统计下落行数
        #接着从棋盘底部到顶端、从左往右枚举，如果有某行某列有子（未触底），没有正在下落的棋子，创建动画、同时删掉原来的子
        dropping_counts = [0] * board.cols
        for piece in animating_piece:
            dropping_counts[piece['col']] += 1
        for c in range(board.cols):
            if dropping_counts[c] == 1:
                continue  # 如果该列已经有一个棋子在下落了，就先不处理它上方的悬空棋子，等它落地后再来处理
            while board.get_piece(self.r[c],c) == '.' and self.r[c] >= 0:
                self.r[c] -=1
                 
            if self.r[c] < 0:
                continue
            if board.get_piece(self.r[c],c) != '.':
                piece = board.get_chess_obj(self.r[c],c)
                piece.set_available(True) 
                piece_color = piece.get_piece()
                target_row = self.r[c] # 默认落点就是它原本的位置
                for rx in range(board.rows - 1, self.r[c], -1): # 从最底下往上扫
                    if board.get_piece(rx,c) == '.':
                        target_row = rx
                        break
                board.delete_piece(self.r[c],c)  # 删除原来的棋子
                if target_row > self.r[c]:
                    add_animation_callback(c,target_row,piece,animating_piece,self.r[c])
                else:
                    board.hard_drop_piece(self.r[c],c,piece) 
                self.r[c] -= 1
        self.is_flipping_done = len(animating_piece) == 0
        for c in range(board.cols):
            if self.r[c] >=0:
                self.is_flipping_done = False
                return 
                    