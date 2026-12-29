"""Draw profile graphics with the banner's 5x7 pixel alphabet."""
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.request import urlopen

OWNER = "MukundhArul"
FONT = {
    "A":"0e11111f111111","B":"1e11111e11111e","C":"0f10101010100f",
    "D":"1e11111111111e","E":"1f10101e10101f","F":"1f10101e101010",
    "G":"0f10101711110f","H":"1111111f111111","I":"0e04040404040e",
    "K":"11121418141211","L":"1010101010101f","M":"111b1515111111",
    "N":"11191915131311","O":"0e11111111110e","P":"1e11111e101010",
    "R":"1e11111e141211","S":"0f10100e01011e","T":"1f040404040404",
    "U":"1111111111110e","V":"11111111110a04","W":"1111111515150a",
    "+":"0004041f040400","-":"0000001f000000","Y":"11110a04040404",".":"00000000000606"," ":"00000000000000",
    "0":"0e11131519110e","1":"040c040404040e","2":"0e11010204081f",
    "3":"1e01010e01011e","4":"02060a121f0202","5":"1f10101e01011e",
    "6":"0e10101e11110e","7":"1f010204080808","8":"0e11110e11110e",
    "9":"0e11110f01010e",
}
CREAM, PEACH, LILAC = "263952", "bf2337", "654238"

def path(color, data):
    return f'<path fill="#{color}" d="{data}"/>'

def pixels(rows, x, y, color, size=1):
    data = ""
    for i, row in enumerate(rows):
        for run in re.finditer("1+", row):
            width = len(run[0])*size
            data += f"M{x+run.start()*size} {y+i*size}h{width}v{size}h-{width}z"
    return path(color, data)

def text(label, cx, y, color, size=1):
    glyphs = [bytes.fromhex(FONT[ch]) for ch in label]
    rows = ["0".join(f"{n:05b}" for n in row) for row in zip(*glyphs)]
    return pixels(rows, cx-len(rows[0])*size//2, y, color, size)

def save(name, w, h, content):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{3*w}" height="{3*h}" '
           f'viewBox="0 0 {w} {h}" shape-rendering="crispEdges">\n'
           f'<path fill="#fff0d8" d="M3 0H{w-3}v2h2v1h1V{h-3}h-1v1h-2v2H3v-2H1v-1H0V3h1V2h2Z"/>\n'
           + "\n".join(content) + "\n</svg>\n")
    Path(f"assets/{name}.svg").write_text(svg, encoding="utf8")

def github(endpoint):
    return json.loads(subprocess.check_output(["gh","api",endpoint]))

def commit_total():
    # Only extract the count. Never print or save any matching commit records.
    token = os.environ.pop("PROFILE_STATS_TOKEN", "").strip()
    scope = "" if token else "+is:public"
    env = dict(os.environ)
    if token:
        env["GH_TOKEN"] = token
    result = subprocess.run(
        ["gh", "api", f"search/commits?q=author:{OWNER}{scope}&per_page=1",
         "--jq", "select(.incomplete_results == false) | .total_count"],
        capture_output=True, text=True, env=env, timeout=60,
    )
    count = result.stdout.strip()
    if result.returncode or not count.isdecimal():
        raise RuntimeError("Commit count unavailable. Check token access or retry later.")
    if token:
        return int(count)
    return int(count) + int(os.environ["COMMIT_ADJUSTMENT"])


def totals():
    commits = commit_total()
    stars = 0
    page = 1
    while True:
        repos = github(f"users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        stars += sum(r["stargazers_count"] for r in repos if not r["fork"] and not r["private"])
        if len(repos) < 100:
            break
        page += 1
    cache = Path("assets/views.txt")
    try:
        with urlopen(f"https://komarev.com/ghpvc/?username={OWNER}&style=flat-square", timeout=15) as response:
            badge = response.read().decode()
        views = int(re.findall(r"<text[^>]*>([0-9,]+)</text>", badge)[-1].replace(",", ""))
    except (OSError, IndexError, ValueError):
        print("View service unavailable. Keeping the previous estimate.")
        views = int(cache.read_text())
    else:
        cache.write_text(f"{views}\n")
    return commits, stars, views

def draw(values):
    for name, icon in [
        ("portfolio","000111000 001000100 111111111 100000001 111101111 100111001 100000001 111111111"),
        ("itch.io","011111110 111111111 110010011 001101100 011111110 010010010 011000110 011111110"),
        ("linkedin","110000000 110000000 000000000 110110110 110111011 110110011 110110011 110110011"),
    ]:
        save(name,84,21,[pixels(icon.split(),8,6,PEACH),text(name.upper(),49,7,CREAM)])
    save("bio", 146, 17, [text("LEARNING DATA SCIENCE",73,5,PEACH)])
    body = [path("eac9ab","M120 12h1v32h-1zM240 12h1v32h-1z")]
    icons = [
        "000111000 001000100 010000010 110000011 010000010 001000100 000111000",
        "000010000 000111000 111111111 011111110 001111100 011101110 011000110",
        "000111000 011000110 100010001 100111001 100010001 011000110 000111000",
    ]
    for x, label, value, icon in zip((60,180,300),("LIFETIME COMMITS","STARS EARNED","PROFILE VIEWS"),values,icons):
        start = x-(len(str(value))*12+12)//2
        body.append(pixels(icon.split(),start,14,PEACH))
        body.append(text(str(value),x+7,11,CREAM,2))
        body.append(text(label,x,35,LILAC))
    save("lifetime",360,55,body)

if __name__ == "__main__":
    draw(totals())
