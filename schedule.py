from nba_api.live.nba.endpoints import scoreboard
import time
import os

# Simple in-memory TTL cache to reduce calls to the live API when deployed publicly.
# TTL can be configured via the environment variable `SCHEDULE_TTL` (seconds).
_cache = None
_cache_time = 0
_ttl = float(os.environ.get('SCHEDULE_TTL', '15'))


def _fetch_schedule():
    games = scoreboard.ScoreBoard()
    data = games.get_dict()

    output = []
    for game in data.get('scoreboard', {}).get('games', []):
        home = game.get('homeTeam', {}).get('teamName', '')
        away = game.get('awayTeam', {}).get('teamName', '')
        home_score = game.get('homeTeam', {}).get('score') or ''
        away_score = game.get('awayTeam', {}).get('score') or ''
        status = game.get('gameStatusText') or ''

        output.append({
            'home': home,
            'away': away,
            'home_score': home_score,
            'away_score': away_score,
            'status': status,
        })

    return output


def get_schedule(force_refresh: bool = False):
    """Return a list of games. Uses an in-memory TTL cache by default.

    Args:
        force_refresh: if True, bypass the cache and fetch fresh data.
    """
    global _cache, _cache_time
    now = time.time()
    if not force_refresh and _cache is not None and (now - _cache_time) < _ttl:
        return _cache

    result = _fetch_schedule()
    _cache = result
    _cache_time = now
    return result
