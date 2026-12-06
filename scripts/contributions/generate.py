from collections import defaultdict
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


SOURCE = "https://github.com/users/joacif/contributions"
HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parent.parent / "assets"
MONTHS = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()
SPACE_COLORS = ["#223743", "#34796F", "#4CB39E", "#73E2BF", "#BEFFED"]


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.levels = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "ContributionCalendar-day" in attrs.get("class", "").split():
            day = date.fromisoformat(attrs["data-date"])
            level = int(attrs["data-level"])
            if day in self.levels or not 0 <= level <= 4:
                raise ValueError(f"Calendário inválido em {day}")
            self.levels[day] = level


def fetch_calendar():
    request = Request(SOURCE, headers={"User-Agent": "joacif-profile-contributions/1.0"})
    with urlopen(request, timeout=25) as reply:
        parser = CalendarParser()
        parser.feed(reply.read().decode("utf-8"))
        parser.close()

    calendar = sorted(parser.levels.items())
    if len(calendar) not in (365, 366):
        raise ValueError(f"Esperava um ano de contribuições, encontrei {len(calendar)} dias")

    first, last = calendar[0][0], calendar[-1][0]
    if (last - first).days != len(calendar) - 1:
        raise ValueError("O calendário recebido tem datas ausentes")

    origin = first - timedelta(days=(first.weekday() + 1) % 7)
    return [(day, *divmod((day - origin).days, 7), level) for day, level in calendar]


def snake_grid(cells):
    squares = []
    labels = []
    for day, column, row, level in cells:
        x, y = 42 + 15 * column, 74 + 15 * row
        squares.append(f'<rect class="level-{level}" x="{x}" y="{y}" width="11" height="11" rx="2"/>')
        if day.day == 1:
            labels.append(f'<text class="month" x="{x}" y="63">{MONTHS[day.month - 1]}</text>')
    return "\n      ".join(squares + labels)


def snake_route(cells):
    active_rows = defaultdict(list)
    for _, column, row, level in cells:
        if level:
            active_rows[column].append(row)

    row = 4
    path = ["M47.5 139.5"]
    for column in range(1, cells[-1][1] + 1):
        candidates = active_rows[column] or [(4, 4, 2, 2, 3, 3, 5, 5)[column % 8]]
        next_row = min(candidates, key=lambda candidate: abs(row - candidate))
        path.append(f"H{47.5 + 15 * column:g}")
        if next_row != row:
            path.append(f"V{79.5 + 15 * next_row:g}")
        row = next_row
    return " ".join(path)


def space_targets(cells):
    targets = []
    for _, column, row, level in cells:
        x, y = 350 + round(8.8 * column), 54 + 9 * row
        size = 7 if level else 4
        inset = 0 if level else 2
        targets.append(
            f'<rect x="{x + inset}" y="{y + inset}" width="{size}" height="{size}" fill="{SPACE_COLORS[level]}"/>'
        )
    return "\n      ".join(targets)


def render(template, replacements):
    svg = (HERE / f"{template}-template.svg").read_text(encoding="utf-8")
    for marker, value in replacements.items():
        placeholder = f"<!-- {marker} -->"
        if svg.count(placeholder) != 1:
            raise ValueError(f"Marcador inválido em {template}: {marker}")
        svg = svg.replace(placeholder, value)
    return svg


def main():
    cells = fetch_calendar()
    route = snake_route(cells)
    snake = render(
        "snake",
        {
            "CONTRIBUTION_GRID": snake_grid(cells),
            "SNAKE_ROUTE": f'<path id="snake-route" pathLength="100" d="{route}"/>',
            "SNAKE_MOTION": f'offset-path: path("{route}");',
        },
    )
    space = render("space", {"CONTRIBUTION_TARGETS": space_targets(cells)})
    for filename, svg in (("contributions-snake.svg", snake), ("contributions-space.svg", space)):
        (OUTPUT / filename).write_text(svg, encoding="utf-8", newline="\n")
    print(f"Calendário de {cells[0][0]} a {cells[-1][0]} renderizado.")


if __name__ == "__main__":
    main()
