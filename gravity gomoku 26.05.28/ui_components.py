import pygame
import sys
import config
class Button:
    def __init__(self, x, y, width, height, text, default_color, hover_color, font, command=None,callback=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.default_color = default_color
        self.hover_color = hover_color
        self.font = font
        self.command = command  # What to return or execute when clicked
        self.callback = callback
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
                self.callback()
        return None

def ask_yes_no(title, prompt_text,viewer):
        """Pygame 原生的 Yes/No 弹窗"""
        clock = pygame.time.Clock()
        # 弹窗中间创建两个临时按钮
        width = viewer.width
        height = viewer.height
        btn_yes = Button(width//2 - 110, height//2 + 20, 100, 40, "Yes", (50, 150, 50), (80, 200, 80), viewer.font)
        btn_no = Button(width//2 + 10,height//2 + 20, 100, 40, "No", (150, 50, 50), (200, 80, 80), viewer.font)
        
        font_sm = pygame.font.SysFont("monospace", 16)

        if not viewer.screen_copied:
            viewer.get_dark_screen_copy() # Capture the current screen to use as a dimmed background for the upcoming dialogs
            viewer.screen_copied = True
        screen = viewer.screen
        screen.fill((0, 0, 0)) # Clear the screen
        screen.blit(viewer.screencopy, (0, 0)) # Draw the darkened background
        # 画弹窗背景
        dialog_rect = pygame.Rect(width//2 - 150, height//2 - 80, 300, 160)
        pygame.draw.rect(screen, (50, 50, 50), dialog_rect)
        pygame.draw.rect(screen, (255, 255, 255), dialog_rect, 2) # 白色边框

        # 画文字
        title_surf = viewer.font.render(title, True, (255, 255, 0))
        screen.blit(title_surf, title_surf.get_rect(center=(width//2, height//2 - 50)))
        
        prompt_surf = font_sm.render(prompt_text, True, (255, 255, 255))
        screen.blit(prompt_surf, prompt_surf.get_rect(center=(width//2, height//2 - 10)))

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
            btn_yes.draw(screen)
            btn_no.draw(screen)

            pygame.display.flip()
            clock.tick(config.FPS)

def ask_integer(title, prompt_text, minvalue, maxvalue,viewer):
        
        """Pygame 原生的数字输入弹窗（修复版：带光标、焦点追踪和按键连发）"""
        clock = pygame.time.Clock()
        input_string = ""
        font_sm = pygame.font.SysFont("monospace", 16)

        width = viewer.width
        height = viewer.height
        font = viewer.font
        screen = viewer.screen
        btn_ok = Button(width//2 - 110, height//2 + 60, 100, 40, "OK", (50, 150, 50), (80, 200, 80), font)
        btn_cancel = Button(width//2 + 10, height//2 + 60, 100, 40, "Cancel", (150, 50, 50), (200, 80, 80), font)

        input_rect = pygame.Rect(width//2 - 50, height//2 + 15, 100, 35)
        
        # --- UI 状态变量 ---
        active = True  # 追踪输入框是否处于“激活（焦点）”状态
        
        if not viewer.screen_copied:
            viewer.get_dark_screen_copy() # Capture the current screen to use as a dimmed background for the upcoming dialogs
            viewer.screen_copied = True
        screen.fill((0, 0, 0)) # Clear the screen 
        screen.blit(viewer.screencopy, (0, 0)) # Draw the darkened background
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
            dialog_rect = pygame.Rect(width//2 - 150, height//2 - 120, 300, 240)
            pygame.draw.rect(screen, (50, 50, 50), dialog_rect)
            pygame.draw.rect(screen, (255, 255, 255), dialog_rect, 2)

            # 4. 画标题和提示词
            title_surf = font.render(title, True, (255, 255, 0))
            screen.blit(title_surf, title_surf.get_rect(center=(width//2, height//2 - 90)))

            lines = prompt_text.split('\n')
            for i, line in enumerate(lines):
                prompt_surf = font_sm.render(line, True, (255, 255, 255))
                screen.blit(prompt_surf, prompt_surf.get_rect(center=(width//2, height//2 - 50 + i*20)))

            # 5. 重点渲染：状态化输入框
            box_color = (255, 255, 255) if active else (200, 200, 200) # 激活变纯白，失去焦点变灰
            pygame.draw.rect(screen, box_color, input_rect)
            if active:
                pygame.draw.rect(screen, (255, 100, 100), input_rect, 3) # 激活时加上红色高亮边框

            display_str = input_string
            # 画文字居中
            input_surf = font.render(display_str, True, (0, 0, 0))
            screen.blit(input_surf, input_surf.get_rect(center=input_rect.center))

            # 6. 画按钮
            btn_ok.draw(screen)
            btn_cancel.draw(screen)

            pygame.display.flip()
            clock.tick(config.FPS)

class ViewAssistant:
    def __init__(self,view):
        self.view = view
        self.square_size = view.square_size
    def _get_click_col(self,posx,posy,board):
        if posy < (board.rows + 1) * self.square_size: 
            col = int(posx / self.square_size)
            return col
    def _get_click_pos(self,posx,posy,board):
        if posy < (board.rows + 1) * self.square_size and posx >= 0: 
            col = int(posx / self.square_size)
            row = int(posy / self.square_size) - 1
            return (row,col)
    def _calculate_piece_position(self,col_input,target_row,row_input):
        x = int(col_input * self.square_size + self.square_size / 2)
        y = int((row_input + 1) * self.square_size + self.square_size / 2)
        target_y = int((target_row + 1) * self.square_size + self.square_size / 2)
        return x,y,target_y