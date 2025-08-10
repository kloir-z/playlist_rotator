# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Flask web API for iPhone shortcut integration that manages playlist rotation based on play counts. The system ensures equal playlist rotation by always recommending from the least-played playlists within each category.

## Architecture

### Core Components

**Data Layer**: JSON file-based persistence in the `data/` directory. Each category (e.g., "chill", "jazz") has its own JSON file storing playlist metadata including play counts, timestamps, and creation dates.

**API Layer**: Two Flask applications:
- `app.py` - Development version with debug mode
- `app_production.py` - Production version with logging, environment configuration, and error handling

**iPhone Integration**: Specialized for iPhone Shortcuts with newline-separated string input format (`{"playlists": "Song 1\nSong 2\nSong 3"}`) and POST endpoints that return plain text playlist names.

**Balancing Algorithm**: Tracks play counts per playlist and always selects randomly from the least-played items in each category to ensure equal rotation.

### Key Functions

- `validate_category()` - Enforces category naming rules (alphanumeric, hyphens, underscores only)
- `load_data()/save_data()` - Handle JSON persistence for each category
- `recommend_playlist()` - Core balancing logic that finds minimum play count items and randomly selects one

### API Endpoints

- `POST /playlists/{category}` - Create/update playlist list with automatic deletion of unlisted items (iPhone format only)
- `GET /playlists/{category}/recommend` - Get playlist name for iPhone (returns plain text)
- `GET /playlists/{category}/stats` - View play statistics
- `GET /playlists/{category}` - Get playlist list
- `GET /categories` - List available categories
- `GET /health` - Health check (production only)

## Development Commands

### Setup
```bash
uv sync  # Install all dependencies (production + dev)
```

### Testing
```bash
uv run pytest                            # Run all tests
uv run pytest -v                         # Verbose output
uv run pytest --cov=app                  # With coverage
uv run pytest test_app.py::TestPlaylistRecommendation  # Specific test class
uv run pytest --lf                       # Re-run only failed tests
uv run pytest -m "not slow"              # Skip slow tests
```

### Local Development
```bash
uv run python app.py                     # Start development server (debug mode)
uv run python app_production.py          # Start production server
```

### API Testing
```bash
# Initialize playlists (iPhone format)
curl -X POST http://localhost:5000/playlists/chill \
  -H "Content-Type: application/json" \
  -d '{"playlists": "Chill Mix 1\nChill Mix 2\nChill Mix 3"}'

# Get recommendation (iPhone format - returns plain text)
curl http://localhost:5000/playlists/chill/recommend

# Update playlists (automatically removes unlisted ones)
curl -X POST http://localhost:5000/playlists/chill \
  -H "Content-Type: application/json" \
  -d '{"playlists": "Updated Mix 1\nUpdated Mix 2"}'
```

### Deployment
```bash
chmod +x deploy/deploy.sh
./deploy/deploy.sh    # Deploy to server (modify paths as needed)
```

## Important Notes

- **iPhone-only format**: The API only accepts newline-separated strings in JSON, not arrays or plain text
- **Data persistence**: Each category creates a separate JSON file in `data/` directory
- **Play count balancing**: Algorithm ensures fair rotation by tracking play counts
- **Category validation**: Only alphanumeric characters, hyphens, and underscores allowed in category names
- **Automatic playlist management**: POST updates automatically remove playlists not in the new list
- **Single response format**: All endpoints return data optimized for iPhone Shortcuts (plain text for recommendations)