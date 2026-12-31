"""Draw a self-contained profile graphic using only the public GitHub view."""
import calendar
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

USER = "stephen-guan-researcher"


def read_public(url):
    request = Request(url, headers={"User-Agent": USER + "-profile", "Accept-Language": "en-US"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


class Contributions(HTMLParser):
    """Join cells and accessible tooltips by ID. Never infer counts from colors."""
    def __init__(self):
        super().__init__()
        self.days, self.tips, self.reading = {}, {}, None

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "td" and "data-date" in props:
            day = date.fromisoformat(props["data-date"])
            self.days[day] = (props["id"], int(props["data-level"]))
        if tag == "tool-tip":
            self.reading = props.get("for")

    def handle_data(self, data):
        if self.reading:
            match = re.search(r"(No|[0-9,]+) contributions? on ", data)
            if match:
                value = match[1].replace(",", "")
                self.tips[self.reading] = 0 if value == "No" else int(value)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.reading = None

    def values(self):
        ordered = sorted(self.days)
        if not 365 <= len(ordered) <= 371 or (ordered[-1]-ordered[0]).days != len(ordered)-1:
            raise ValueError("Incomplete GitHub calendar")
        return {day: (self.tips[self.days[day][0]], self.days[day][1]) for day in ordered}


def fetch():
    repos = []
    for page in range(1, 101):
        url = f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}"
        batch = json.loads(read_public(url))
        if not isinstance(batch, list):
            raise ValueError("Repository list unavailable")
        repos.extend(batch)
        if len(batch) < 100:
            break
    return repos, read_public(f"https://github.com/users/{USER}/contributions")


def collect(repos, html):
    public = {r["name"]: r for r in repos if not r["private"] and not r["fork"]
              and r["owner"]["login"] == USER}
    if not public:
        raise ValueError("No original public repositories")
    graph = Contributions()
    graph.feed(html)
    days = graph.values()
    total = sum(n for n, _ in days.values())
    heading = re.search(r'([0-9,]+)\s+contributions?\s+in the last year', html)
    if heading and total != int(heading[1].replace(",", "")):
        raise ValueError("Contribution count mismatch")
    langs = Counter(r["language"] for r in public.values() if r.get("language"))
    stars = sum(r["stargazers_count"] for r in public.values())
    return days, total, len(public), stars, langs


def route_for(cells, columns):
    # Sweep columns in chronological order, turning only after entering a new one.
    # The next move is always to an adjacent cell, never back through the tail.
    food = defaultdict(list)
    for (x, y), (n, _) in cells.items():
        if n:
            food[x].append(y)
    path = [(-1, 3)]
    for col in range(columns):
        y = path[-1][1]
        if food[col]:
            top, bottom = min(food[col]), max(food[col])
            start, end = ((top, bottom) if abs(y-top) <= abs(y-bottom) else (bottom, top))
            if top < y < bottom:
                # Enter from one end to avoid doubling back in a busy column.
                pad = 0.5
                for row in range(y, start, 1 if y < start else -1):
                    path.append((col-pad, row))
                path.append((col-pad, start))
                y = start
        else:
            end = y
        step = 1 if end >= y else -1
        path.extend((col, row) for row in range(y, end + step, step))
    path.append((columns, path[-1][1]))
    if not set(k for k, v in cells.items() if v[0]) <= set(path):
        raise ValueError("Not all active cells were visited")
    return path


def snake(days):
    start = min(days)
    start -= timedelta(days=(start.weekday()+1) % 7)
    cells = {divmod((d-start).days, 7): values for d, values in days.items()}
    cols = max(x for x, y in cells)+1
    pitch = 954 / cols
    def pos(x, y):
        return (43 + (x+0.5)*pitch, 456 + y*18)
    route = route_for(cells, cols)
    # Lead in and out of view, then pause while the complete year reappears.
    pause = max(10, len(route) // 20)
    route = [(-1, 3)]*9 + route + [(cols, route[-1][1])]*pause
    n = len(route)-1
    duration = max(14, min(35, n * .16))
    first_frame = 17
    begin = -duration * first_frame / n
    colors = ["#21304b", "#394779", "#5764ac", "#9079e7", "#c8a8ff"]
    out = ['<g clip-path="url(#grid)">']
    for x in range(cols):
        for level, color in enumerate(colors):
            path = []
            for y in range(7):
                if cells.get((x, y), (-1, -1))[1] == level:
                    a,b = pos(x,y)
                    path.append(f'M{a-7:.1f},{b-7}h14v14h-14z')
            if path:
                out.append(f'<path d="{"".join(path)}" fill="{color}"/>')
    for (x, y), (count, level) in cells.items():
        if not count:
            continue
        a,b = pos(x,y)
        t = route.index((x,y))/n
        out.append(f'<rect x="{a-7:.1f}" y="{b-7}" width="14" height="14" fill="#21304b" opacity="0">'
                   f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{t:.5f};{t+.002:.5f};.967;.995;1" begin="{begin:.3f}s" dur="{duration:.2f}s" repeatCount="indefinite"/></rect>')
    for i, color in reversed(list(enumerate(["#aeffb4","#69f6c4","#49dfcc","#41c5d9","#44a3d6","#5280ca","#5d68ac"]))):
        points = [route[0]]*i + route[:len(route)-i]
        coords = ";".join("%.1f %d" % pos(x,y) for x,y in points)
        size = 8 if i==0 else 7-i*.45
        fx, fy = pos(*points[first_frame])
        out.append(f'<g transform="translate({fx:.1f} {fy})"><animateTransform attributeName="transform" type="translate" values="{coords}" begin="{begin:.3f}s" dur="{duration:.2f}s" repeatCount="indefinite"/>'
                   f'<rect x="{-size}" y="{-size}" width="{size*2}" height="{size*2}" rx="{size*.46:.1f}" fill="{color}"/>')
        if i==0:
            angles = []
            for (x,y), (a,b) in zip(points, points[1:]):
                angles.append("90" if y<b else "-90" if y>b else "0")
            out.append(f'<g><animateTransform attributeName="transform" type="rotate" calcMode="discrete" values="{";".join(angles+["0"])}" begin="{begin:.3f}s" dur="{duration:.2f}s" repeatCount="indefinite"/>'
                       '<path d="M8 0h4l2 -2m-2 2 2 2" fill="none" stroke="#ff919c" stroke-width="1.5"/>'
                       '<path d="M2 -5h3v3H2zM2 2h3v3H2z" fill="#0e172d"/></g>')
        out.append('</g>')
    out.append('</g>')
    return ''.join(out)


def draw(days, total, repo_count, stars, langs):
    end = max(days)
    text_main = '#f1f6ff'
    gray = '#a7b7d5'
    mint = '#6bf3cb'
    purple = '#bea3ff'
    t = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="606" viewBox="0 0 1040 606" role="img">'
         f'<title>{USER} · public activity through {end}</title>'
         f'<desc>{total} contributions on the public calendar. {repo_count} public non-fork repositories with {stars} stars. Each classified repository counts once, by primary language.</desc>',
         '<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#5ce9d2" stop-opacity=".36"/><stop offset="1" stop-color="#4199ec" stop-opacity=".04"/></linearGradient>'
         '<clipPath id="grid"><rect x="42" y="443" width="956" height="136"/></clipPath></defs>',
         '<rect width="1040" height="606" rx="21" fill="#0e1931"/>',
         '<path d="M522 27V162M36 187H1004M36 390H1004" stroke="#273959" stroke-width="1.5"/>',
         '<g font-family="Helvetica Neue,Arial,sans-serif">']
    def text(x,y,s,sz=17,c=gray,w=400,anchor="start"):
        t.append(f'<text x="{x}" y="{y}" font-size="{sz}" text-anchor="{anchor}" font-weight="{w}" fill="{c}">{escape(str(s))}</text>')
    text(42,47,'GitHub stats',23,text_main,700)
    text(484,46,end.strftime('%d %b %Y'),16,gray,400,'end')
    for x, value, label, color in [(42,total,'Contributions¹',mint),(235,repo_count,'Public repos²',purple),(402,stars,'Stars²','#ffbe83')]:
        text(x,111,f"{value:,}",40,color,700)
        text(x,140,label,18,text_main,500)
    text(42,168,'¹ Past year   ·   ² Excludes forks',15)
    text(558,47,'Languages',23,text_main,700)
    text(996,46,'Primary language per repo',16,gray,400,'end')
    # Each repository with a detected primary language has exactly one vote.
    pairs = sorted(langs.items(), key=lambda t:(-t[1],t[0]))
    if len(pairs)>4:
        pairs = pairs[:3]+[("Other",sum(v for _,v in pairs[3:]))]
    denom = sum(langs.values()) or 1
    langcolors = {"Python":"#77c6ff","Jupyter Notebook":"#ffa878","JavaScript":"#ffde80"}
    offset=0
    if not pairs:
        text(558,118,'No classified repositories yet.')
    for i,(name,num) in enumerate(pairs):
        ratio=num/denom
        color=langcolors.get(name,[mint,purple,"#ff95b7","#98a9ce"][i])
        circ=math.pi*2*41
        t.append(f'<circle cx="610" cy="115" r="41" fill="none" stroke="{color}" stroke-width="17" stroke-dasharray="{max(.5,circ*ratio-3):.2f} {circ:.2f}" transform="rotate({offset*360-90:.2f} 610 115)"/>')
        offset+=ratio
        y=88+(3-len(pairs))*5+i*(31 if len(pairs)<4 else 24)
        t.append(f'<circle cx="693" cy="{y-6}" r="5" fill="{color}"/>')
        text(708,y,name,17,text_main,500)
        text(996,y,f'{num} of {denom}',18,color,600,'end')
    text(42,225,'Monthly contributions',22,text_main,600)
    months=[divmod(end.year*12+end.month-1-i,12) for i in range(11,-1,-1)]
    counts=[sum(n for day,(n,_) in days.items() if (day.year,day.month-1)==ym) for ym in months]
    text(996,224,'Last 12 months',16,gray,400,'end')
    for y in (264,300,336):
        t.append(f'<path d="M54 {y}H986" fill="none" stroke="#253859" stroke-dasharray="4 6"/>')
    dots=[(58+84*i,335-round(76*num/max(max(counts),1))) for i,num in enumerate(counts)]
    line="M"+" L".join(f'{x} {y}' for x,y in dots)
    t.append(f'<path d="{line}V340H58Z" fill="url(#area)"/>')
    t.append(f'<path d="{line}" fill="none" stroke="{mint}" stroke-linejoin="round" stroke-width="3.5" pathLength="1"><animate attributeName="stroke-dasharray" values="0 1;1 0;1 0" keyTimes="0;0.16;1" dur="16s" repeatCount="indefinite"/></path>')
    for (x,y),(_,month),num in zip(dots,months,counts):
        t.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#0e1931" stroke="{mint}" stroke-width="3"/>')
        text(x,367,calendar.month_abbr[month+1],16.5,gray,400,"middle")
        if num:
            text(x,y-13,num,17,mint,600,'middle')
    text(42,429,'Contribution snake',22,text_main,600)
    text(807,427,'Less',15.5)
    for j,c in enumerate(('#21304b','#394779','#5764ac','#9079e7','#c8a8ff')):
        t.append(f'<rect x="{851+j*19}" y="414" width="14" height="14" rx="2" fill="{c}"/>')
    text(996,427,'More',15.5,gray,400,'end')
    t.append(snake(days))
    t.append('</g></svg>')
    svg="\n".join(t)+"\n"
    ElementTree.fromstring(svg)
    return svg


if __name__ == "__main__":
    output = Path(sys.argv[1])
    svg = draw(*collect(*fetch()))
    output.write_text(svg, encoding="utf-8")
