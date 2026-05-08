import sqlite3
import os
from urllib.parse import parse_qs, urlparse


def handle(request):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")

    # ---------- get filter parameters from URL ----------
    parsed_url = urlparse(request.path)
    params = parse_qs(parsed_url.query)
    
    # Extract filter values
    species_filter = params.get("species", [""])[0]
    age_filter = params.get("age", [""])[0]
    size_filter = params.get("size", [""])[0]
    gender_filter = params.get("gender", [""])[0]
    health_filter = params.get("health", [""])[0]
    
    # ---------- user ----------
    user_id = None
    username = None
    role = None

    if "Cookie" in request.headers:
        cookies = request.headers["Cookie"].split(";")
        for c in cookies:
            if "user_id=" in c:
                user_id = c.strip().split("=")[1]

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    if user_id:
        cursor.execute("""
            SELECT имя, роль
            FROM Пользователь
            WHERE id_пользователя=?
        """, (user_id,))
        row = cursor.fetchone()
        if row:
            username = row[0]
            role = row[1]

    # ---------- get distinct values for filters ----------
    cursor.execute("SELECT DISTINCT вид FROM Питомец WHERE вид IS NOT NULL AND вид != ''")
    species_list = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT DISTINCT размер FROM Питомец WHERE размер IS NOT NULL AND размер != ''")
    size_list = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT DISTINCT пол FROM Питомец WHERE пол IS NOT NULL AND пол != ''")
    gender_list = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT DISTINCT состояние_здоровья FROM Питомец WHERE состояние_здоровья IS NOT NULL AND состояние_здоровья != ''")
    health_list = [row[0] for row in cursor.fetchall()]

    # ---------- build query with filters ----------
    sql = """
        SELECT 
            p.id_питомца,
            p.кличка,
            p.вид,
            p.порода,
            p.возраст,
            p.пол,
            p.размер,
            p.состояние_здоровья,
            p.описание,
            p.идеальный_дом,
            s.название,
            pr.название
        FROM Питомец p
        JOIN Статус_питомца s ON p.id_статуса = s.id_статуса
        JOIN Приют pr ON p.id_приюта = pr.id_приюта
        WHERE 1=1
    """
    
    filter_values = []
    
    if species_filter:
        sql += " AND p.вид = ?"
        filter_values.append(species_filter)
    
    if age_filter:
        if age_filter == "0-1":
            sql += " AND p.возраст <= 1"
        elif age_filter == "2-5":
            sql += " AND p.возраст BETWEEN 2 AND 5"
        elif age_filter == "6-10":
            sql += " AND p.возраст BETWEEN 6 AND 10"
        elif age_filter == "10+":
            sql += " AND p.возраст >= 10"
    
    if size_filter:
        sql += " AND p.размер = ?"
        filter_values.append(size_filter)
    
    if gender_filter:
        sql += " AND p.пол = ?"
        filter_values.append(gender_filter)
    
    if health_filter:
        sql += " AND p.состояние_здоровья = ?"
        filter_values.append(health_filter)
    
    sql += " ORDER BY p.id_питомца DESC"
    
    cursor.execute(sql, filter_values)
    pets = cursor.fetchall()
    conn.close()

    # ---------- build filter options HTML with selected values ----------
    def is_selected(filter_value, current_value):
        return "selected" if filter_value == current_value else ""
    
    # Species options
    species_options = '<option value="">🐾 Все виды</option>'
    for s in species_list:
        species_options += f'<option value="{s}" {is_selected(s, species_filter)}>{s}</option>'
    
    # Age options
    age_options = '''
        <option value="">📅 Любой возраст</option>
        <option value="0-1" {0}>🐾 До 1 года</option>
        <option value="2-5" {1}>🐕 2–5 лет</option>
        <option value="6-10" {2}>🐕‍🦺 6–10 лет</option>
        <option value="10+" {3}>🧓 Старше 10 лет</option>
    '''.format(
        is_selected("0-1", age_filter),
        is_selected("2-5", age_filter),
        is_selected("6-10", age_filter),
        is_selected("10+", age_filter)
    )
    
    # Size options
    size_options = '<option value="">📏 Любой размер</option>'
    for sz in size_list:
        size_icon = "🐭" if sz == "маленький" else "🐕" if sz == "средний" else "🐕‍🦺" if sz == "большой" else ""
        size_options += f'<option value="{sz}" {is_selected(sz, size_filter)}>{size_icon} {sz}</option>'
    
    # Gender options
    gender_options = '<option value="">⚥ Любой пол</option>'
    for g in gender_list:
        gender_icon = "♂" if g == "мужской" else "♀" if g == "женский" else ""
        gender_options += f'<option value="{g}" {is_selected(g, gender_filter)}>{gender_icon} {g}</option>'
    
    # Health options
    health_options = '<option value="">🏥 Любое состояние</option>'
    for h in health_list:
        health_icon = "✅" if h == "здоров" else "⚠️" if h == "требует лечения" else "🩺" if h == "на лечении" else ""
        health_options += f'<option value="{h}" {is_selected(h, health_filter)}>{health_icon} {h}</option>'

    # ---------- cards ----------
    cards = ""

    for pet in pets:
        pet_id, name, vid, poroda, age, pol, size, health, desc, ideal_home, status, shelter = pet
        
        # Handle None values
        poroda = poroda if poroda else "Не указана"
        age = age if age else 0
        pol = pol if pol else "Не указан"
        size = size if size else "Не указан"
        health = health if health else "Не указано"
        desc = desc if desc else "Нет описания"
        ideal_home = ideal_home if ideal_home else "Не указан"

        icon = "🐶" if vid == "Собака" else "🐱"
        
        # Status badge - keep original colors (red for not available, green for available)
        status_class = "status"
        if status == "усыновлен":
            status_class += " status-adopted"

        adopt_button = ""

        if status != "усыновлен":
            if user_id:
                adopt_button = f'<a class="btn-orange" href="/profile?adopt={pet_id}">Усыновить</a>'
            else:
                adopt_button = '<a class="btn-orange" href="/register">Усыновить</a>'

        cards += f"""
        <div class="pet-card">
            <div class="img-wrap">
                <img src="/static/{pet_id}.png" onerror="this.src='/static/default.png'">
            </div>
            <div class="card-content">
                <div class="pet-type">{icon}</div>
                <h3>{name}</h3>
                <p>{vid} · {poroda}</p>
                <p>{age} лет · {pol} · {size}</p>
                <p>{health}</p>
                <p>{desc}</p>
                <p><strong>Идеальный дом:</strong> {ideal_home}</p>
                <p><strong>Приют:</strong> {shelter}</p>
                <span class="{status_class}">{status}</span>
                <div class="card-buttons">
                    <a class="btn-blue" href="/pet?id={pet_id}">Подробнее</a>
                    {adopt_button}
                </div>
            </div>
        </div>
        """

    if not cards:
        cards = "<div class='no-results'><p>😔 По вашему запросу питомцев не найдено</p><p>Попробуйте изменить параметры фильтрации</p></div>"

    # ---------- auth ----------
    if username:
        if role == "владелец":
            profile_link = "/profile"
        elif role == "приют":
            profile_link = "/shelter"
        elif role == "администратор":
            profile_link = "/admin"
        else:
            profile_link = "/profile"

        user_block = f"""
        {username} |
        <a href="{profile_link}">Профиль</a> |
        <a href="/logout">Выход</a>
        """
    else:
        user_block = """
        <a href="/login">Войти</a>
        <a href="/register">Регистрация</a>
        """

    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Каталог | FurEver</title>

<style>

* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}}

body {{
    margin:0;
    font-family:'Segoe UI', Arial;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    min-height:100vh;
    color:#333;
}}

header {{
    display:flex;
    justify-content:space-between;
    align-items:center;
    padding:25px 60px;
    background: rgba(255,255,255,0.15);
    backdrop-filter: blur(12px);
    color:white;
    position: sticky;
    top: 0;
    z-index: 100;
}}

.logo {{
    font-size:36px;
    font-weight:800;
}}

nav {{
    display:flex;
    gap:25px;
}}

nav a {{
    text-decoration:none;
    color:white;
    font-weight:600;
    transition:0.3s;
}}

nav a:hover {{
    opacity:0.8;
}}

.section {{
    padding: 40px 60px;
}}

/* Filter Panel Styles */
.filter-panel {{
    background: white;
    border-radius: 20px;
    padding: 25px 30px;
    margin-bottom: 40px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.15);
}}

.filter-title {{
    font-size: 22px;
    font-weight: 700;
    margin-bottom: 20px;
    color: #333;
    display: flex;
    align-items: center;
    gap: 10px;
}}

.filter-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 20px;
    margin-bottom: 20px;
}}

.filter-group {{
    display: flex;
    flex-direction: column;
    gap: 8px;
}}

.filter-group label {{
    font-weight: 600;
    color: #555;
    font-size: 14px;
}}

.filter-group select {{
    padding: 10px 15px;
    border: 2px solid #e0e0e0;
    border-radius: 12px;
    font-size: 14px;
    font-family: inherit;
    background: white;
    cursor: pointer;
    transition: 0.3s;
}}

.filter-group select:hover {{
    border-color: #4facfe;
}}

.filter-group select:focus {{
    outline: none;
    border-color: #4facfe;
    box-shadow: 0 0 0 3px rgba(79,172,254,0.1);
}}

.filter-actions {{
    display: flex;
    gap: 15px;
    margin-top: 10px;
}}

.btn-filter {{
    background: #4facfe;
    color: white;
    border: none;
    padding: 12px 30px;
    border-radius: 12px;
    font-size: 16px;
    font-weight: 600;
    cursor: pointer;
    transition: 0.3s;
    font-family: inherit;
}}

.btn-filter:hover {{
    background: #3a8fd6;
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(79,172,254,0.4);
}}

.btn-reset {{
    background: #f0f0f0;
    color: #666;
    border: none;
    padding: 12px 30px;
    border-radius: 12px;
    font-size: 16px;
    font-weight: 600;
    cursor: pointer;
    transition: 0.3s;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    gap: 8px;
}}

.btn-reset:hover {{
    background: #e0e0e0;
    transform: translateY(-2px);
}}

/* Results count */
.results-count {{
    color: white;
    margin-bottom: 25px;
    font-size: 16px;
    font-weight: 500;
}}

/* Catalog Grid */
.catalog-grid {{
    display:grid;
    grid-template-columns:repeat(auto-fill,minmax(320px,1fr));
    gap:35px;
}}

.pet-card {{
    background:white;
    border-radius:25px;
    box-shadow:0 15px 35px rgba(0,0,0,0.2);
    overflow:hidden;
    transition:0.3s;
}}

.pet-card:hover {{
    transform:translateY(-5px);
}}

.img-wrap {{
    height:300px;
    display:flex;
    align-items:center;
    justify-content:center;
    background:#f8f9fa;
}}

.img-wrap img {{
    max-width:100%;
    max-height:100%;
}}

.card-content {{
    padding:20px;
}}

.pet-type {{
    display: inline-block;
    background: #f0f0f0;
    padding: 5px 12px;
    border-radius: 20px;
    font-size: 14px;
    margin-bottom: 12px;
}}

.card-content h3 {{
    font-size: 22px;
    margin-bottom: 10px;
}}

.card-content p {{
    color: #666;
    font-size: 14px;
    margin-bottom: 6px;
}}

.status {{
    background:#e74c3c;
    color:white;
    padding:6px 12px;
    border-radius:12px;
    display:inline-block;
    margin-top:10px;
}}

.status-adopted {{
    background:#95a5a6;
}}

.card-buttons {{
    margin-top:15px;
    display:flex;
    gap:10px;
}}

.btn-blue {{
    background:#4facfe;
    color:white;
    padding:8px 14px;
    border-radius:20px;
    text-decoration:none;
}}

.btn-orange {{
    background:#ff9a44;
    color:white;
    padding:8px 14px;
    border-radius:20px;
    text-decoration:none;
}}

.btn-blue:hover, .btn-orange:hover {{
    opacity:0.85;
    transform:translateY(-2px);
}}

.no-results {{
    background: white;
    border-radius: 20px;
    padding: 60px;
    text-align: center;
    grid-column: 1 / -1;
}}

.no-results p {{
    font-size: 18px;
    color: #666;
    margin: 10px 0;
}}

footer {{
    text-align:center;
    padding:40px;
    color:white;
}}

h2 {{
    color:white;
    margin-bottom: 20px;
}}

@media (max-width: 768px) {{
    .section {{
        padding: 20px;
    }}
    .filter-grid {{
        grid-template-columns: 1fr;
    }}
    header {{
        flex-direction: column;
        gap: 15px;
        padding: 15px 20px;
    }}
    nav {{
        flex-wrap: wrap;
        justify-content: center;
    }}
}}

</style>
</head>

<body>

<header>
    <div class="logo">🐾 FurEver</div>
    <nav>
        <a href="/">Главная</a>
        <a href="/catalog">Каталог</a>
        <a href="/#about">О нас</a>
        <a href="/#team">Команда</a>
        <a href="/#reviews">Отзывы</a>
        <a href="/#contact">Контакты</a>
    </nav>
    <div>
        {user_block}
    </div>
</header>

<div class="section">

    <h2>🐾 Каталог питомцев</h2>
    
    <!-- Filter Panel -->
    <div class="filter-panel">
        <div class="filter-title">
            🔍 Поиск по параметрам
        </div>
        
        <form method="GET" action="/catalog" id="filterForm">
            <div class="filter-grid">
                <div class="filter-group">
                    <label>🐕 Вид животного</label>
                    <select name="species" onchange="this.form.submit()">
                        {species_options}
                    </select>
                </div>
                
                <div class="filter-group">
                    <label>📅 Возраст</label>
                    <select name="age" onchange="this.form.submit()">
                        {age_options}
                    </select>
                </div>
                
                <div class="filter-group">
                    <label>📏 Размер</label>
                    <select name="size" onchange="this.form.submit()">
                        {size_options}
                    </select>
                </div>
                
                <div class="filter-group">
                    <label>⚥ Пол</label>
                    <select name="gender" onchange="this.form.submit()">
                        {gender_options}
                    </select>
                </div>
                
                <div class="filter-group">
                    <label>🏥 Состояние здоровья</label>
                    <select name="health" onchange="this.form.submit()">
                        {health_options}
                    </select>
                </div>
            </div>
            
            <div class="filter-actions">
                <button type="submit" class="btn-filter">🔍 Применить фильтры</button>
                <a href="/catalog" class="btn-reset">🗑️ Сбросить фильтры</a>
            </div>
        </form>
    </div>
    
    <div class="results-count">
        📊 Найдено питомцев: {len(pets)}
    </div>
    
    <div class="catalog-grid">
        {cards}
    </div>

</div>

<footer>
    💙 FurEver — дарим дом тем, кто ждет 🧡
</footer>

<script>
    // Auto-submit form when any select changes
    document.querySelectorAll('.filter-group select').forEach(select => {{
        select.addEventListener('change', function() {{
            document.getElementById('filterForm').submit();
        }});
    }});
</script>

</body>
</html>
"""