"""Generate profile activity SVG from GitHub's public calendar and PR search."""
import datetime as dt
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import urllib.parse
import urllib.request

from theme import BLACK, WHITE, GRAY, YELLOW, RED, HEART, STILL, font_css

USER = os.environ.get('PROFILE_USER', 'sting-raider')
def fetch(url):
    headers = {'User-Agent': 'profile-activity-generator', 'Accept': 'application/vnd.github+json'}
    if url.startswith('https://api.github.com/') and os.environ.get('GH_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=45) as response:
        return response.read().decode()

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.target = None
        self.buffer = ''
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a:
            self.days[a['id']] = {'date': a['data-date'], 'level': int(a['data-level'])}
        if tag == 'tool-tip' and a.get('for') in self.days:
            self.target = a['for']
            self.buffer = ''
    def handle_data(self, data):
        if self.target: self.buffer += data
    def handle_endtag(self, tag):
        if tag == 'tool-tip' and self.target:
            match = re.match(r'([\d,]+) contribution', self.buffer)
            if not match and not self.buffer.startswith('No contributions'):
                raise ValueError('Unrecognized calendar tooltip')
            self.days[self.target]['count'] = int(match[1].replace(',', '')) if match else 0
            self.target = None

def render():
    raw = fetch(f'https://github.com/users/{USER}/contributions')
    calendar = Calendar()
    calendar.feed(raw)
    days = sorted(calendar.days.values(), key=lambda d: d['date'])
    if len(days) < 350 or any('count' not in d for d in days):
        raise ValueError('Incomplete GitHub contribution calendar; keeping previous asset')
    summary = re.search(r'([\d,]+)\s+contributions\s+in the last year', raw)
    if not summary: raise ValueError('GitHub annual total missing')
    def prs(extra):
        q = urllib.parse.quote(f'is:pr author:{USER} {extra}')
        result = json.loads(fetch(f'https://api.github.com/search/issues?q={q}&per_page=1'))
        if result.get('incomplete_results'): raise ValueError('Incomplete PR results')
        return result['total_count']
    pr_total, merged = prs(''), prs('is:merged')
    # Determination ramp: empty -> blood red -> orange -> yellow.
    colors = ['#161616','#4d0b0b','#a3151b','#ff8c1a',YELLOW]
    # The soul sweeps the calendar in 6 of every 8 seconds; each week jumps and lights up as it passes.
    motion = ('.wk{animation:wk 8s infinite}@keyframes wk{0%{transform:translateY(-7px);filter:brightness(2.2)}7%,100%{transform:none;filter:none}}'
              '.sweep{opacity:0;animation:sweep 8s linear infinite}@keyframes sweep{0%{opacity:1;transform:translateX(0)}75%{opacity:1;transform:translateX(901px)}75.1%,100%{opacity:0;transform:translateX(901px)}}'
              '.hot{animation:hot 1s steps(2,end) infinite alternate}@keyframes hot{to{fill:#fff}}'
              '.save{transform-box:fill-box;transform-origin:center;animation:save 3s steps(8,end) infinite}@keyframes save{50%{transform:rotate(180deg) scale(.65)}100%{transform:rotate(360deg)}}' + STILL)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="370" viewBox="0 0 1000 370" role="img" aria-labelledby="title desc"><title id="title">Contribution SAVE file</title><desc id="desc">GitHub contribution calendar and all-time public authored pull requests.</desc><style>{font_css("mono","big")}text{{font-family:mono}}{motion}</style><rect width="1000" height="370" fill="{BLACK}"/><rect x="14" y="14" width="972" height="342" fill="none" stroke="{WHITE}" stroke-width="4"/>']
    def text(x,y,value,size=16,color=WHITE,font='mono'):
        s.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{color}">{html.escape(str(value))}</text>')
    text(55,54,'* SAVE FILE / CONTRIBUTION HISTORY',32,YELLOW)
    for x,value,label in [(55,summary[1],'CONTRIBUTIONS / LAST YEAR'),(430,pr_total,'PUBLIC PRs / ALL TIME'),(755,merged,'MERGED / ALL TIME')]:
        text(x,110,value,40,WHITE,'big'); text(x,138,label,16,GRAY)
    start = dt.date.fromisoformat(days[0]['date'])
    week = None
    for d in days:
        date = dt.date.fromisoformat(d['date'])
        col = (date-start).days//7; row=(date.weekday()+1)%7
        if col != week:
            s.append(('</g>' if week is not None else '') + f'<g class="wk" style="animation-delay:{col*17/901*6-8:.2f}s">')
            week = col
        hot = ' class="hot"' if d['level'] == 4 else ''
        s.append(f'<rect{hot} x="{55+col*17}" y="{185+row*17}" width="13" height="13" fill="{colors[d["level"]]}"><title>{d["date"]}: {d["count"]} contributions</title></rect>')
    s.append(f'</g><g transform="translate(61 240)"><path class="sweep" d="{HEART}" fill="{RED}"/></g>')
    s.append(f'<g transform="translate(930 48)"><path class="save" d="M0 -24h6v12h6v6h12v6H12v6H6v12H0V6h-6V0h-12v-6h12v-6H0z" fill="{YELLOW}"/></g>')
    text(55,172,days[0]['date'],16,GRAY); text(807,172,days[-1]['date'],16,GRAY)
    text(55,336,'LESS',16,GRAY)
    for i,c in enumerate(colors): s.append(f'<rect x="{103+i*20}" y="324" width="13" height="13" fill="{c}"/>')
    text(212,336,'MORE',16,GRAY)
    text(564,336,'Updated '+dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')+' / refreshes daily',16,GRAY)
    s.append('</svg>')
    dest=Path('assets/activity.svg'); dest.parent.mkdir(exist_ok=True)
    dest.write_text(''.join(s),encoding='utf-8')
    print(f'Annual contributions: {summary[1]}; authored PRs: {pr_total}; merged: {merged}')

if __name__ == '__main__': render()
