import pytest
import json
import os
import tempfile
import shutil
from app import app, DATA_DIR

@pytest.fixture
def client():
    """テスト用のFlaskクライアント"""
    # テスト用の一時ディレクトリを作成
    test_dir = tempfile.mkdtemp()
    
    # アプリの設定を変更
    app.config['TESTING'] = True
    
    # グローバル変数を一時的に変更
    import app as app_module
    original_data_dir = app_module.DATA_DIR
    app_module.DATA_DIR = test_dir
    
    with app.test_client() as client:
        yield client
    
    # テスト後にクリーンアップ
    app_module.DATA_DIR = original_data_dir
    shutil.rmtree(test_dir)

class TestCategoryValidation:
    """カテゴリバリデーションのテスト"""
    
    def test_valid_categories(self, client):
        """有効なカテゴリ名のテスト"""
        valid_categories = ['chill', 'jazz-classics', 'workout_music', 'study2024']
        
        for category in valid_categories:
            response = client.post(f'/playlists/{category}', 
                                 json={'playlists': 'Test Playlist'})
            assert response.status_code == 200

    def test_invalid_categories(self, client):
        """無効なカテゴリ名のテスト"""
        invalid_categories = ['chill music', 'café-jazz', 'rock&roll']
        
        for category in invalid_categories:
            response = client.post(f'/playlists/{category}', 
                                 json={'playlists': 'Test Playlist'})
            assert response.status_code == 400
    
    def test_empty_category_name(self, client):
        """空文字のカテゴリ名のテスト（Flask URLルーティングで404）"""
        response = client.post('/playlists/', 
                             json={'playlists': 'Test Playlist'})
        assert response.status_code == 404
    
    def test_category_too_long(self, client):
        """長すぎるカテゴリ名のテスト"""
        long_category = 'a' * 51
        response = client.post(f'/playlists/{long_category}', 
                             json={'playlists': 'Test Playlist'})
        assert response.status_code == 400

class TestPlaylistInitialization:
    """プレイリスト初期化のテスト（iPhone専用）"""
    
    def test_initialize_empty_playlists(self, client):
        """空のプレイリストで初期化（iPhone形式）"""
        response = client.post('/playlists/test', json={'playlists': ''})
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['total'] == 0

    def test_initialize_multiple_playlists(self, client):
        """複数プレイリストで初期化（iPhone形式）"""
        response = client.post('/playlists/test', 
                             json={'playlists': 'Playlist 1\nPlaylist 2\nPlaylist 3'})
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['total'] == 3
        assert data['category'] == 'test'

    def test_reinitialize_existing_playlists(self, client):
        """既存プレイリストに新規追加（iPhone形式）"""
        # 初回初期化
        client.post('/playlists/test', json={'playlists': 'Playlist 1'})
        
        # 追加初期化
        response = client.post('/playlists/test', 
                             json={'playlists': 'Playlist 1\nPlaylist 2'})
        
        data = response.get_json()
        assert data['total'] == 2

    def test_format_with_empty_lines(self, client):
        """空行を含むiPhone形式のテスト"""
        response = client.post('/playlists/test', 
                             json={'playlists': 'Playlist 1\n\nPlaylist 2\n\n\nPlaylist 3\n'})
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['total'] == 3  # 空行は無視される

    def test_no_playlists_field(self, client):
        """playlistsフィールドなしのテスト"""
        response = client.post('/playlists/test', 
                             json={})  # 空のJSONオブジェクト
        assert response.status_code == 200  # 空文字列として処理される
        
        data = response.get_json()
        assert data['total'] == 0

    def test_invalid_playlists_type(self, client):
        """playlists フィールドが文字列以外のテスト"""
        response = client.post('/playlists/test', json={'playlists': ['array', 'not', 'supported']})
        assert response.status_code == 400

    def test_non_json_request(self, client):
        """JSON以外のリクエストのテスト"""
        response = client.post('/playlists/test', 
                             data='Playlist 1\nPlaylist 2',
                             content_type='text/plain')
        assert response.status_code == 400

class TestPlaylistRecommendation:
    """プレイリスト推奨のテスト"""
    
    def setup_method(self):
        """各テストメソッド前の準備"""
        self.test_playlists = 'Playlist A\nPlaylist B\nPlaylist C'
    
    def test_recommend_from_empty_category(self, client):
        """空のカテゴリからの推奨"""
        response = client.get('/playlists/empty/recommend')
        assert response.status_code == 404

    def test_recommend_invalid_category(self, client):
        """無効なカテゴリでの推奨"""
        response = client.get('/playlists/invalid category/recommend')
        assert response.status_code == 400

    def test_recommend_initial_state_get(self, client):
        """初期状態での推奨（GET、全て再生回数0）"""
        client.post('/playlists/test', json={'playlists': self.test_playlists})
        
        response = client.get('/playlists/test/recommend')
        assert response.status_code == 200
        
        # GETは plain text を返すのでテキストデータを確認
        playlist_name = response.get_data(as_text=True)
        assert playlist_name in ['Playlist A', 'Playlist B', 'Playlist C']
    
    def test_recommend_simple_text_response(self, client):
        """プレイリスト名のみをテキストで返す"""
        client.post('/playlists/test', json={'playlists': self.test_playlists})
        
        response = client.get('/playlists/test/recommend')
        assert response.status_code == 200
        
        # プレイリスト名のみを文字列で返す
        playlist_name = response.get_data(as_text=True)
        assert playlist_name in ['Playlist A', 'Playlist B', 'Playlist C']
        assert len(playlist_name) > 0

    def test_recommend_balancing(self, client):
        """再生回数バランシングのテスト"""
        client.post('/playlists/test', json={'playlists': self.test_playlists})
        
        # 複数回推奨してバランシングを確認
        recommended_counts = {}
        for _ in range(9):  # 3個のプレイリストを各3回再生する想定
            response = client.get('/playlists/test/recommend')
            playlist = response.get_data(as_text=True)
            recommended_counts[playlist] = recommended_counts.get(playlist, 0) + 1
        
        # 全てのプレイリストが推奨されることを確認
        assert len(recommended_counts) == 3
        # バランスよく推奨されることを確認（完全に均等でなくてもOK）
        counts = list(recommended_counts.values())
        assert max(counts) - min(counts) <= 1

    def test_single_playlist_repeated_recommendation(self, client):
        """単一プレイリストの繰り返し推奨テスト"""
        client.post('/playlists/test', json={'playlists': 'Single Playlist'})
        
        # 複数回推奨
        for i in range(1, 6):
            response = client.get('/playlists/test/recommend')
            playlist_name = response.get_data(as_text=True)
            assert playlist_name == 'Single Playlist'
    
    def test_iphone_shortcut_workflow(self, client):
        """iPhone ショートカットワークフローのテスト"""
        # 1. iPhone ショートカットからプレイリスト一覧を送信
        response = client.post('/playlists/chill', 
                             json={'playlists': 'Chill Vibes\nLo-fi Beats\nJazz Cafe\nStudy Music'})
        assert response.status_code == 200
        assert response.get_json()['total'] == 4
        
        # 2. iPhone ショートカットからプレイリスト推奨を取得（GET）
        response = client.get('/playlists/chill/recommend')
        assert response.status_code == 200
        
        playlist_name = response.get_data(as_text=True)
        assert playlist_name in ['Chill Vibes', 'Lo-fi Beats', 'Jazz Cafe', 'Study Music']
        
        # 3. 続けて推奨してバランシングを確認
        recommended = set()
        for _ in range(8):  # 4個のプレイリストを各2回再生
            response = client.get('/playlists/chill/recommend')
            playlist_name = response.get_data(as_text=True)
            recommended.add(playlist_name)
        
        # 全てのプレイリストが推奨されたことを確認
        assert len(recommended) == 4

class TestStatistics:
    """統計情報のテスト"""
    
    def test_stats_empty_category(self, client):
        """空のカテゴリの統計"""
        response = client.get('/playlists/empty/stats')
        assert response.status_code == 404

    def test_stats_invalid_category(self, client):
        """無効なカテゴリの統計"""
        response = client.get('/playlists/invalid category/stats')
        assert response.status_code == 400

    def test_stats_after_initialization(self, client):
        """初期化直後の統計"""
        client.post('/playlists/test', json={'playlists': 'A\nB\nC'})
        
        response = client.get('/playlists/test/stats')
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['category'] == 'test'
        assert data['total_playlists'] == 3
        assert data['total_plays'] == 0
        assert data['min_plays'] == 0
        assert data['max_plays'] == 0
        assert data['avg_plays'] == 0.0

    def test_stats_after_plays(self, client):
        """再生後の統計"""
        client.post('/playlists/test', json={'playlists': 'A\nB'})
        
        # 数回再生
        for _ in range(5):
            client.get('/playlists/test/recommend')
        
        response = client.get('/playlists/test/stats')
        data = response.get_json()
        
        assert data['category'] == 'test'
        assert data['total_playlists'] == 2
        assert data['total_plays'] == 5
        assert data['min_plays'] >= 2
        assert data['max_plays'] <= 3
        assert data['avg_plays'] == 2.5

class TestPlaylistListing:
    """プレイリスト一覧のテスト"""
    
    def test_list_empty_category(self, client):
        """空カテゴリの一覧取得"""
        response = client.get('/playlists/empty')
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['category'] == 'empty'
        assert data['playlists'] == {}

    def test_list_invalid_category(self, client):
        """無効なカテゴリの一覧取得"""
        response = client.get('/playlists/invalid category')
        assert response.status_code == 400

    def test_list_populated_category(self, client):
        """データが入ったカテゴリの一覧取得"""
        client.post('/playlists/test', json={'playlists': 'A\nB\nC'})
        
        # 一部を再生
        client.get('/playlists/test/recommend')
        client.get('/playlists/test/recommend')
        
        response = client.get('/playlists/test')
        data = response.get_json()
        
        assert data['category'] == 'test'
        assert len(data['playlists']) == 3
        
        # 再生回数がカウントされていることを確認
        total_plays = sum(item['play_count'] for item in data['playlists'].values())
        assert total_plays == 2

class TestCategoryManagement:
    """カテゴリ管理のテスト"""
    
    def test_list_empty_categories(self, client):
        """空の状態でカテゴリ一覧取得"""
        response = client.get('/categories')
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['categories'] == []

    def test_list_multiple_categories(self, client):
        """複数カテゴリ作成後の一覧取得"""
        categories = ['chill', 'jazz', 'rock']
        for category in categories:
            client.post(f'/playlists/{category}', 
                       json={'playlists': f'{category} playlist'})
        
        response = client.get('/categories')
        data = response.get_json()
        
        assert len(data['categories']) == 3
        for category in categories:
            assert category in data['categories']

class TestDataPersistence:
    """データ永続化のテスト"""
    
    def test_data_persists_between_requests(self, client):
        """リクエスト間でのデータ永続化"""
        # データを作成
        client.post('/playlists/test', json={'playlists': 'A\nB'})
        client.get('/playlists/test/recommend')
        
        # データが保持されているか確認
        response = client.get('/playlists/test/stats')
        data = response.get_json()
        assert data['total_plays'] == 1

    def test_playlist_metadata_structure(self, client):
        """プレイリストメタデータの構造テスト"""
        client.post('/playlists/test', json={'playlists': 'Test Playlist'})
        
        response = client.get('/playlists/test')
        data = response.get_json()
        
        playlist_data = data['playlists']['Test Playlist']
        assert 'name' in playlist_data
        assert 'play_count' in playlist_data
        assert 'last_played' in playlist_data
        assert 'created_at' in playlist_data
        
        assert playlist_data['name'] == 'Test Playlist'
        assert playlist_data['play_count'] == 0
        assert playlist_data['last_played'] is None
        assert playlist_data['created_at'] is not None

    def test_last_played_timestamp_update(self, client):
        """最終再生時刻の更新テスト"""
        client.post('/playlists/test', json={'playlists': 'Test Playlist'})
        
        # 再生前
        response = client.get('/playlists/test')
        data = response.get_json()
        assert data['playlists']['Test Playlist']['last_played'] is None
        
        # 再生
        client.get('/playlists/test/recommend')
        
        # 再生後
        response = client.get('/playlists/test')
        data = response.get_json()
        assert data['playlists']['Test Playlist']['last_played'] is not None

class TestErrorHandling:
    """エラーハンドリングのテスト"""
    
    def test_nonexistent_category_operations(self, client):
        """存在しないカテゴリへの操作"""
        # 推奨取得
        response = client.get('/playlists/nonexistent/recommend')
        assert response.status_code == 404
        
        # 統計取得
        response = client.get('/playlists/nonexistent/stats')
        assert response.status_code == 404

    def test_malformed_json_request(self, client):
        """不正なJSON形式のリクエスト"""
        response = client.post('/playlists/test',
                             data='{"playlists": invalid}',
                             content_type='application/json')
        assert response.status_code == 400

class TestEdgeCases:
    """エッジケースのテスト"""
    
    def test_empty_playlist_names(self, client):
        """空文字のプレイリスト名"""
        response = client.post('/playlists/test', json={'playlists': '\nValid Name'})
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['total'] == 1  # 空文字は無視される

    def test_duplicate_playlist_names(self, client):
        """重複するプレイリスト名"""
        client.post('/playlists/test', json={'playlists': 'Duplicate\nDuplicate'})
        
        response = client.get('/playlists/test/stats')
        data = response.get_json()
        assert data['total_playlists'] == 1  # 重複は排除される

    def test_unicode_playlist_names(self, client):
        """Unicode文字のプレイリスト名"""
        unicode_playlists = '日本語プレイリスト\nCafé Música\n🎵 Emoji Playlist'
        response = client.post('/playlists/test', json={'playlists': unicode_playlists})
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['total'] == 3

    def test_very_long_playlist_names(self, client):
        """非常に長いプレイリスト名"""
        long_name = 'Very Long Playlist Name ' * 10
        response = client.post('/playlists/test', json={'playlists': long_name})
        assert response.status_code == 200  # プレイリスト名の長さ制限なし