import os
import pygame, random, sys
import sqlite3
import matplotlib.pyplot as plt
import pandas as pd
pygame.init()

# =============================
# Cấu hình cơ bản (Tường)
SCREEN_WIDTH, SCREEN_HEIGHT = 800, 600
CELL_SIZE = 20
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)           
BLUE = (0, 191, 255)
YELLOW = (255, 255, 0)

# Khởi tạo màn hình
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Snake Game")
clock = pygame.time.Clock()

# Font chữ
font_small = pygame.font.SysFont("tahoma", 24)
font_large = pygame.font.SysFont("tahoma", 48)

# Hướng di chuyển
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)


# =============================
# Xử lý đường dẫn tuyệt đối (Hiếu)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Tải âm thanh
try:
    eat_sound = pygame.mixer.Sound(os.path.join(BASE_DIR, "sounds", "eat.wav"))
    gameover_sound = pygame.mixer.Sound(os.path.join(BASE_DIR, "sounds", "game_over.wav"))
except pygame.error as e:
    print(f"Không thể tải âm thanh. Đảm bảo thư mục 'sounds' có các tệp 'eat.wav', 'game_over.wav'. Lỗi: {e}")
    # Nếu không tải được âm thanh, tạo một đối tượng âm thanh rỗng để tránh lỗi
    class DummySound:
        def play(self): pass
    eat_sound = DummySound()
    gameover_sound = DummySound()

# =============================
# Hàm xử lý cơ sở dữ liệu (Dũng)
def create_db():
    conn = sqlite3.connect('snake_game_data.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS highscores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name TEXT NOT NULL,
            score INTEGER NOT NULL,
            difficulty TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# =============================
# Hàm ghi và lấy điểm (Dũng)
def log_score(name, score, difficulty):
    conn = sqlite3.connect('snake_game_data.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO highscores (player_name, score, difficulty)
        VALUES (?, ?, ?)
    ''', (name, score, difficulty))
    conn.commit()
    conn.close()

# =============================
# Hàm lấy top 10 điểm cao (Dũng)
def get_highscores():
    conn = sqlite3.connect('snake_game_data.db')
    cursor = conn.cursor()
    cursor.execute('SELECT player_name, score, difficulty FROM highscores ORDER BY score DESC, timestamp DESC LIMIT 10')
    scores = cursor.fetchall()
    conn.close()
    return scores


# =============================
# Hàm vẽ chữ
def draw_text(text, font, color, x, y, center=True):
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect(center=(x, y)) if center else (x, y)
    screen.blit(text_surface, text_rect)

# =============================
# Hàm vẽ rắn (có thể chỉnh giao diện ở đây)
# (Hiếu "Đang làm thêm")
def rotate_tail(snake, tail_img):
    # Nếu rắn chỉ có một phần, trả về tail_img như cũ
    if len(snake) < 2:
        return tail_img
    # Tính toán vector định hướng giữa hai khối cuối cùng
    tail_direction = ((snake[-1].x - snake[-2].x) // CELL_SIZE,
                      (snake[-1].y - snake[-2].y) // CELL_SIZE)
    # Điều chỉnh các góc này nếu cần
    tail_rotation_angles = {
        UP: 180,
        DOWN: 0,
        LEFT: -90,
        RIGHT: 90
    }
    return pygame.transform.rotate(tail_img, tail_rotation_angles.get(tail_direction, 0))

def draw_snake(snake, direction):
    """
    Hàm này vẽ rắn.
    - Nếu có ảnh trong thư mục 'images', sẽ dùng ảnh head/body/tail.
    - Nếu không, sẽ vẽ ô màu mặc định.
    """

    # Đường dẫn ảnh
    head_img_path = os.path.join(BASE_DIR, "imgs", "snake_head.png")
    body_img_path = os.path.join(BASE_DIR, "imgs", "snake_body.png")
    tail_img_path = os.path.join(BASE_DIR, "imgs", "snake_tail.png")

    try:
        head_img = pygame.image.load(head_img_path).convert_alpha()
        body_img = pygame.image.load(body_img_path).convert_alpha()
        tail_img = pygame.image.load(tail_img_path).convert_alpha()
        
        # Scale ảnh
        head_img = pygame.transform.scale(head_img, (CELL_SIZE, CELL_SIZE))
        body_img = pygame.transform.scale(body_img, (CELL_SIZE, CELL_SIZE))
        tail_img = pygame.transform.scale(tail_img, (CELL_SIZE, CELL_SIZE))
        
        # Chỉnh sửa xoay đầu dựa theo hướng di chuyển; chỉnh sửa các góc trong dictionary nếu cần
        rotation_angles = {
            UP: 180,
            DOWN: 0,
            LEFT: -90,
            RIGHT: 90
        }
        head_img = pygame.transform.rotate(head_img, rotation_angles.get(direction, 0))
        
        # Vẽ đầu
        screen.blit(head_img, snake[0])
        
        # Vẽ thân
        for block in snake[1:-1]:
            screen.blit(body_img, block)
        
        # Vẽ đuôi sử dụng hàm xoay tail
        if len(snake) > 1:
            rotated_tail = rotate_tail(snake, tail_img)
            screen.blit(rotated_tail, snake[-1])
    
    except pygame.error:
        # Nếu không có ảnh thì vẽ mặc định
        for i, block in enumerate(snake):
            if i == 0:  # đầu
                pygame.draw.rect(screen, YELLOW, block)
            elif i == len(snake) - 1:  # đuôi
                pygame.draw.rect(screen, BLUE, block)
            else:  # thân
                pygame.draw.rect(screen, GREEN, block)

# =============================
# Hàm random food
# =============================
# Hàm random food (không trùng rắn & vật cản)
def random_food(snake=None, obstacles=None):   
    while True:                               
        x = random.randint(0, (SCREEN_WIDTH - CELL_SIZE) // CELL_SIZE) * CELL_SIZE
        y = random.randint(0, (SCREEN_HEIGHT - CELL_SIZE) // CELL_SIZE) * CELL_SIZE
        new_food = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

        # Kiểm tra trùng với rắn hoặc chướng ngại vật
        if (snake and new_food.collidelist(snake) != -1) or (obstacles and new_food.collidelist(obstacles) != -1):
            continue  # trùng → random lại
        return new_food


# =============================
# Hàm tạo chướng ngại vật (Obstacle)
# Bạn có thể thêm/bớt các vật cản bằng cách chỉnh sửa danh sách obstacles
# Mỗi obstacle là 1 ô (pygame.Rect) theo lưới CELL_SIZE
# Gợi ý: dùng vòng lặp để tạo hàng/cột hoặc thêm từng ô thủ công
def create_obstacles(level):
    obstacles = []

    if level == "Dễ":
        # Cấp độ dễ: Không có vật cản
        return obstacles

    elif level == "Trung bình":
      # =============================
        # Chướng ngại vật ở 4 góc màn hình
        corner_size = 5  # số ô cho mỗi chiều của khối góc

        # Góc trên trái
        for i in range(corner_size):
            for j in range(corner_size):
             obstacles.append(
                pygame.Rect(i * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            )

        # Góc trên phải
        for i in range(SCREEN_WIDTH // CELL_SIZE - corner_size, SCREEN_WIDTH // CELL_SIZE):
            for j in range(corner_size):
                obstacles.append(
                pygame.Rect(i * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            )

        # Góc dưới trái
        for i in range(corner_size):
            for j in range(SCREEN_HEIGHT // CELL_SIZE - corner_size, SCREEN_HEIGHT // CELL_SIZE):
                obstacles.append(
                pygame.Rect(i * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            )

        # Góc dưới phải
        for i in range(SCREEN_WIDTH // CELL_SIZE - corner_size, SCREEN_WIDTH // CELL_SIZE):
            for j in range(SCREEN_HEIGHT // CELL_SIZE - corner_size, SCREEN_HEIGHT // CELL_SIZE):
                obstacles.append(
                pygame.Rect(i * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            )

        # Ô ở giữa
        center_size = 3
        start_x = (SCREEN_WIDTH // (2 * CELL_SIZE)) - (center_size // 2)
        start_y = (SCREEN_HEIGHT // (2 * CELL_SIZE)) - (center_size // 2)

        for i in range(center_size):
            for j in range(center_size):
                obstacles.append(
                pygame.Rect((start_x + i) * CELL_SIZE, (start_y + j) * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            )
    # =============================


    elif level == "Khó":
      # =============================
        # Mê cung dạng hành lang
        maze_thickness = 1  # độ dày tường (1 ô)

        # Các vách ngang xen kẽ
        for i in range(0, SCREEN_WIDTH // CELL_SIZE, 2):
            obstacles.append(
            pygame.Rect(i * CELL_SIZE, 6 * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
        obstacles.append(
            pygame.Rect(i * CELL_SIZE, 16 * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
        obstacles.append(
            pygame.Rect(i * CELL_SIZE, 26 * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
        
        # Thêm một dòng ngang gần dưới (hàng 26)
        for i in range(0, SCREEN_WIDTH // CELL_SIZE, 2):
            obstacles.append(
            pygame.Rect(i * CELL_SIZE, 26 * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
        
        # Thêm viền ngoài cùng   
        for i in range(0, SCREEN_WIDTH // CELL_SIZE):
            obstacles.append(
            pygame.Rect(i * CELL_SIZE, 29 * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )

        for i in range(0, SCREEN_WIDTH // CELL_SIZE):
            obstacles.append(
            pygame.Rect(i * CELL_SIZE, 0 * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
        
        for j in range(0, SCREEN_HEIGHT // CELL_SIZE):
            obstacles.append(
            pygame.Rect(0 * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
          
        for j in range(0, SCREEN_HEIGHT // CELL_SIZE):
            obstacles.append(
            pygame.Rect(39 * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )  
            
        # Các vách dọc xen kẽ
        for j in range(0, SCREEN_HEIGHT // CELL_SIZE, 2):
            obstacles.append(
            pygame.Rect(10 * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
            obstacles.append(
            pygame.Rect(20 * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )
            obstacles.append(
            pygame.Rect(30 * CELL_SIZE, j * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        )

    # Thêm vài khối chặn nhỏ để tạo "ngõ cụt"
        obstacles.append(pygame.Rect(12 * CELL_SIZE, 8 * CELL_SIZE, CELL_SIZE, CELL_SIZE))
        obstacles.append(pygame.Rect(22 * CELL_SIZE, 18 * CELL_SIZE, CELL_SIZE, CELL_SIZE))
        obstacles.append(pygame.Rect(28 * CELL_SIZE, 12 * CELL_SIZE, CELL_SIZE, CELL_SIZE))
    # =============================


    return obstacles

# =============================
# Hiển thị bảng điểm
def show_highscores():
    scores = get_highscores()
    while True:
        screen.fill(BLACK)
        draw_text("Top 10 Highscores", font_large, YELLOW, SCREEN_WIDTH // 2, 80)
        
        x_stt = SCREEN_WIDTH // 2 - 150
        x_name = SCREEN_WIDTH // 2 - 50
        x_score = SCREEN_WIDTH // 2 + 50
        x_difficulty = SCREEN_WIDTH // 2 + 150
        
        y_offset = 150
        draw_text("STT", font_small, WHITE, x_stt, y_offset, center=True)
        draw_text("Tên", font_small, WHITE, x_name, y_offset, center=True)
        draw_text("Điểm", font_small, WHITE, x_score, y_offset, center=True)
        draw_text("Độ khó", font_small, WHITE, x_difficulty, y_offset, center=True)
        pygame.draw.line(screen, WHITE, (SCREEN_WIDTH // 2 - 200, y_offset + 20), (SCREEN_WIDTH // 2 + 200, y_offset + 20), 1)

        y_offset += 40
        if not scores:
            draw_text("Chưa có điểm số nào.", font_small, WHITE, SCREEN_WIDTH // 2, y_offset)
        else:
            for i, (name, score, difficulty) in enumerate(scores):
                draw_text(f"{i+1}", font_small, WHITE, x_stt, y_offset, center=True)
                draw_text(name, font_small, WHITE, x_name, y_offset, center=True)
                draw_text(f"{score}", font_small, WHITE, x_score, y_offset, center=True)
                draw_text(difficulty, font_small, WHITE, x_difficulty, y_offset, center=True)
                y_offset += 30

        draw_text("Nhấn ESC để quay lại Menu", font_small, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50)
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return

# =============================
# Nhập tên người chơi (Dũng)
def get_player_name():
    input_box = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2, 200, 32)
    color_inactive = pygame.Color('lightskyblue3')
    color_active = pygame.Color('dodgerblue2')
    active = True  
    color = color_active
    text = ''
    done = False
    
    while not done:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if input_box.collidepoint(event.pos):
                    active = not active
                else:
                    active = False
                color = color_active if active else color_inactive
            if event.type == pygame.KEYDOWN:
                if active:
                    if event.key == pygame.K_RETURN:
                        done = True
                    elif event.key == pygame.K_BACKSPACE:
                        text = text[:-1]
                    else:
                        text += event.unicode
        
        screen.fill(BLACK)
        draw_text("Nhập tên người chơi:", font_small, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50)
        
        txt_surface = font_small.render(text, True, color)
        width = max(200, txt_surface.get_width()+10)
        input_box.w = width
        screen.blit(txt_surface, (input_box.x+5, input_box.y+5))
        pygame.draw.rect(screen, color, input_box, 2)
        
        pygame.display.flip()
    
    return text if text else "Player"


# =============================
# Lê Hải Đăng DashBoard
def dashboard():
    # --- Lấy dữ liệu từ SQLite ---
    conn = sqlite3.connect('snake_game_data.db')
    df = pd.read_sql_query("SELECT * FROM highscores", conn)
    conn.close()

    # --- Vẽ biểu đồ ---
    if not df.empty:
        plt.figure(figsize=(10,5))

        # Histogram phân phối điểm
        plt.subplot(1,2,1)
        plt.hist(df['score'], bins=5, edgecolor='black')
        plt.title('Phân phối điểm')
        plt.xlabel('Điểm số')
        plt.ylabel('Số lượt')

        # Bar chart số lượt chơi theo độ khó
        plt.subplot(1,2,2)
        diff_counts = df['difficulty'].value_counts()
        plt.bar(diff_counts.index, diff_counts.values)
        plt.title('Số lượt chơi theo độ khó')
        plt.xlabel('Độ khó')
        plt.ylabel('Số lượt')

        plt.tight_layout()
        plt.show()

    # --- Phần dashboard cũ (vẽ thông tin bằng Pygame) ---
    scores = get_highscores()
    total_games = len(df)
    avg_score = round(df['score'].mean(),1) if not df.empty else 0

    while True:
        screen.fill(BLACK)
        draw_text("DASHBOARD - Bảng điểm chi tiết", font_large, YELLOW, SCREEN_WIDTH // 2, 50)

        draw_text(f"Tổng lượt chơi: {total_games}", font_small, WHITE, SCREEN_WIDTH // 2, 120)
        draw_text(f"Điểm trung bình: {avg_score}", font_small, WHITE, SCREEN_WIDTH // 2, 150)

        # Danh sách TOP 10
        y_offset = 200
        draw_text("TOP 10 HIGHSCORES", font_small, YELLOW, SCREEN_WIDTH // 2, y_offset)
        y_offset += 30
        if scores:
            for i, (name, score, diff) in enumerate(scores):
                draw_text(f"{i+1}. {name} - {score} ({diff})", font_small, WHITE, SCREEN_WIDTH // 2, y_offset)
                y_offset += 25
        else:
            draw_text("Chưa có điểm số nào.", font_small, WHITE, SCREEN_WIDTH // 2, y_offset)

        draw_text("Nhấn ESC để quay lại Menu", font_small, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40)
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return

# =============================
# Menu chọn độ khó
def menu():
    while True:
        screen.fill(BLACK)
        draw_text("Snake Game", font_large, RED, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3)
        draw_text("Chọn độ khó:", font_small, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30)
        draw_text("1. Dễ", font_small, GREEN, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        draw_text("2. Trung bình", font_small, BLUE, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30)
        draw_text("3. Khó", font_small, RED, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60)
        draw_text("4. Xem Bảng điểm", font_small, YELLOW, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 120)
        draw_text("5. Xem DashBoard ", font_small, GREEN , SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 160)
        draw_text("Nhấn 1, 2, 3, 4 hoặc 5 để chọn", font_small, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 200)
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    return 10, "Dễ"
                elif event.key == pygame.K_2:
                    return 8, "Trung bình"
                elif event.key == pygame.K_3:
                    return 5, "Khó"
                elif event.key == pygame.K_4:
                    show_highscores()
                elif event.key == pygame.K_5:
                    dashboard()
    

# =============================
# Game loop chính
def main():
    create_db()
    snake_speed, difficulty = menu()
    player_name = get_player_name()

    snake = [pygame.Rect(100, 100, CELL_SIZE, CELL_SIZE)]
    direction = RIGHT

    # Tạo chướng ngại vật cho cấp độ hiện tại
    obstacles = create_obstacles(difficulty)

    # Sinh food sau khi có obstacles
    food = random_food(snake, obstacles)

    food_eaten = 0   # biến đếm số thức ăn
    score = 0
    game_over = False

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP and direction != DOWN:
                    direction = UP
                elif event.key == pygame.K_DOWN and direction != UP:
                    direction = DOWN
                elif event.key == pygame.K_LEFT and direction != RIGHT:
                    direction = LEFT
                elif event.key == pygame.K_RIGHT and direction != LEFT:
                    direction = RIGHT
                if event.key == pygame.K_r and game_over:
                    main()

        if not game_over:
            head = snake[0].copy()
            head.x += direction[0] * CELL_SIZE
            head.y += direction[1] * CELL_SIZE
            snake.insert(0, head)

            if head.colliderect(food):
                score += 10
                food_eaten += 1       # tăng số lượng thức ăn đã ăn
                if food_eaten % 5 == 0:       # cứ 5 thức ăn thì tăng tốc
                    snake_speed += 1
                eat_sound.play()
                food = random_food(snake, obstacles)
            else:
                snake.pop()

            if (head.x < 0 or head.x >= SCREEN_WIDTH or
                head.y < 0 or head.y >= SCREEN_HEIGHT or
                head in snake[1:]):
                game_over = True
                gameover_sound.play()
                log_score(player_name, score, difficulty)

            # Kiểm tra va chạm với chướng ngại vật
            for obs in obstacles:
                if head.colliderect(obs):
                    game_over = True
                    gameover_sound.play()
                    log_score(player_name, score, difficulty)
                    break

        # Vẽ màn hình
        screen.fill(BLACK)
        draw_snake(snake, direction)   # <<== dùng hàm mới
        pygame.draw.rect(screen, RED, food)

        # Vẽ chướng ngại vật
        for obs in obstacles:
            pygame.draw.rect(screen, BLUE, obs)

        draw_text(f"Score: {score}", font_small, WHITE, 60, 20)
        draw_text(f"Player: {player_name}", font_small, WHITE, SCREEN_WIDTH - 100, 20)
        
        if game_over:
            draw_text("GAME OVER", font_large, RED, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            draw_text("Press R to Restart", font_small, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50)
        
        pygame.display.flip()
        clock.tick(snake_speed)


if __name__ == "__main__":
    main()
    
# =============================
# Làm thì note vào từng hàm để bt sửa ở đâu lưu ý nên tạo 1 file test để thử rồi add vào file chính sau

