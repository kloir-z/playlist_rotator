from flask import Flask, request, jsonify
import json
import random
import os
import re
import logging
from datetime import datetime

# Production configuration
app = Flask(__name__)
app.config['DEBUG'] = False
app.config['ENV'] = 'production'

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration from environment variables
DATA_DIR = os.environ.get('PLAYLIST_DATA_DIR', 'data')
HOST = os.environ.get('PLAYLIST_HOST', '0.0.0.0')
PORT = int(os.environ.get('PLAYLIST_PORT', 5000))

def ensure_data_dir():
    """データディレクトリを作成"""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        logger.info(f"Created data directory: {DATA_DIR}")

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
    try:
        if os.path.exists(data_file):
            with open(data_file, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Error loading data for category '{category}': {e}")
        return {}
    return {}

def save_data(category, data):
    """指定カテゴリのデータファイルに保存"""
    ensure_data_dir()
    data_file = get_data_file(category)
    try:
        with open(data_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Saved data for category '{category}' with {len(data)} playlists")
    except Exception as e:
        logger.error(f"Error saving data for category '{category}': {e}")
        raise

@app.route('/playlists/<category>', methods=['POST'])
def init_playlists(category):
    """指定カテゴリのプレイリスト一覧を初期化・更新"""
    is_valid, error_msg = validate_category(category)
    if not is_valid:
        logger.warning(f"Invalid category name: {category}")
        return jsonify({'error': error_msg}), 400
    
    try:
        # JSONとテキスト両方に対応
        if request.is_json:
            playlists_data = request.json.get('playlists', [])
            if isinstance(playlists_data, list):
                # 既存形式: {"playlists": ["A", "B", "C"]}
                playlist_names = playlists_data
                logger.info(f"Received JSON array format with {len(playlist_names)} playlists")
            elif isinstance(playlists_data, str):
                # iPhone ショートカット形式: {"playlists": "A\nB\nC"}
                playlist_names = [name.strip() for name in playlists_data.split('\n') if name.strip()]
                logger.info(f"Received JSON string format with {len(playlist_names)} playlists: {playlist_names[:3]}..." if len(playlist_names) > 3 else f"Received JSON string format with {len(playlist_names)} playlists: {playlist_names}")
            else:
                playlist_names = []
                logger.warning(f"Unexpected playlists data type: {type(playlists_data)}")
        else:
            # テキスト形式: "A\nB\nC"
            text_data = request.get_data(as_text=True).strip()
            if text_data:
                playlist_names = [name.strip() for name in text_data.split('\n') if name.strip()]
                logger.info(f"Received plain text format with {len(playlist_names)} playlists: {playlist_names[:3]}..." if len(playlist_names) > 3 else f"Received plain text format with {len(playlist_names)} playlists: {playlist_names}")
            else:
                playlist_names = []
                logger.info("Received empty request")
    except Exception as e:
        logger.error(f"Invalid request format: {e}")
        return jsonify({'error': 'Invalid request format'}), 400
    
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
    
    try:
        save_data(category, data)
        logger.info(f"Updated playlists in category '{category}': +{len(added_playlists)} added, -{len(removed_playlists)} removed (total: {len(data)})")
        return jsonify({
            'message': f'Playlists updated in category "{category}"', 
            'category': category,
            'total': len(data),
            'added': len(added_playlists),
            'removed': len(removed_playlists),
            'added_playlists': added_playlists,
            'removed_playlists': removed_playlists
        })
    except Exception as e:
        logger.error(f"Failed to save data for category '{category}': {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/playlists/<category>/recommend', methods=['GET'])
def recommend_playlist(category):
    """指定カテゴリで再生回数最小のものからランダム選択"""
    is_valid, error_msg = validate_category(category)
    if not is_valid:
        logger.warning(f"Invalid category name for recommendation: {category}")
        return jsonify({'error': error_msg}), 400
    
    data = load_data(category)
    
    if not data:
        logger.warning(f"No playlists found in category '{category}'")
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
    
    try:
        save_data(category, data)
        logger.info(f"Recommended playlist '{selected}' from category '{category}' (play count: {data[selected]['play_count']})")
        
        response_data = {
            'category': category,
            'playlist': selected,
            'play_count': data[selected]['play_count'],
            'min_count_playlists': len(min_playlists)
        }
        
        # iPhone ショートカット用: プレイリスト名のみ返す（GETでも対応）
        logger.info(f"Returning playlist name only for iPhone shortcut: {selected}")
        return selected  # テキストとして返す
    except Exception as e:
        logger.error(f"Failed to update play count for '{selected}' in category '{category}': {e}")
        return jsonify({'error': 'Internal server error'}), 500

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
    try:
        for filename in os.listdir(DATA_DIR):
            if filename.endswith('.json'):
                categories.append(filename[:-5])  # .jsonを除去
    except Exception as e:
        logger.error(f"Error listing categories: {e}")
        return jsonify({'error': 'Internal server error'}), 500
    
    return jsonify({'categories': sorted(categories)})

@app.route('/health', methods=['GET'])
def health_check():
    """ヘルスチェックエンドポイント"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'data_dir': DATA_DIR
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info(f"Starting Playlist Rotator API on {HOST}:{PORT}")
    logger.info(f"Data directory: {DATA_DIR}")
    app.run(host=HOST, port=PORT, debug=False)