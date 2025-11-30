import os
from flask import Flask, render_template_string, jsonify
from schedule import get_schedule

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


if __name__ == '__main__':
  port = int(os.environ.get('PORT', 5000))
  debug_env = os.environ.get('FLASK_DEBUG')
  debug = True if debug_env and debug_env.lower() in ('1', 'true', 'yes') else False
  app.run(host='0.0.0.0', port=port, debug=debug)
