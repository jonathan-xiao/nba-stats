import os
from flask import Flask, render_template_string, jsonify
from schedule import get_schedule
from nba_api.stats.static import players
from nba_api.stats.endpoints import commonplayerinfo, playercareerstats, playergamelog
from nba_api.live.nba.endpoints import scoreboard, boxscore
import typing
import pandas as pd

app = Flask(__name__)

TEMPLATE = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="30">
  <title>NBA Live Schedule</title>
  <style>
    body{font-family:system-ui, -apple-system, 'Segoe UI', Roboto, Arial;}
    table{border-collapse:collapse;width:90%;margin:24px auto}
    th,td{border:1px solid #ddd;padding:10px;text-align:left}
    th{background:#f4f4f4}
    caption{font-size:1.25rem;margin-bottom:8px}
  </style>
</head>
<body>
  <h1 style="text-align:center">NBA Live Schedule</h1>
  <table>
    <thead>
      <tr><th>Away</th><th>Score</th><th>Home</th><th>Score</th><th>Status</th></tr>
    </thead>
    <tbody>
      {% for g in games %}
      <tr>
        <td>{{ g['away'] }}</td>
        <td>{{ g['away_score'] }}</td>
        <td>{{ g['home'] }}</td>
        <td>{{ g['home_score'] }}</td>
        <td>{{ g['status'] }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  <section style="width:90%;margin:24px auto;">
    <h2>Player search</h2>
    <p>Search for a player by name and see basic info.</p>
    <input id="player-q" placeholder="e.g. LeBron James" style="width:60%;padding:8px" />
    <button id="player-search">Search</button>
    <div id="player-results" style="margin-top:12px"></div>
  </section>

  <script>
  async function fetchSchedule(){
    try{
      const res = await fetch('/api/schedule');
      const games = await res.json();
      const tbody = document.querySelector('table tbody');
      tbody.innerHTML = games.map(g => `\n      <tr>\n        <td>${g.away}</td>\n        <td>${g.away_score}</td>\n        <td>${g.home}</td>\n        <td>${g.home_score}</td>\n        <td>${g.status}</td>\n      </tr>`).join('');
    }catch(e){ console.error('Failed to fetch schedule', e); }
  }

  document.getElementById('player-search').addEventListener('click', async ()=>{
    const q = document.getElementById('player-q').value.trim();
    if(!q) return;
    const container = document.getElementById('player-results');
    try{
      const res = await fetch('/api/player?q=' + encodeURIComponent(q));
      const data = await res.json();
      if(!Array.isArray(data) || data.length === 0){ container.innerHTML = '<em>No players found</em>'; return; }
      container.innerHTML = '<ul>' + data.map(p => `<li><strong>${p.full_name}</strong> — id:${p.id} — active:${p.is_active} <button onclick="showRecent(${p.id},1)">Last</button> <button onclick="showRecent(${p.id},5)">Last 5</button> <button onclick="showCurrent(${p.id})">Current Game</button></li>`).join('') + '</ul>';
    }catch(err){ container.innerHTML = '<div style="color:crimson">Error searching players</div>'; console.error(err); }
  });

  // initial schedule load
  fetchSchedule();
  setInterval(fetchSchedule, 30000);

  window.showDetails = async function showDetails(id){
    const container = document.getElementById('player-results');
    try{
      const res = await fetch('/api/player/' + id);
      if(!res.ok) throw new Error('Server returned ' + res.status);
      const d = await res.json();
      if(!d){ container.innerHTML = '<em>No details</em>'; return; }

      // safely extract common player info fields
      let name = '';
      let team = '';
      let pos = '';
      let height = '';
      let weight = '';
      try{ name = d.info['commonPlayerInfo'][0]['DISPLAY_FIRST_LAST'] || ''; }catch(e){}
      try{ team = d.info['commonPlayerInfo'][0]['TEAM_NAME'] || ''; }catch(e){}
      try{ pos = d.info['commonPlayerInfo'][0]['POSITION'] || ''; }catch(e){}
      try{ height = d.info['commonPlayerInfo'][0]['HEIGHT'] || ''; }catch(e){}
      try{ weight = d.info['commonPlayerInfo'][0]['WEIGHT'] || ''; }catch(e){}

      let html = `<h3>${name} ${team ? '— ' + team : ''}</h3>`;
      html += `<p><strong>Position:</strong> ${pos} — <strong>Height:</strong> ${height} — <strong>Weight:</strong> ${weight}</p>`;

      // career stats table (if any)
      if(d.career && d.career.length){
        html += '<h4>Career (per season)</h4>';
        html += '<table style="width:100%;border-collapse:collapse"><thead>';
        const cols = Object.keys(d.career[0]);
        html += '<tr>' + cols.map(c=>`<th style="border:1px solid #ddd;padding:6px">${c}</th>`).join('') + '</tr></thead><tbody>';
        html += d.career.map(row=>'<tr>' + cols.map(c=>`<td style="border:1px solid #ddd;padding:6px">${row[c] ?? ''}</td>`).join('') + '</tr>').join('');
        html += '</tbody></table>';
      }

      container.innerHTML = html;
    }catch(err){
      container.innerHTML = `<div style="color:crimson"><strong>Error loading details:</strong> ${String(err)}</div>`;
      console.error(err);
    }
  }

  // show recent games (count)
  window.showRecent = async function showRecent(id, count){
    const container = document.getElementById('player-results');
    container.innerHTML = '<em>Loading recent games...</em>';
    try{
      const res = await fetch(`/api/player/${id}/recent?count=${count}`);
      if(!res.ok) throw new Error('Server returned ' + res.status);
      const data = await res.json();
      if(!Array.isArray(data) || data.length === 0){ container.innerHTML = '<em>No recent games found</em>'; return; }
      let html = `<h4>Last ${data.length} games for ${data[0].PLAYER_NAME || ''}</h4>`;
      html += '<table style="width:100%;border-collapse:collapse"><thead><tr>' + Object.keys(data[0]).map(c=>`<th style="border:1px solid #ddd;padding:6px">${c}</th>`).join('') + '</tr></thead><tbody>';
      html += data.map(row=>'<tr>' + Object.keys(row).map(c=>`<td style="border:1px solid #ddd;padding:6px">${row[c] ?? ''}</td>`).join('') + '</tr>').join('');
      html += '</tbody></table>';
      container.innerHTML = html;
    }catch(err){ container.innerHTML = `<div style="color:crimson">Error: ${String(err)}</div>`; console.error(err); }
  }

  // show current game (if player is currently in a live game)
  window.showCurrent = async function showCurrent(id){
    const container = document.getElementById('player-results');
    container.innerHTML = '<em>Checking for current game...</em>';
    try{
      const res = await fetch(`/api/player/${id}/current`);
      if(!res.ok) throw new Error('Server returned ' + res.status);
      const data = await res.json();
      if(!data || Object.keys(data).length === 0){ container.innerHTML = '<em>Not currently playing in a live game</em>'; return; }
      // show brief boxscore info
      let html = `<h4>Live game: ${data.get('gameId') || ''} — ${data.get('homeTeam',{}).get('teamName') || ''} vs ${data.get('awayTeam',{}).get('teamName') || ''}</h4>`;
      html += '<pre style="white-space:pre-wrap">' + JSON.stringify(data, null, 2) + '</pre>';
      container.innerHTML = html;
    }catch(err){ container.innerHTML = `<div style="color:crimson">Error: ${String(err)}</div>`; console.error(err); }
  }
  </script>
</body>
</html>
"""


@app.route('/')
def index():
    games = get_schedule()
    return render_template_string(TEMPLATE, games=games)


@app.route('/api/schedule')
def api_schedule():
    return jsonify(get_schedule())


@app.route('/api/player')
def api_player():
  """Query parameter `q` is a player name substring. Returns matching static player dicts."""
  from flask import request
  q = request.args.get('q', '').strip().lower()
  if not q:
    return jsonify([])

  all_players: typing.List[dict] = players.get_players()
  matches = [p for p in all_players if q in p.get('full_name', '').lower()]
  # return up to 10 matches
  return jsonify(matches[:10])


@app.route('/api/player/<int:player_id>')
def api_player_details(player_id: int):
    """Return detailed player info and career stats for a player id."""
    try:
        info = commonplayerinfo.CommonPlayerInfo(player_id=player_id).get_dict()
    except Exception:
        info = {}
    try:
        dfs = playercareerstats.PlayerCareerStats(player_id=player_id).get_data_frames()
        # convert first dataframe (season totals or career) to list of dicts if present
        career = []
        if isinstance(dfs, list) and len(dfs) > 0 and isinstance(dfs[0], pd.DataFrame):
            career = dfs[0].fillna('').to_dict(orient='records')
    except Exception:
        career = []

    return jsonify({'info': info, 'career': career})
def _find_player_in_box_dict(d, player_id):
    """Recursively search nested dict/list for a dict containing player id under keys 'personId' or 'playerId'."""
    if isinstance(d, dict):
        # check common keys
        for key in ('personId', 'playerId'):
            if key in d and d[key] == player_id:
                return d
        for v in d.values():
            found = _find_player_in_box_dict(v, player_id)
            if found:
                return found
    elif isinstance(d, list):
        for item in d:
            found = _find_player_in_box_dict(item, player_id)
            if found:
                return found
    return None


@app.route('/api/player/<int:player_id>/recent')
def api_player_recent(player_id: int):
    """Return the most recent player game logs (count param) using stats PlayerGameLog."""
    from flask import request
    try:
        count = int(request.args.get('count', '5'))
    except Exception:
        count = 5
    try:
        dfs = playergamelog.PlayerGameLog(player_id=player_id).get_data_frames()
        if isinstance(dfs, list) and len(dfs) > 0:
            df = dfs[0]
            # assume df is reverse chronological; take first `count` rows
            recent = df.head(count).fillna('').to_dict(orient='records')
            return jsonify(recent)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    return jsonify([])


@app.route('/api/player/<int:player_id>/current')
def api_player_current(player_id: int):
    """Check live scoreboard and return the boxscore for the game the player is currently in, if any."""
    try:
        sb = scoreboard.ScoreBoard()
        data = sb.get_dict()
        games = data.get('scoreboard', {}).get('games', [])
        for g in games:
            gid = g.get('gameId') or g.get('gameID') or g.get('id')
            if not gid:
                continue
            try:
                bs = boxscore.BoxScore(game_id=gid).get_dict()
            except Exception:
                continue
            # search for player in boxscore structure
            found = _find_player_in_box_dict(bs, player_id)
            if found:
                # return summary: game meta and found player dict
                summary = {
                    'gameId': gid,
                    'game': g,
                    'player': found,
                }
                return jsonify(summary)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    return jsonify({})


if __name__ == '__main__':
  port = int(os.environ.get('PORT', 5000))
  debug_env = os.environ.get('FLASK_DEBUG')
  debug = True if debug_env and debug_env.lower() in ('1', 'true', 'yes') else False
  app.run(host='0.0.0.0', port=port, debug=debug)
