"""Сборка презентации TaskFlow по структуре из технического задания."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent
SCREENS = BASE / "screens"

# ── Палитра ────────────────────────────────────────────────────────────────
BG = "0B101B"
PANEL = "141C2E"
PANEL_2 = "1A2439"
BORDER = "26324C"
TEXT = "E9EEFB"
MUTED = "93A0B8"
MUTED_2 = "6F7C94"
ACCENT = "7C8CFF"
VIOLET = "A78BFA"
GREEN = "3DDC97"
AMBER = "F5C451"
RED = "FB7185"
BLUE = "60A5FA"
WHITE = "FFFFFF"

FONT = "Segoe UI"
MONO = "Consolas"

W, H = 13.333, 7.5
M = 0.75
CW = W - 2 * M

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def set_font(run, size=16, color=TEXT, bold=False, font=FONT, italic=False):
    run.font.size = Pt(size)
    run.font.color.rgb = rgb(color)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font
    # Для кириллицы задаём и восточноазиатский шрифт
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", font)


def shape(slide, x, y, w, h, fill=None, line=None, line_w=1.0,
          kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    item = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    item.shadow.inherit = False
    if fill:
        item.fill.solid()
        item.fill.fore_color.rgb = rgb(fill)
    else:
        item.fill.background()
    if line:
        item.line.color.rgb = rgb(line)
        item.line.width = Pt(line_w)
    else:
        item.line.fill.background()
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE and radius is not None:
        try:
            item.adjustments[0] = radius
        except Exception:
            pass
    item.text_frame.word_wrap = True
    return item


def text(slide, x, y, w, h, value, size=16, color=TEXT, bold=False,
         font=FONT, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         spacing=1.05, space_after=0, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    p.space_after = Pt(space_after)
    run = p.add_run()
    run.text = value
    set_font(run, size, color, bold, font, italic)
    return box


def rich(slide, x, y, w, h, items, size=15, color=TEXT, bullet_color=ACCENT,
         gap=9, spacing=1.18):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = spacing
        p.space_after = Pt(gap)
        marker = p.add_run()
        marker.text = "▸  "
        set_font(marker, size, bullet_color, bold=True)
        body = p.add_run()
        body.text = item
        set_font(body, size, color)
    return box


def background(slide):
    shape(slide, 0, 0, W, H, fill=BG, kind=MSO_SHAPE.RECTANGLE)
    shape(slide, 10.4, -1.9, 5.0, 5.0, fill="101A2C", kind=MSO_SHAPE.OVAL)
    shape(slide, -2.2, 5.6, 4.2, 4.2, fill="0E1625", kind=MSO_SHAPE.OVAL)


def header(slide, number, kicker, title):
    shape(slide, M, 0.58, 0.07, 0.5, fill=ACCENT, kind=MSO_SHAPE.RECTANGLE)
    text(slide, M + 0.2, 0.56, 8.0, 0.3,
         f"{number:02d}  ·  {kicker.upper()}", size=10.5, color=ACCENT, bold=True)
    text(slide, M, 0.92, CW, 0.7, title, size=30, color=TEXT, bold=True)
    shape(slide, M, 1.45, 1.1, 0.03, fill=VIOLET, kind=MSO_SHAPE.RECTANGLE)


def footer(slide, number):
    shape(slide, M, 7.05, CW, 0.012, fill=BORDER, kind=MSO_SHAPE.RECTANGLE)
    text(slide, M, 7.14, 5.0, 0.25, "TaskFlow · учебный проект", size=9.5, color=MUTED_2)
    text(slide, W - M - 1.0, 7.14, 1.0, 0.25, f"{number:02d} / 15",
         size=9.5, color=MUTED_2, align=PP_ALIGN.RIGHT)


def new_slide(number=None, kicker=None, title=None):
    slide = prs.slides.add_slide(BLANK)
    background(slide)
    if title:
        header(slide, number, kicker, title)
    return slide


def card(slide, x, y, w, h, fill=PANEL, line=BORDER):
    return shape(slide, x, y, w, h, fill=fill, line=line, radius=0.07)


def numbered_card(slide, x, y, w, h, num, title, body, tone=ACCENT):
    card(slide, x, y, w, h)
    shape(slide, x + 0.26, y + 0.26, 0.52, 0.52, fill="1E2940", line=None, radius=0.16)
    text(slide, x + 0.26, y + 0.32, 0.52, 0.4, num, size=14, color=tone,
         bold=True, align=PP_ALIGN.CENTER)
    text(slide, x + 0.95, y + 0.3, w - 1.2, 0.4, title, size=15.5, bold=True)
    text(slide, x + 0.26, y + 0.95, w - 0.5, h - 1.1, body, size=12.5,
         color=MUTED, spacing=1.3)


def picture(slide, filename, x, y, w):
    path = SCREENS / filename
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    pic.line.color.rgb = rgb(BORDER)
    pic.line.width = Pt(1.1)
    return pic


def code_panel(slide, x, y, w, h, lines, size=12, title=None):
    card(slide, x, y, w, h, fill="0D1524", line=BORDER)
    if title:
        text(slide, x + 0.28, y + 0.2, w - 0.5, 0.28, title.upper(), size=9.5,
             color=MUTED_2, bold=True)
        top = y + 0.55
    else:
        top = y + 0.25
    box = slide.shapes.add_textbox(Inches(x + 0.28), Inches(top), Inches(w - 0.5),
                                   Inches(h - (top - y) - 0.15))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.3
        run = p.add_run()
        run.text = line
        color = GREEN if line.startswith("$") else TEXT
        set_font(run, size, color, font=MONO)


# ── 1. Титульный слайд ─────────────────────────────────────────────────────
s = new_slide()
shape(s, M, 0.55, 0.42, 0.42, fill=ACCENT, radius=0.22)
text(s, M, 0.6, 0.42, 0.32, "✓", size=12, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
text(s, M + 0.56, 0.58, 4.0, 0.35, "TaskFlow", size=14, bold=True)
text(s, M, 0.56, CW, 0.3, "УЧЕБНЫЙ ПРОЕКТ  ·  DJANGO  ·  2026",
     size=9.5, color=MUTED_2, bold=True, align=PP_ALIGN.RIGHT)

text(s, M, 1.75, 6.4, 0.4, "МЕНЕДЖЕР ЗАДАЧ", size=12, color=ACCENT, bold=True)
text(s, M, 2.12, 6.5, 1.65,
     "Порядок в задачах,\nпроектах и дедлайнах", size=40, color=TEXT, bold=True,
     spacing=1.02)
text(s, M, 3.95, 5.9, 1.0,
     "Веб-приложение на Django: проекты, задачи, приоритеты, дедлайны, "
     "статистика и авторизация — с запуском в Docker.",
     size=15.5, color=MUTED, spacing=1.35)

for i, (label, tone) in enumerate(
    [("Python 3.13", BLUE), ("Django 5.2", GREEN), ("PostgreSQL 16", ACCENT), ("Docker", VIOLET)]
):
    x = M + i * 1.55
    shape(s, x, 5.28, 1.4, 0.4, fill="1A2439", line=BORDER, radius=0.25)
    text(s, x, 5.35, 1.4, 0.25, label, size=9.5, color=tone, bold=True,
         align=PP_ALIGN.CENTER)

text(s, M, 6.55, 6.0, 0.3, "Срок сдачи: 09.12.2026", size=10.5, color=MUTED_2)

pic = picture(s, "dashboard.jpg", 7.15, 1.55, 5.85)
pic.rotation = -1.5
shape(s, 7.0, 5.95, 5.85, 0.012, fill=BORDER, kind=MSO_SHAPE.RECTANGLE)
text(s, 7.15, 6.05, 5.7, 0.3, "Интерфейс TaskFlow · дашборд", size=9.5,
     color=MUTED_2, align=PP_ALIGN.RIGHT)


# ── 2. Проблема ────────────────────────────────────────────────────────────
s = new_slide(2, "Проблема", "Задачи теряются между заметками и чатами")
text(s, M, 1.72, CW, 0.55,
     "Когда дел много, они живут в разных местах — и контроль исчезает.",
     size=15.5, color=MUTED)

items = [
    ("01", "Разрозненные списки", "Задачи записаны в блокноте, мессенджере и «на потом» — единой картины нет.", BLUE),
    ("02", "Дедлайны забываются", "Без напоминаний и подсветки сроки проходят незаметно, а просрочки накапливаются.", RED),
    ("03", "Нет приоритетов", "Сложно понять, за что взяться первым: срочное и важное смешиваются.", AMBER),
]
for i, (num, title, body, tone) in enumerate(items):
    x = M + i * 3.99
    card(s, x, 2.5, 3.75, 3.0)
    shape(s, x + 0.28, 2.78, 0.55, 0.55, fill="1E2940", radius=0.16)
    text(s, x + 0.28, 2.85, 0.55, 0.4, num, size=14, color=tone, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, x + 0.28, 3.55, 3.15, 0.45, title, size=16, bold=True)
    text(s, x + 0.28, 4.12, 3.15, 1.15, body, size=12.5, color=MUTED, spacing=1.3)

shape(s, M, 5.85, CW, 0.85, fill="131D30", line="2A3A5A", radius=0.08)
shape(s, M, 5.85, 0.06, 0.85, fill=ACCENT, kind=MSO_SHAPE.RECTANGLE)
text(s, M + 0.3, 6.05, CW - 0.5, 0.45,
     "Итог: нужен один инструмент, который хранит задачи, показывает сроки и считает прогресс.",
     size=13.5, color=TEXT, bold=True)
footer(s, 2)


# ── 3. Решение ─────────────────────────────────────────────────────────────
s = new_slide(3, "Решение", "TaskFlow — единое пространство для дел")
text(s, M, 1.7, 5.9, 0.8,
     "Веб-приложение, в котором проекты, задачи, приоритеты и дедлайны "
     "собраны в одном интерфейсе.", size=14.5, color=MUTED, spacing=1.3)

rich(s, M, 2.65, 5.9, 3.3, [
    "Проекты с цветными метками, архивом и прогрессом",
    "Задачи со статусами, четырьмя приоритетами и дедлайном",
    "Дашборд: просрочки, ближайшие сроки, статистика за неделю",
    "Поиск и фильтры по проекту, статусу, приоритету и тексту",
    "Личный кабинет: пользователь видит только свои данные",
], size=13.5, gap=12)

shape(s, M, 5.9, 5.9, 0.55, fill="13251F", line="255142", radius=0.12)
text(s, M + 0.22, 6.0, 5.5, 0.35,
     "Регистрация → проект → задача → контроль дедлайна", size=12, color=GREEN, bold=True)

picture(s, "landing.jpg", 7.35, 1.7, 5.3)
text(s, 7.35, 5.65, 5.3, 0.3, "Публичная страница приложения", size=9.5,
     color=MUTED_2, align=PP_ALIGN.RIGHT)
footer(s, 3)


# ── 4. ТЗ ──────────────────────────────────────────────────────────────────
s = new_slide(4, "Техническое задание", "Что требовалось — и как это выполнено")

rows = [
    ("Требование ТЗ", "Реализация в TaskFlow"),
    ("Python + Django или Flask", "Django 5.2 LTS: ORM, миграции, встроенная авторизация, admin"),
    ("PostgreSQL или SQLite", "PostgreSQL 16 в Docker; SQLite — для локального запуска и тестов"),
    ("Обязательный запуск через Docker", "Dockerfile + compose.yaml: web и db, healthcheck, volume, миграции при старте"),
    ("БД, авторизация, бизнес-логика", "Проекты и задачи, регистрация/вход, дедлайны, прогресс, права доступа"),
    ("Тесты, README, Git", "52 автотеста, README с инструкцией, осмысленные коммиты"),
    ("Срок сдачи — 09.12.2026", "Проект готов к защите 08.12.2026"),
]
table_shape = s.shapes.add_table(len(rows), 2, Inches(M), Inches(1.6),
                                 Inches(CW), Inches(4.9))
table = table_shape.table
table.columns[0].width = Inches(4.1)
table.columns[1].width = Inches(7.73)
table.first_row = True
table.horz_banding = False

# Убираем встроенный стиль таблицы, чтобы не было светлых границ
tbl = table._tbl
tblPr = tbl.tblPr
for el in tblPr.findall(qn("a:tableStyleId")):
    tblPr.remove(el)

for r, (left, right) in enumerate(rows):
    table.rows[r].height = Inches(0.66 if r else 0.55)
    for c, value in enumerate((left, right)):
        cell = table.cell(r, c)
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = rgb("202C48")
        else:
            cell.fill.fore_color.rgb = rgb(PANEL if r % 2 else "111A2B")
        cell.margin_left = Inches(0.18)
        cell.margin_right = Inches(0.15)
        cell.margin_top = Inches(0.06)
        cell.margin_bottom = Inches(0.06)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = value
        if r == 0:
            set_font(run, 12, MUTED, bold=True)
        else:
            set_font(run, 11.5, TEXT if c == 1 else MUTED, bold=(c == 0))
footer(s, 4)


# ── 5. Стек ────────────────────────────────────────────────────────────────
s = new_slide(5, "Стек", "Технологии и библиотеки")
text(s, M, 1.62, CW, 0.4,
     "Минимум зависимостей: всё необходимое есть в Django и Docker-экосистеме.",
     size=13.5, color=MUTED)

stack = [
    ("Python 3.13", "язык проекта", BLUE),
    ("Django 5.2 LTS", "ORM · auth · forms · admin", GREEN),
    ("PostgreSQL 16", "БД в Docker · SQLite для dev", ACCENT),
    ("Docker Compose", "web + db · healthcheck · volume", VIOLET),
    ("Gunicorn", "WSGI-сервер в production", AMBER),
    ("WhiteNoise", "раздача статики и сжатие", BLUE),
    ("psycopg 3", "драйвер PostgreSQL", GREEN),
    ("python-dotenv", "конфигурация через .env", ACCENT),
    ("Django TestCase", "52 автотеста", VIOLET),
    ("Django Templates", "HTML + собственный CSS", AMBER),
    ("Dockerfile", "non-root пользователь", BLUE),
    ("Git", "осмысленная история коммитов", GREEN),
]
for i, (title, sub, tone) in enumerate(stack):
    col, row = i % 4, i // 4
    x = M + col * 2.96
    y = 2.25 + row * 1.45
    card(s, x, y, 2.78, 1.25)
    shape(s, x, y, 0.05, 1.25, fill=tone, kind=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.2, y + 0.22, 2.45, 0.35, title, size=12.5, bold=True)
    text(s, x + 0.2, y + 0.66, 2.45, 0.45, sub, size=9.5, color=MUTED, spacing=1.2)

text(s, M, 6.65, CW, 0.3,
     "Тестирование встроенным раннером Django: python manage.py test",
     size=10.5, color=MUTED_2)
footer(s, 5)


# ── 6. Структура проекта ───────────────────────────────────────────────────
s = new_slide(6, "Структура", "Как устроен проект")

tree_lines = [
    "TaskFlow/",
    "├─ config/            настройки, urls, ошибки",
    "├─ accounts/          вход, регистрация, профиль",
    "├─ tasks/",
    "│  ├─ models.py       Project, Task",
    "│  ├─ views.py        дашборд, CRUD, фильтры",
    "│  ├─ forms.py        валидация ввода",
    "│  ├─ tests.py        52 автотеста",
    "│  ├─ migrations/     история схемы БД",
    "│  └─ management/     seed_demo",
    "├─ templates/         base + partials + ошибки",
    "├─ static/            style.css, app.js",
    "├─ Dockerfile",
    "├─ compose.yaml",
    "└─ README.md",
]
code_panel(s, M, 1.62, 6.45, 5.1, tree_lines, size=10.5, title="Дерево проекта")

arch = [
    ("Браузер", "HTML, CSS, формы", BLUE),
    ("Gunicorn :8000", "WSGI + WhiteNoise", AMBER),
    ("Django", "accounts · tasks · admin", GREEN),
    ("ORM и миграции", "QuerySet · constraints", ACCENT),
    ("PostgreSQL 16", "данные в volume pgdata", VIOLET),
]
ax, aw = 8.0, 4.55
for i, (title, sub, tone) in enumerate(arch):
    y = 1.62 + i * 1.0
    card(s, ax, y, aw, 0.78, fill=PANEL_2)
    shape(s, ax, y, 0.05, 0.78, fill=tone, kind=MSO_SHAPE.RECTANGLE)
    text(s, ax + 0.2, y + 0.12, aw - 0.35, 0.3, title, size=12.5, bold=True)
    text(s, ax + 0.2, y + 0.43, aw - 0.35, 0.25, sub, size=9.5, color=MUTED)
    if i < len(arch) - 1:
        arrow = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(ax + aw / 2 - 0.06),
                                   Inches(y + 0.8), Inches(0.12), Inches(0.18))
        arrow.fill.solid()
        arrow.fill.fore_color.rgb = rgb(BORDER)
        arrow.line.fill.background()

text(s, 8.0, 6.7, 4.55, 0.3, "Запрос → WSGI → Django → ORM → PostgreSQL",
     size=9.5, color=MUTED_2, align=PP_ALIGN.CENTER)
footer(s, 6)


# ── 7. Модель данных ───────────────────────────────────────────────────────
s = new_slide(7, "Данные", "Модель данных и ограничения")

card(s, M, 1.65, 5.35, 3.15)
text(s, M + 0.28, 1.83, 4.7, 0.35, "Project", size=19, bold=True)
text(s, M + 0.28, 2.2, 4.7, 0.25, "projects_project", size=9.5, color=ACCENT, font=MONO)
text(s, M + 0.28, 2.58, 4.8, 2.0,
     "owner        → FK User (CASCADE)\n"
     "name         → CharField(120)\n"
     "description  → TextField (blank)\n"
     "color        → HEX-валидатор\n"
     "is_archived  → BooleanField\n"
     "created_at   → auto_now_add",
     size=11.5, color=MUTED, font=MONO, spacing=1.35)

card(s, 7.05, 1.65, 5.55, 3.7)
text(s, 7.33, 1.83, 4.9, 0.35, "Task", size=19, bold=True)
text(s, 7.33, 2.2, 4.9, 0.25, "tasks_task", size=9.5, color=GREEN, font=MONO)
text(s, 7.33, 2.58, 5.0, 2.55,
     "project      → FK Project (CASCADE)\n"
     "title        → CharField(200)\n"
     "status       → todo / in_progress / done\n"
     "priority     → low / medium / high / critical\n"
     "due_date     → DateTimeField (nullable)\n"
     "completed_at → заполняется автоматически\n"
     "created_at / updated_at",
     size=11, color=MUTED, font=MONO, spacing=1.32)

arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(6.25), Inches(3.05),
                           Inches(0.62), Inches(0.34))
arrow.fill.solid()
arrow.fill.fore_color.rgb = rgb(ACCENT)
arrow.line.fill.background()
text(s, 6.12, 2.68, 0.9, 0.28, "1 : N", size=10, color=ACCENT, bold=True,
     align=PP_ALIGN.CENTER)

callouts = [
    ("Прогресс", "done / total × 100\n0 при отсутствии задач", GREEN),
    ("Просрочка", "due_date < now()\nи статус ≠ done", RED),
    ("Ограничения", "UNIQUE(owner, name)\nиндексы по статусу и дате", AMBER),
]
for i, (title, body, tone) in enumerate(callouts):
    x = M + i * 3.99
    card(s, x, 5.65, 3.75, 1.0)
    shape(s, x, 5.65, 0.05, 1.0, fill=tone, kind=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.2, 5.77, 3.45, 0.28, title, size=11.5, bold=True)
    text(s, x + 0.2, 6.08, 3.45, 0.5, body, size=9.5, color=MUTED, spacing=1.25)
footer(s, 7)


# ── 8. Функциональность ────────────────────────────────────────────────────
s = new_slide(8, "Функциональность", "Что умеет приложение")

features = [
    ("01", "Аккаунты", "Регистрация, вход, выход, смена пароля, профиль со статистикой.", BLUE),
    ("02", "Проекты", "CRUD, цветовая метка, архив, прогресс и счётчики задач.", GREEN),
    ("03", "Задачи", "CRUD, три статуса, четыре приоритета, дедлайн и описание.", ACCENT),
    ("04", "Дашборд", "Просрочки, дедлайны на неделе, выполнено за 7 дней, общий прогресс.", AMBER),
    ("05", "Фильтры и поиск", "По тексту, проекту, статусу, приоритету и просрочке; пагинация.", VIOLET),
    ("06", "Валидация и ошибки", "Проверка форм, запрет дедлайна в прошлом, страницы 403/404/500.", RED),
]
for i, (num, title, body, tone) in enumerate(features):
    col, row = i % 3, i // 3
    x = M + col * 3.99
    y = 1.7 + row * 2.25
    numbered_card(s, x, y, 3.75, 2.0, num, title, body, tone)

shape(s, M, 6.3, CW, 0.5, fill="131D30", line="2A3A5A", radius=0.1)
text(s, M + 0.25, 6.4, CW - 0.5, 0.3,
     "CRUD + авторизация + бизнес-логика + статистика — без единой внешней JS-библиотеки.",
     size=11.5, color=MUTED)
footer(s, 8)


# ── 9. Бизнес-логика ───────────────────────────────────────────────────────
s = new_slide(9, "Особенности", "Бизнес-логика, которую видно в интерфейсе")

logic = [
    ("Просрочка", "due_date < now()  и  status ≠ done",
     "Просроченные задачи получают красную метку и отдельный список на дашборде.", RED),
    ("Прогресс проекта", "done / total × 100",
     "Считается по всем задачам проекта; при отсутствии задач возвращается 0.", GREEN),
    ("Время выполнения", "status → done",
     "completed_at заполняется автоматически, при возврате в работу — очищается.", AMBER),
    ("Доступ к данным", "queryset.filter(owner=request.user)",
     "Чужие проекты и задачи недоступны: возвращается 404, а не пустая страница.", ACCENT),
]
for i, (title, formula, body, tone) in enumerate(logic):
    col, row = i % 2, i // 2
    x = M + col * 5.92
    y = 1.65 + row * 1.95
    card(s, x, y, 5.7, 1.75)
    shape(s, x, y, 0.05, 1.75, fill=tone, kind=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.25, y + 0.16, 5.1, 0.3, title, size=14, bold=True)
    text(s, x + 0.25, y + 0.53, 5.2, 0.28, formula, size=9.5, color=tone, font=MONO)
    text(s, x + 0.25, y + 0.9, 5.2, 0.7, body, size=10.5, color=MUTED, spacing=1.25)

shape(s, M, 5.7, CW, 0.95, fill="131D30", line="2A3A5A", radius=0.08)
text(s, M + 0.28, 5.84, 8.6, 0.3,
     "Приоритеты: critical → high → medium → low, затем ближайший дедлайн.",
     size=11.5, color=TEXT, bold=True)
text(s, M + 0.28, 6.2, 8.6, 0.3,
     "Вся логика покрыта автотестами на моделях, формах и представлениях.",
     size=10.5, color=MUTED)
shape(s, 10.7, 5.9, 1.85, 0.55, fill="13251F", line="255142", radius=0.2)
text(s, 10.7, 6.04, 1.85, 0.28, "52 теста · OK", size=10.5, color=GREEN,
     bold=True, align=PP_ALIGN.CENTER)
footer(s, 9)


# ── 10. Скриншоты ──────────────────────────────────────────────────────────
s = new_slide(10, "Интерфейс", "Дашборд и страница проекта")
picture(s, "dashboard.jpg", M, 1.62, 7.05)
text(s, M, 6.62, 7.05, 0.3,
     "Дашборд: счётчики, просрочки, ближайшие дедлайны и прогресс",
     size=9.5, color=MUTED_2)

picture(s, "project.jpg", 8.3, 1.62, 4.25)
text(s, 8.3, 4.75, 4.3, 0.3, "Проект: задачи, фильтры, прогресс", size=9.5, color=MUTED_2)

rich(s, 8.3, 5.2, 4.3, 1.5, [
    "Тёмная тема и адаптивная вёрстка",
    "Пустые состояния с подсказками",
    "Понятные статусы и приоритеты",
], size=10.5, gap=5)
footer(s, 10)


# ── 11. Процесс разработки ─────────────────────────────────────────────────
s = new_slide(11, "Процесс", "Как шла разработка")

steps = [
    ("Анализ ТЗ", "требования и критерии"),
    ("Модели", "Project, Task, миграции"),
    ("Логика", "QuerySet, свойства, формы"),
    ("Интерфейс", "шаблоны, partials, CSS"),
    ("Docker", "PostgreSQL, Gunicorn"),
    ("Тесты и docs", "52 теста, README"),
]
line_y = 3.35
shape(s, M + 0.2, line_y + 0.2, CW - 0.9, 0.03, fill=BORDER, kind=MSO_SHAPE.RECTANGLE)
for i, (title, desc) in enumerate(steps):
    cx = M + 0.6 + i * 2.0
    circle = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx), Inches(line_y),
                                Inches(0.44), Inches(0.44))
    circle.fill.solid()
    circle.fill.fore_color.rgb = rgb(ACCENT if i < 5 else GREEN)
    circle.line.color.rgb = rgb(BG)
    circle.line.width = Pt(2)
    text(s, cx, line_y + 0.11, 0.44, 0.25, str(i + 1), size=10, color=WHITE,
         bold=True, align=PP_ALIGN.CENTER)
    text(s, cx - 0.78, 2.25, 2.0, 0.65, title, size=12.5, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, cx - 0.78, 3.95, 2.0, 1.0, desc, size=9.5, color=MUTED,
         align=PP_ALIGN.CENTER, spacing=1.2)

card(s, M, 5.45, CW, 1.15, fill=PANEL_2)
text(s, M + 0.3, 5.62, 5.9, 0.3, "Git: осмысленные коммиты по этапам",
     size=12.5, bold=True)
text(s, M + 0.3, 5.98, 6.2, 0.45,
     "init → models → views/forms → templates → docker → tests → docs",
     size=10, color=MUTED, font=MONO)
text(s, 7.2, 5.62, 5.0, 0.8,
     "Итеративная разработка: после каждого этапа — запуск, проверка и коммит.",
     size=10.5, color=MUTED, spacing=1.3)
footer(s, 11)


# ── 12. Тесты ──────────────────────────────────────────────────────────────
s = new_slide(12, "Качество", "Автотесты и обработка ошибок")

text(s, M, 1.55, 3.0, 1.8, "52", size=104, color=ACCENT, bold=True, spacing=0.9)
text(s, M + 0.05, 3.05, 3.0, 0.4, "автотеста", size=16, color=TEXT, bold=True)
text(s, M + 0.05, 3.45, 2.9, 0.6, "0 падений · 1 команда", size=10.5, color=MUTED)
shape(s, M, 4.15, 2.6, 0.55, fill="13251F", line="255142", radius=0.2)
text(s, M, 4.28, 2.6, 0.28, "OK · все тесты зелёные", size=10, color=GREEN,
     bold=True, align=PP_ALIGN.CENTER)

groups = [
    ("Модели и бизнес-логика", "16"),
    ("Формы и валидация", "7"),
    ("Представления и права", "25"),
    ("Авторизация и профиль", "4"),
]
for i, (name, count) in enumerate(groups):
    y = 1.7 + i * 0.82
    shape(s, 3.85, y, 8.6, 0.012, fill=BORDER, kind=MSO_SHAPE.RECTANGLE)
    text(s, 3.85, y + 0.18, 7.4, 0.35, name, size=13, color=TEXT)
    text(s, 11.55, y + 0.16, 0.9, 0.35, count, size=13, color=ACCENT, bold=True,
         align=PP_ALIGN.RIGHT)
shape(s, 3.85, 1.7 + 4 * 0.82, 8.6, 0.012, fill=BORDER, kind=MSO_SHAPE.RECTANGLE)

code_panel(s, M, 5.05, 6.3, 1.35, ["$ python manage.py test", "Ran 52 tests ... OK"],
           size=12, title="Запуск тестов")
card(s, 7.35, 5.05, 5.25, 1.35, fill=PANEL_2)
text(s, 7.6, 5.2, 4.8, 0.3, "Проверяется", size=10, color=MUTED_2, bold=True)
text(s, 7.6, 5.5, 4.8, 0.8,
     "просрочка · прогресс · completed_at · права доступа · фильтры · валидация",
     size=10.5, color=MUTED, spacing=1.3)
footer(s, 12)


# ── 13. Запуск и демо ──────────────────────────────────────────────────────
s = new_slide(13, "Демонстрация", "Запуск в Docker за одну команду")

code_panel(s, M, 1.65, 6.5, 4.35, [
    "$ cp .env.example .env",
    "",
    "# секрет и пароль БД — в .env",
    "$ python -c \"import secrets; print(secrets.token_urlsafe(50))\"",
    "",
    "$ docker compose up --build",
    "",
    "# демо-данные (необязательно)",
    "$ docker compose exec web python manage.py seed_demo",
    "",
    "# остановить стек",
    "$ docker compose down",
], size=10.5, title="Терминал")

info_cards = [
    ("Приложение", "http://localhost:8000", ACCENT),
    ("Демо-доступ", "demo / demo12345", GREEN),
    ("Админка", "http://localhost:8000/admin/", AMBER),
]
for i, (title, value, tone) in enumerate(info_cards):
    y = 1.65 + i * 1.45
    card(s, 7.65, y, 4.95, 1.2)
    shape(s, 7.65, y, 0.05, 1.2, fill=tone, kind=MSO_SHAPE.RECTANGLE)
    text(s, 7.9, y + 0.18, 4.4, 0.28, title.upper(), size=9.5, color=MUTED_2, bold=True)
    text(s, 7.9, y + 0.52, 4.4, 0.4, value, size=13, color=TEXT, bold=True, font=MONO)

text(s, M, 6.25, CW, 0.55,
     "Миграции применяются автоматически при старте контейнера; PostgreSQL хранит данные в volume pgdata.",
     size=10.5, color=MUTED)
footer(s, 13)


# ── 14. Вывод ──────────────────────────────────────────────────────────────
s = new_slide(14, "Заключение", "Что получилось")

card(s, M, 1.65, 5.85, 3.9)
text(s, M + 0.3, 1.85, 5.2, 0.35, "Результат", size=14, bold=True)
rich(s, M + 0.3, 2.35, 5.25, 3.0, [
    "Работающее веб-приложение с авторизацией и PostgreSQL",
    "Полный CRUD проектов и задач с бизнес-логикой",
    "Дашборд со статистикой и контролем дедлайнов",
    "52 автотеста и понятные страницы ошибок",
    "Запуск через docker compose up",
], size=11.5, gap=9)

card(s, 6.9, 1.65, 5.7, 3.9)
text(s, 7.2, 1.85, 5.0, 0.35, "Чему научился", size=14, bold=True)
rich(s, 7.2, 2.35, 5.1, 3.0, [
    "Проектировать модели и миграции Django",
    "Разделять бизнес-логику и представления",
    "Писать тесты на права доступа и валидацию",
    "Собирать production-образ и compose-стек",
], size=11.5, gap=11, bullet_color=GREEN)

shape(s, M, 5.85, CW, 0.95, fill="131D30", line="2A3A5A", radius=0.08)
shape(s, M, 5.85, 0.06, 0.95, fill=ACCENT, kind=MSO_SHAPE.RECTANGLE)
text(s, M + 0.3, 6.02, 8.2, 0.3, "Планы развития", size=11, color=ACCENT, bold=True)
text(s, M + 0.3, 6.32, 11.0, 0.35,
     "REST API на DRF · напоминания о дедлайнах · командная работа · загрузка файлов",
     size=11, color=MUTED)
footer(s, 14)


# ── 15. Финал ──────────────────────────────────────────────────────────────
s = new_slide()
shape(s, 0, 0, W, H, fill=BG, kind=MSO_SHAPE.RECTANGLE)
shape(s, 4.4, -2.6, 8.5, 8.5, fill="101A2C", kind=MSO_SHAPE.OVAL)
shape(s, -2.0, 4.8, 5.5, 5.5, fill="0E1625", kind=MSO_SHAPE.OVAL)

text(s, M, 1.6, CW, 0.35, "TASKFLOW · УЧЕБНЫЙ ПРОЕКТ", size=11, color=ACCENT,
     bold=True, align=PP_ALIGN.CENTER)
text(s, M, 2.15, CW, 1.1, "Спасибо за внимание", size=46, color=TEXT, bold=True,
     align=PP_ALIGN.CENTER)
text(s, M, 3.45, CW, 0.55, "Вопросы?", size=24, color=VIOLET, bold=True,
     align=PP_ALIGN.CENTER)
text(s, M, 4.35, CW, 0.6,
     "Django 5.2 · PostgreSQL 16 · Docker Compose · 52 автотеста",
     size=13, color=MUTED, align=PP_ALIGN.CENTER)

shape(s, W / 2 - 0.21, 5.35, 0.42, 0.42, fill=ACCENT, radius=0.22)
text(s, W / 2 - 0.21, 5.4, 0.42, 0.32, "✓", size=12, color=WHITE, bold=True,
     align=PP_ALIGN.CENTER)
text(s, M, 6.1, CW, 0.3, "TaskFlow · менеджер задач с проектами и дедлайнами",
     size=10, color=MUTED_2, align=PP_ALIGN.CENTER)


prs.core_properties.title = "TaskFlow — менеджер задач на Django"
prs.core_properties.subject = "Учебный проект: веб-приложение на Django или Flask"
prs.core_properties.author = "TaskFlow"
prs.core_properties.comments = "Презентация по структуре из технического задания"
prs.save(BASE / "TaskFlow_presentation.pptx")
print("Готово:", BASE / "TaskFlow_presentation.pptx", "—", len(prs.slides.__iter__.__self__._sldIdLst), "слайдов")
