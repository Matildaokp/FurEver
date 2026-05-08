import sqlite3
import os
import urllib.parse


def handle(request):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")

    parsed = urllib.parse.urlparse(request.path)
    params = urllib.parse.parse_qs(parsed.query)
    adopt_id = params.get("adopt", [None])[0]

    # ---- авторизация ----
    user_id = None
    if "Cookie" in request.headers:
        cookies = request.headers["Cookie"].split(";")
        for c in cookies:
            if "user_id=" in c:
                user_id = c.strip().split("=")[1]

    if not user_id:
        return """
        <!DOCTYPE html>
        <html lang="ru">
        <head><meta charset="UTF-8"><title>Ошибка</title>
        <style>
            body { margin:0; font-family:'Segoe UI', Arial; background: linear-gradient(135deg, #4facfe, #ff9a44); min-height:100vh; display:flex; justify-content:center; align-items:center; }
            .error-card { background:white; padding:40px; border-radius:25px; text-align:center; }
            .btn { background:#4facfe; color:white; padding:12px 24px; border-radius:25px; text-decoration:none; display:inline-block; margin-top:20px; }
        </style>
        </head>
        <body>
        <div class="error-card">
            <h2>🔒 Необходимо войти</h2>
            <a href="/login" class="btn">Войти</a>
        </div>
        </body></html>
        """

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT имя, email, телефон
        FROM Пользователь
        WHERE id_пользователя=?
    """, (user_id,))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return "<h2>Пользователь не найден</h2>"

    name, email, phone = user
    message = ""

    # ---- сохранение заявки ----
    if adopt_id and "тип_жилья" in params:

        cursor.execute("""
            INSERT INTO Заявка_на_усыновление
            (
                id_питомца,
                id_пользователя,
                тип_жилья,
                форма_владения,
                есть_двор,
                часы_работы,
                время_одиночества,
                опыт_с_животными,
                согласие,
                подтверждение_18,
                город,
                уровень_активности,
                текущие_животные,
                справка_ветеринара,
                бывшие_животные,
                подтверждение_политики,
                соглашение_подписано,
                разрешение_арендодателя
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            adopt_id,
            user_id,
            params.get("тип_жилья", [""])[0],
            params.get("форма_владения", [""])[0],
            params.get("есть_двор", [""])[0],
            params.get("часы_работы", [""])[0],
            params.get("время_одиночества", [""])[0],
            params.get("опыт_с_животными", [""])[0],
            params.get("согласие", [""])[0],
            params.get("подтверждение_18", [""])[0],
            params.get("город", [""])[0],
            params.get("уровень_активности", [""])[0],
            params.get("текущие_животные", [""])[0],
            params.get("справка_ветеринара", [""])[0],
            params.get("бывшие_животные", [""])[0],
            params.get("подтверждение_политики", [""])[0],
            params.get("соглашение_подписано", [""])[0],
            params.get("разрешение_арендодателя", ["0"])[0]
        ))

        conn.commit()
        message = "✅ Заявка успешно отправлена!"
        adopt_id = None

    # ---- список доступных питомцев ----
    cursor.execute("""
        SELECT id_питомца, кличка
        FROM Питомец
        WHERE id_статуса = 1
    """)
    pets = cursor.fetchall()

    pet_options = ""
    for p in pets:
        selected = "selected" if str(p[0]) == str(adopt_id) else ""
        pet_options += f"<option value='{p[0]}' {selected}>{p[1]}</option>"

    # ---- заявки пользователя ----
    cursor.execute("""
        SELECT id_заявки, id_питомца, статус, дата_подачи
        FROM Заявка_на_усыновление
        WHERE id_пользователя=?
        ORDER BY id_заявки DESC
    """, (user_id,))
    apps = cursor.fetchall()
    conn.close()

    rows = ""
    for app in apps:
        # статус с цветом
        status_class = ""
        if app[2] == "одобрено":
            status_class = "status-approved"
        elif app[2] == "отклонено":
            status_class = "status-rejected"
        elif app[2] == "ожидает":
            status_class = "status-pending"
        
        rows += f"""
        <tr>
            <td>#{app[0]}</td>
            <td>🐾 ID {app[1]}</td>
            <td><span class="{status_class}">{app[2]}</span></td>
            <td>{app[3]}</td>
        </tr>
        """

    if not rows:
        rows = "<tr><td colspan='4' style='text-align:center;'>📋 У вас пока нет заявок</td></tr>"

    # Auth block for header
    auth_block = f"""
    <span style="margin-right:15px;">👋 {name}</span>
    <a href="/logout" class="logout-btn">🚪 Выход</a>
    """

    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Профиль | FurEver</title>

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

.logout-btn {{
    background: rgba(255,255,255,0.2);
    color:white;
    padding:8px 18px;
    border-radius:20px;
    text-decoration:none;
    font-weight:600;
    transition:0.3s;
}}

.logout-btn:hover {{
    background: rgba(255,255,255,0.3);
    transform:translateY(-2px);
}}

.section {{
    padding: 40px 60px;
}}

.card {{
    background:white;
    padding:30px;
    border-radius:25px;
    box-shadow:0 15px 35px rgba(0,0,0,0.15);
    margin-bottom:30px;
}}

.card h2 {{
    margin-bottom:20px;
    font-size:24px;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    display: inline-block;
}}

.info-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 20px;
    margin-top: 20px;
}}

.info-item {{
    background: #f8f9fa;
    padding: 15px;
    border-radius: 15px;
}}

.info-item label {{
    font-weight: 600;
    color: #4facfe;
    display: block;
    margin-bottom: 5px;
    font-size: 12px;
    text-transform: uppercase;
}}

.info-item p {{
    font-size: 16px;
    color: #333;
}}

.form-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 20px;
}}

.form-group {{
    display: flex;
    flex-direction: column;
}}

.form-group label {{
    font-weight:600;
    margin-bottom:8px;
    color: #555;
    font-size: 14px;
}}

.form-group input, .form-group select {{
    padding:12px;
    border-radius:12px;
    border:2px solid #e0e0e0;
    font-size:14px;
    transition:0.3s;
    font-family: inherit;
}}

.form-group input:focus, .form-group select:focus {{
    outline: none;
    border-color: #4facfe;
    box-shadow: 0 0 0 3px rgba(79,172,254,0.1);
}}

.btn-submit {{
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    color:white;
    padding:14px 30px;
    border:none;
    border-radius:12px;
    font-size:16px;
    font-weight:600;
    cursor:pointer;
    transition:0.3s;
    margin-top:20px;
    width: 100%;
}}

.btn-submit:hover {{
    transform:translateY(-2px);
    box-shadow:0 5px 15px rgba(79,172,254,0.4);
}}

.message {{
    background: #d4edda;
    color: #155724;
    padding:12px;
    border-radius:12px;
    margin-bottom:20px;
    text-align:center;
}}

/* Table Styles */
.table-wrapper {{
    overflow-x: auto;
}}

table {{
    width:100%;
    border-collapse:collapse;
}}

th, td {{
    padding:12px;
    text-align:left;
    border-bottom:1px solid #eee;
}}

th {{
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    color:white;
    font-weight:600;
}}

tr:hover {{
    background: #f8f9fa;
}}

.status-approved {{
    background:#27ae60;
    color:white;
    padding:4px 12px;
    border-radius:20px;
    font-size:12px;
    display:inline-block;
}}

.status-rejected {{
    background:#e74c3c;
    color:white;
    padding:4px 12px;
    border-radius:20px;
    font-size:12px;
    display:inline-block;
}}

.status-pending {{
    background:#f39c12;
    color:white;
    padding:4px 12px;
    border-radius:20px;
    font-size:12px;
    display:inline-block;
}}

footer {{
    text-align:center;
    padding:30px;
    color:white;
    background: rgba(0,0,0,0.1);
    margin-top:40px;
}}

@media (max-width: 768px) {{
    header {{
        flex-direction: column;
        gap: 15px;
        padding: 15px 20px;
    }}
    nav {{
        flex-wrap: wrap;
        justify-content: center;
    }}
    .section {{
        padding: 20px;
    }}
    .form-grid {{
        grid-template-columns: 1fr;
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
        <a href="/profile">Профиль</a>
        <a href="/#about">О нас</a>
        <a href="/#contact">Контакты</a>
    </nav>
    <div>
        {auth_block}
    </div>
</header>

<div class="section">

    <!-- User Info Card -->
    <div class="card">
        <h2>👤 Мои данные</h2>
        <div class="info-grid">
            <div class="info-item">
                <label>📝 Имя</label>
                <p>{name if name else "Не указано"}</p>
            </div>
            <div class="info-item">
                <label>📧 Email</label>
                <p>{email if email else "Не указан"}</p>
            </div>
            <div class="info-item">
                <label>📞 Телефон</label>
                <p>{phone if phone else "Не указан"}</p>
            </div>
        </div>
    </div>

    <!-- Adoption Application Form -->
    <div class="card">
        <h2>📝 Подать заявку на усыновление</h2>
        
        {f'<div class="message">{message}</div>' if message else ''}

        <form method="GET" action="/profile">
            
            <div class="form-group">
                <label>🐕 Выберите питомца</label>
                <select name="adopt" required>
                    <option value="">-- Выберите питомца --</option>
                    {pet_options}
                </select>
            </div>

            <div class="form-grid">
                <div class="form-group">
                    <label>🏠 Тип жилья</label>
                    <select name="тип_жилья">
                        <option value="квартира">Квартира</option>
                        <option value="частный дом">Частный дом</option>
                        <option value="таунхаус">Таунхаус</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>📄 Форма владения</label>
                    <select name="форма_владения">
                        <option value="собственность">Собственность</option>
                        <option value="аренда">Аренда</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>🌳 Есть ли двор</label>
                    <select name="есть_двор">
                        <option value="да">Да</option>
                        <option value="нет">Нет</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>💼 График работы</label>
                    <select name="часы_работы">
                        <option value="гибкий">Гибкий график</option>
                        <option value="5/2">5/2</option>
                        <option value="сменный">Сменный</option>
                        <option value="вахта">Вахта</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>⏰ Время одиночества питомца</label>
                    <select name="время_одиночества">
                        <option value="до 2 часов">До 2 часов</option>
                        <option value="2-4 часа">2-4 часа</option>
                        <option value="4-8 часов">4-8 часов</option>
                        <option value="более 8 часов">Более 8 часов</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>⚡ Уровень активности</label>
                    <select name="уровень_активности">
                        <option value="низкий">Низкий</option>
                        <option value="средний">Средний</option>
                        <option value="высокий">Высокий</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>🐱 Текущие животные</label>
                    <select name="текущие_животные">
                        <option value="нет">Нет</option>
                        <option value="кошки">Кошки</option>
                        <option value="собаки">Собаки</option>
                        <option value="разные">Разные</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>📜 Бывшие животные</label>
                    <select name="бывшие_животные">
                        <option value="нет">Нет</option>
                        <option value="были">Были</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>🎓 Опыт содержания</label>
                    <select name="опыт_с_животными">
                        <option value="нет">Нет опыта</option>
                        <option value="небольшой">Небольшой</option>
                        <option value="большой">Большой</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>🏙️ Город проживания</label>
                    <input name="город" placeholder="Введите город">
                </div>

                <div class="form-group">
                    <label>📝 Разрешение арендодателя</label>
                    <select name="разрешение_арендодателя">
                        <option value="0">Нет</option>
                        <option value="1">Да</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>🩺 Справка ветеринара</label>
                    <select name="справка_ветеринара">
                        <option value="нет">Нет</option>
                        <option value="есть">Есть</option>
                    </select>
                </div>
            </div>

            <div class="form-grid" style="margin-top:20px;">
                <div class="form-group">
                    <label>✅ Согласие с правилами</label>
                    <select name="согласие">
                        <option value="да">Согласен</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>🔞 Подтверждение 18+</label>
                    <select name="подтверждение_18">
                        <option value="да">Мне есть 18 лет</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>📋 Подтверждение политики</label>
                    <select name="подтверждение_политики">
                        <option value="да">Подтверждаю</option>
                    </select>
                </div>

                <div class="form-group">
                    <label>✍️ Соглашение подписано</label>
                    <select name="соглашение_подписано">
                        <option value="да">Да</option>
                        <option value="нет">Нет</option>
                    </select>
                </div>
            </div>

            <button type="submit" class="btn-submit">🐾 Отправить заявку</button>
        </form>
    </div>

    <!-- User Applications -->
    <div class="card">
        <h2>📋 Мои заявки</h2>
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>ID заявки</th>
                        <th>Питомец</th>
                        <th>Статус</th>
                        <th>Дата подачи</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>
    </div>

</div>

<footer>
    💙 FurEver — дарим дом тем, кто ждет 🧡
</footer>

</body>
</html>
"""