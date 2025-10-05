import pandas as pd
import matplotlib.pyplot as plt
import sqlite3
import os

# ============================
# Cấu hình đường dẫn cơ sở dữ liệu
# Đảm bảo đường dẫn này khớp với file chính của bạn
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'snake_game_data.db')

def analyze_data():
    """Hàm chính để đọc, tính toán và vẽ biểu đồ từ dữ liệu game."""
    
    # 1. Đọc dữ liệu từ SQLite bằng pandas
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM highscores", conn)
        conn.close()
        
        if df.empty:
            print("Không có dữ liệu trong cơ sở dữ liệu để phân tích.")
            return
            
    except sqlite3.Error as e:
        print(f"Lỗi cơ sở dữ liệu: {e}")
        return
    except pd.io.sql.DatabaseError as e:
        print(f"Lỗi khi đọc dữ liệu bằng pandas: {e}")
        return

    print("--- Dữ liệu đã đọc thành công ---")
    print(df.head())
    
    # 2. Tính toán các chỉ số
    print("\n--- Các chỉ số thống kê ---")
    avg_score = df['score'].mean()
    win_count = len(df[df['score'] > 0])
    total_games = len(df)
    win_rate = (win_count / total_games) * 100
    
    print(f"Điểm trung bình của tất cả các lượt chơi: {avg_score:.2f}")
    print(f"Tổng số lượt chơi: {total_games}")
    print(f"Tỷ lệ thắng (điểm > 0): {win_rate:.2f}%")
    
    games_by_difficulty = df['difficulty'].value_counts()
    print("\nSố lượt chơi theo độ khó:")
    print(games_by_difficulty)
    
    # 3. Vẽ biểu đồ trên một bảng duy nhất
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, axes = plt.subplots(nrows=2, ncols=2, figsize=(15, 10))
    fig.suptitle('Bảng Phân Tích Dữ Liệu Game Rắn Săn Mồi', fontsize=20, fontweight='bold', y=0.98)
    
    # Biểu đồ 1: Histogram phân phối điểm
    axes[0, 0].hist(df['score'], bins=10, edgecolor='black', color='skyblue')
    axes[0, 0].set_title('Phân phối Điểm số', fontsize=14, fontweight='bold')
    axes[0, 0].set_xlabel('Điểm số')
    axes[0, 0].set_ylabel('Số Lượt chơi')
    axes[0, 0].grid(axis='y', linestyle='--', alpha=0.7)

    # Biểu đồ 2: Line chart tiến bộ theo thời gian (ví dụ cho 1 người chơi)
    if not df['player_name'].empty:
        player_to_track = df['player_name'].iloc[0] 
        player_df = df[df['player_name'] == player_to_track].sort_values('timestamp')

        if not player_df.empty:
            axes[0, 1].plot(player_df['timestamp'], player_df['score'], marker='o', linestyle='-', color='purple', label=f'Điểm của {player_to_track}')
            axes[0, 1].set_title(f'Tiến bộ điểm số của {player_to_track}', fontsize=14, fontweight='bold')
            axes[0, 1].set_xlabel('Thời gian')
            axes[0, 1].set_ylabel('Điểm số')
            axes[0, 1].tick_params(axis='x', rotation=45)
            axes[0, 1].legend()
            axes[0, 1].grid(True)

    # Biểu đồ 3: Bar chart so sánh điểm trung bình theo độ khó
    avg_score_by_difficulty = df.groupby('difficulty')['score'].mean().sort_values(ascending=False)
    
    bars = axes[1, 0].bar(avg_score_by_difficulty.index, avg_score_by_difficulty.values, color=['red', 'orange', 'green'])
    axes[1, 0].set_title('Điểm trung bình theo Độ khó', fontsize=14, fontweight='bold')
    axes[1, 0].set_xlabel('Độ khó')
    axes[1, 0].set_ylabel('Điểm trung bình')
    axes[1, 0].grid(axis='y', linestyle='--', alpha=0.7)
    for bar in bars:
        yval = bar.get_height()
        axes[1, 0].text(bar.get_x() + bar.get_width()/2, yval, round(yval, 2), ha='center', va='bottom')
    
    # Biểu đồ 4: Số lượt chơi theo độ khó
    difficulty_counts = df['difficulty'].value_counts()
    axes[1, 1].bar(difficulty_counts.index, difficulty_counts.values, color=['blue', 'gray', 'purple'])
    axes[1, 1].set_title('Số lượt chơi theo Độ khó', fontsize=14, fontweight='bold')
    axes[1, 1].set_xlabel('Độ khó')
    axes[1, 1].set_ylabel('Số lượt chơi')
    axes[1, 1].grid(axis='y', linestyle='--', alpha=0.7)
    
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.show()

# Chạy hàm phân tích dữ liệu khi script được thực thi
if __name__ == "__main__":
    analyze_data()# app.py (chỉ phần route /)