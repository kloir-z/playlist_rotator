from flask import Flask, request, jsonify
import json
import random
import os
import re
from datetime import datetime

app = Flask(__name__)
DATA_DIR = 'data'

def ensure_data_dir():
    """データディレクトリを作成"""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

def validate_category(category):
    """カテゴリ名のバリデーション"""
    # 英数字、ハイフン、アンダースコアのみ許可
    if not re.match(r'^[a-zA-Z0-9_-]+$', category):
        return False, "Category name must contain only letters, numbers, hyphens, and underscores"
    
    if len(category) > 50:
        return False, "Category name must be 50 characters or less"
    
    if len(category) == 0:
        return False, "Category name cannot be empty"
    
    return True, None

def get_data_file(category):
    """カテゴリ別のデータファイルパスを取得"""
    return os.path.join(DATA_DIR, f'{category}.json')

def load_data(category):
    """指定カテゴリのデータファイルを読み込み"""
    ensure_data_dir()
    data_file = get_data_file(category)
    if os.path.exists(data_file):
        with open(data_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_data(category, data):
    """指定カテゴリのデータファイルに保存"""
    ensure_data_dir()
    data_file = get_data_file(category)
    with open(data_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route('/playlists/<category>', methods=['POST'])
def init_playlists(category):
    """指定カテゴリのプレイリスト一覧を初期化・更新"""
    is_valid, error_msg = validate_category(category)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    try:
        # iPhone ショートカット専用: JSON文字列形式のみサポート
        if request.is_json:
            playlists_data = request.json.get('playlists', '')
            if isinstance(playlists_data, str):
                # iPhone ショートカット形式: {"playlists": "A\nB\nC"}
                playlist_names = [name.strip() for name in playlists_data.split('\n') if name.strip()]
            else:
                return jsonify({'error': 'playlists must be a newline-separated string'}), 400
        else:
            return jsonify({'error': 'Content-Type must be application/json'}), 400
    except Exception:
        return jsonify({'error': 'Invalid JSON format'}), 400
    
    data = load_data(category)
    initial_count = len(data)
    
    # Remove playlists not in the new list
    removed_playlists = []
    if playlist_names:  # Only remove if we have a new list
        playlists_to_remove = [name for name in data.keys() if name not in playlist_names]
        for name in playlists_to_remove:
            removed_playlists.append(name)
            del data[name]
    
    # Add new playlists
    added_playlists = []
    for name in playlist_names:
        if name not in data:
            data[name] = {
                'name': name,
                'play_count': 0,
                'last_played': None,
                'created_at': datetime.now().isoformat()
            }
            added_playlists.append(name)
    
    save_data(category, data)
    return jsonify({
        'message': f'Playlists updated in category "{category}"', 
        'category': category,
        'total': len(data),
        'added': len(added_playlists),
        'removed': len(removed_playlists),
        'added_playlists': added_playlists,
        'removed_playlists': removed_playlists
    })

@app.route('/playlists/<category>/recommend', methods=['GET'])
def recommend_playlist(category):
    """指定カテゴリで再生回数最小のものからランダム選択"""
    is_valid, error_msg = validate_category(category)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    data = load_data(category)
    
    if not data:
        return jsonify({'error': f'No playlists found in category "{category}"'}), 404
    
    # 最小再生回数を取得
    min_count = min(item['play_count'] for item in data.values())
    
    # 最小再生回数のプレイリストをリストアップ
    min_playlists = [
        name for name, item in data.items() 
        if item['play_count'] == min_count
    ]
    
    # ランダム選択
    selected = random.choice(min_playlists)
    
    # カウントアップして保存
    data[selected]['play_count'] += 1
    data[selected]['last_played'] = datetime.now().isoformat()
    save_data(category, data)
    
    response_data = {
        'category': category,
        'playlist': selected,
        'play_count': data[selected]['play_count'],
        'min_count_playlists': len(min_playlists)
    }
    
    # iPhone ショートカット用: プレイリスト名のみ返す
    return selected  # テキストとして返す

@app.route('/playlists/<category>/stats', methods=['GET'])
def get_stats(category):
    """指定カテゴリの統計情報を取得"""
    is_valid, error_msg = validate_category(category)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    data = load_data(category)
    
    if not data:
        return jsonify({'error': f'No playlists found in category "{category}"'}), 404
    
    play_counts = [item['play_count'] for item in data.values()]
    
    stats = {
        'category': category,
        'total_playlists': len(data),
        'total_plays': sum(play_counts),
        'min_plays': min(play_counts),
        'max_plays': max(play_counts),
        'avg_plays': sum(play_counts) / len(play_counts)
    }
    
    return jsonify(stats)

@app.route('/playlists/<category>', methods=['GET'])
def list_playlists(category):
    """指定カテゴリの全プレイリスト一覧を取得"""
    is_valid, error_msg = validate_category(category)
    if not is_valid:
        return jsonify({'error': error_msg}), 400
    
    data = load_data(category)
    return jsonify({
        'category': category,
        'playlists': data
    })

@app.route('/categories', methods=['GET'])
def list_categories():
    """利用可能なカテゴリ一覧を取得"""
    ensure_data_dir()
    categories = []
    for filename in os.listdir(DATA_DIR):
        if filename.endswith('.json'):
            categories.append(filename[:-5])  # .jsonを除去
    return jsonify({'categories': categories})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)