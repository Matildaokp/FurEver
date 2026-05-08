import sqlite3
import os
import urllib.parse


def handle(request, post_data=None):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")

    parsed = urllib.parse.urlparse(request.path)
    path = parsed.path
    params = urllib.parse.parse_qs(parsed.query)

    # ---------- logout ----------
    if path == "/logout":
        request.send_response(302)
        request.send_header("Set-Cookie", "user_id=; Max-Age=0")
        request.send_header("Location", "/")
        request.end_headers()
        return ""
    
    # ---------- contact form submit ----------
    if path == "/contact" and post_data:

        fullname = post_data.get("fullname", [""])[0]
        phone = post_data.get("phone", [""])[0]
        email = post_data.get("email", [""])[0]
        message = post_data.get("message", [""])[0]

        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS Сообщения (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                имя TEXT,
                телефон TEXT,
                email TEXT,
                сообщение TEXT
        )
    """)

        cur.execute("""
        INSERT INTO Сообщения (имя, телефон, email, сообщение)
        VALUES (?, ?, ?, ?)
    """, (fullname, phone, email, message))

        conn.commit()
        conn.close()

        return """
        <h2 style="text-align:center;margin-top:100px;">
        ✅ Сообщение отправлено успешно!<br><br>
        <a href="/">Вернуться на главную</a>
        </h2>
        """

    # ---------- routing ----------
    if path == "/register":
        import register
        return register.handle(request)

    if path == "/login":
        import login
        return login.handle(request)

    if path == "/catalog":
        import catalog
        return catalog.handle(request)

    if path == "/pet":
        import pet
        return pet.handle(request)

    if path == "/profile":
        import profile
        return profile.handle(request)

    if path == "/admin":
        import admin
        return admin.handle(request)

    if path == "/shelter":
        import shelter
        return shelter.handle(request)

    if path not in ["/", "/index"]:
        return "<h2>Страница в разработке</h2>"

    # ---------- user detection ----------
    username = None
    role = None
    user_id = None

    if "Cookie" in request.headers:
        cookies = request.headers["Cookie"].split(";")
        for c in cookies:
            if "user_id=" in c:
                user_id = c.strip().split("=")[1]

    if user_id:
        conn_tmp = sqlite3.connect(db_path)
        cur_tmp = conn_tmp.cursor()

        cur_tmp.execute(
            "SELECT имя, роль FROM Пользователь WHERE id_пользователя=?",
            (user_id,)
        )

        row = cur_tmp.fetchone()
        conn_tmp.close()

        if row:
            username = row[0]
            role = row[1]

    # ---------- auth block ----------
    if username:

        if role == "владелец":
            profile_link = "/profile"
        elif role == "приют":
            profile_link = "/shelter"
        elif role == "администратор":
            profile_link = "/admin"
        else:
            profile_link = "/profile"

        auth_block = f"""
<a href="{profile_link}" style="margin-right:20px;">Профиль</a>
<span style="margin-right:20px;">Здравствуйте, {username}</span>
<a href="/logout">Выход</a>
"""

    else:

        auth_block = """
<a href="/login">Войти</a>
<a href="/register" style="margin-left:20px;">Регистрация</a>
"""

    # ---------- load pets ----------
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            Питомец.id_питомца,
            Питомец.кличка,
            Питомец.возраст,
            Питомец.порода,
            Питомец.размер,
            Приют.адрес,
            Статус_питомца.название,
            Питомец.вид
        FROM Питомец
        JOIN Приют ON Питомец.id_приюта = Приют.id_приюта
        JOIN Статус_питомца ON Питомец.id_статуса = Статус_питомца.id_статуса
        WHERE Статус_питомца.название != 'усыновлен'
        ORDER BY Питомец.id_питомца DESC
    """)

    pets = cursor.fetchall()
    conn.close()

    recent_pets = pets[:3]

    # ---------- card builder ----------
    def build_cards(data):

        cards_html = ""

        for pet in data:

            icon = "🐶" if pet[7] == "Собака" else "🐱"

            cards_html += f"""
<div class="pet-card">

<div class="img-wrap">
<img src="/static/{pet[0]}.png">
</div>

<div class="card-content">

<div class="pet-type">{icon}</div>

<h3>{pet[1]}</h3>

<p>{pet[3]} · {pet[2]} года · {pet[4]}</p>

<p>{pet[5]}</p>

<span class="status">{pet[6]}</span>

<div class="card-buttons">

<a class="btn-main" href="/pet?id={pet[0]}">Просмотреть профиль</a>

<a class="btn-adopt" href="/register?adopt={pet[0]}">Усыновить</a>

</div>

</div>

</div>
"""

        return cards_html

    recent_cards = build_cards(recent_pets)

    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=yes">
<title>FurEver — Найди друга на всю жизнь</title>

<style>

* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}}

body {{
    margin:0;
    font-family:'Segoe UI', 'Poppins', Arial;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    color:#333;
    scroll-behavior: smooth;
}}

header {{
    display:flex;
    justify-content:space-between;
    align-items:center;
    padding:20px 60px;
    background: rgba(255,255,255,0.95);
    backdrop-filter: blur(10px);
    color:#333;
    position: sticky;
    top: 0;
    z-index: 1000;
    box-shadow: 0 4px 20px rgba(0,0,0,0.1);
}}

.logo {{
    font-size:28px;
    font-weight:800;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}}

/* Desktop Navigation */
.desktop-nav {{
    display: flex;
    gap: 30px;
}}

.desktop-nav a {{
    text-decoration:none;
    color:#555;
    font-weight:600;
    transition: 0.3s;
    font-size:14px;
}}

.desktop-nav a:hover {{
    color: #4facfe;
}}

/* Hamburger Menu Button */
.hamburger {{
    display: none;
    flex-direction: column;
    cursor: pointer;
    gap: 5px;
    z-index: 1001;
}}

.hamburger span {{
    width: 25px;
    height: 3px;
    background: #555;
    border-radius: 3px;
    transition: 0.3s;
}}

/* Mobile Navigation */
.mobile-nav {{
    display: none;
    position: fixed;
    top: 0;
    left: -100%;
    width: 80%;
    max-width: 300px;
    height: 100vh;
    background: white;
    box-shadow: 2px 0 20px rgba(0,0,0,0.1);
    z-index: 999;
    flex-direction: column;
    padding: 80px 30px 30px;
    transition: left 0.3s ease;
    gap: 20px;
}}

.mobile-nav.open {{
    left: 0;
}}

.mobile-nav a {{
    text-decoration: none;
    color: #555;
    font-weight: 600;
    font-size: 18px;
    padding: 12px 0;
    border-bottom: 1px solid #eee;
    transition: 0.3s;
}}

.mobile-nav a:hover {{
    color: #4facfe;
    padding-left: 10px;
}}

/* Overlay */
.overlay {{
    display: none;
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0,0,0,0.5);
    z-index: 998;
}}

.overlay.active {{
    display: block;
}}

.social-icons {{
    display:flex;
    gap:12px;
}}

.social-icons a {{
    display:inline-flex;
    align-items:center;
    justify-content:center;
    width:32px;
    height:32px;
    background:#f0f0f0;
    border-radius:50%;
    text-decoration:none;
    color:#666;
    font-size:16px;
    transition: all 0.3s;
}}

.social-icons a:hover {{
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    color:white;
    transform: scale(1.1);
}}

.auth-links a {{
    text-decoration:none;
    color:#555;
    font-weight:600;
    margin-left:20px;
    transition:0.3s;
}}

.auth-links a:hover {{
    color: #4facfe;
}}

/* Hero Section */
.hero {{
    position: relative;
    min-height: 650px;
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    overflow: hidden;
}}

.hero-bg {{
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    z-index: 0;
}}

.hero-overlay {{
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: linear-gradient(135deg, rgba(79,172,254,0.85), rgba(255,154,68,0.85));
    z-index: 1;
}}

.hero-content {{
    position: relative;
    z-index: 2;
    max-width: 800px;
    padding: 60px 20px;
}}

.hero-subtitle {{
    font-size: 18px;
    letter-spacing: 4px;
    text-transform: uppercase;
    color: rgba(255,255,255,0.9);
    margin-bottom: 20px;
    font-weight: 400;
}}

.hero-title {{
    font-size: 64px;
    font-weight: 800;
    color: white;
    margin-bottom: 20px;
    line-height: 1.2;
}}

.hero-title span {{
    background: none;
    color: #ffeaa7;
}}

.hero-description {{
    font-size: 18px;
    color: rgba(255,255,255,0.95);
    margin-bottom: 30px;
    line-height: 1.6;
}}

.hero-buttons {{
    display: flex;
    gap: 20px;
    justify-content: center;
    flex-wrap: wrap;
}}

.btn-primary {{
    background: white;
    color: #4facfe;
    padding: 14px 35px;
    border-radius: 50px;
    text-decoration: none;
    font-weight: 700;
    font-size: 16px;
    transition: all 0.3s;
    display: inline-block;
    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
}}

.btn-primary:hover {{
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(0,0,0,0.15);
}}

.btn-secondary {{
    background: transparent;
    color: white;
    padding: 14px 35px;
    border-radius: 50px;
    text-decoration: none;
    font-weight: 700;
    font-size: 16px;
    transition: all 0.3s;
    display: inline-block;
    border: 2px solid white;
}}

.btn-secondary:hover {{
    background: white;
    color: #ff9a44;
    transform: translateY(-3px);
}}

.section {{
    padding: 80px;
}}

.about-section, .team-section, .reviews-section, .contact-section {{
    background: rgba(255,255,255,0.1);
    backdrop-filter: blur(10px);
    border-radius: 30px;
    margin: 20px 0;
    color: white;
}}

.section-title {{
    text-align: center;
    margin-bottom: 50px;
    font-size: 2.5em;
    font-weight: 700;
    color: white;
}}

.section-title span {{
    background: none;
    color: #ffeaa7;
}}

.about-content, .team-content, .reviews-content, .contact-content {{
    max-width: 800px;
    margin: 0 auto;
    text-align: center;
    line-height: 1.6;
}}

/* Team Section with Photos */
.team-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 40px;
    margin-top: 40px;
}}

.team-member {{
    background: rgba(255,255,255,0.2);
    padding: 30px;
    border-radius: 20px;
    transition: 0.3s;
    text-align: center;
    backdrop-filter: blur(5px);
}}

.team-member:hover {{
    transform: translateY(-8px);
    background: rgba(255,255,255,0.3);
}}

.team-photo {{
    width: 150px;
    height: 150px;
    border-radius: 50%;
    object-fit: cover;
    margin: 0 auto 20px;
    display: block;
    border: 4px solid white;
    box-shadow: 0 8px 20px rgba(0,0,0,0.2);
}}

.team-member h4 {{
    font-size: 20px;
    margin-bottom: 8px;
    color: white;
}}

.team-member p {{
    color: rgba(255,255,255,0.9);
    font-size: 14px;
}}

/* Reviews Section with Photos */
.reviews-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 30px;
    margin-top: 40px;
}}

.review-card {{
    background: rgba(255,255,255,0.2);
    padding: 30px;
    border-radius: 20px;
    transition: 0.3s;
    backdrop-filter: blur(5px);
}}

.review-card:hover {{
    transform: translateY(-5px);
    background: rgba(255,255,255,0.3);
}}

.review-header {{
    display: flex;
    align-items: center;
    gap: 15px;
    margin-bottom: 20px;
}}

.review-photo {{
    width: 60px;
    height: 60px;
    border-radius: 50%;
    object-fit: cover;
    border: 3px solid white;
}}

.review-info {{
    flex: 1;
}}

.review-name {{
    font-weight: 700;
    font-size: 16px;
    color: white;
    margin-bottom: 5px;
}}

.review-location {{
    font-size: 12px;
    color: rgba(255,255,255,0.8);
}}

.review-stars {{
    color: #FFD700;
    font-size: 16px;
    margin-bottom: 10px;
}}

.review-text {{
    font-size: 14px;
    line-height: 1.6;
    color: rgba(255,255,255,0.95);
    font-style: italic;
}}

.contact-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 30px;
    margin-top: 40px;
    text-align: left;
}}

.contact-item {{
    background: rgba(255,255,255,0.2);
    padding: 25px;
    border-radius: 20px;
}}

/* Statistics Section */
.statistics {{
    display: flex;
    justify-content: center;
    gap: 80px;
    margin: 60px 0;
    flex-wrap: wrap;
}}

.stat-card {{
    text-align: center;
    background: white;
    padding: 40px 50px;
    border-radius: 25px;
    box-shadow: 0 15px 35px rgba(0,0,0,0.1);
    min-width: 200px;
}}

.stat-number {{
    font-size: 48px;
    font-weight: 800;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}}

.stat-label {{
    font-size: 16px;
    color: #666;
    margin-top: 10px;
    font-weight: 500;
}}

/* Catalog Grid */
.catalog-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 40px;
}}

.pet-card {{
    background: white;
    border-radius: 20px;
    box-shadow: 0 15px 35px rgba(0,0,0,0.15);
    overflow: hidden;
    transition: 0.3s;
}}

.pet-card:hover {{
    transform: translateY(-8px);
}}

.img-wrap {{
    height: 320px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #f5f5f5;
}}

.img-wrap img {{
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
}}

.card-content {{
    padding: 20px;
}}

.pet-type {{
    display: inline-block;
    background: #f0f0f0;
    padding: 5px 12px;
    border-radius: 20px;
    font-size: 14px;
    margin-bottom: 12px;
}}

.status {{
    display: inline-block;
    margin-top: 10px;
    padding: 6px 14px;
    background: #e74c3c;
    color: white;
    border-radius: 10px;
    font-size: 12px;
}}

.card-buttons {{
    margin-top: 15px;
    display: flex;
    gap: 10px;
}}

.btn-main {{
    background: #4facfe;
    color: white;
    padding: 8px 14px;
    border-radius: 25px;
    text-decoration: none;
    font-size: 13px;
    transition: 0.3s;
}}

.btn-main:hover {{
    background: #3a8fd6;
}}

.btn-adopt {{
    background: #ff9a44;
    color: white;
    padding: 8px 14px;
    border-radius: 25px;
    text-decoration: none;
    font-size: 13px;
    transition: 0.3s;
}}

.btn-adopt:hover {{
    background: #e8852a;
}}

.contact-form {{
    margin-top: 30px;
}}

.contact-form input, .contact-form textarea {{
    width: 100%;
    padding: 12px;
    margin-bottom: 15px;
    border-radius: 12px;
    border: none;
    font-family: inherit;
}}

.contact-form button {{
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    color: white;
    padding: 12px 30px;
    border: none;
    border-radius: 50px;
    cursor: pointer;
    font-weight: 600;
    transition: 0.3s;
}}

.contact-form button:hover {{
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(79,172,254,0.4);
}}

footer {{
    text-align: center;
    padding: 40px;
    color: white;
}}

/* Mobile Responsive Styles */
@media (max-width: 992px) {{
    .desktop-nav {{
        display: none;
    }}
    
    .hamburger {{
        display: flex;
    }}
    
    .mobile-nav {{
        display: flex;
    }}
    
    header {{
        padding: 15px 20px;
    }}
    
    .social-icons {{
        display: none;
    }}
    
    .auth-links a {{
        margin-left: 10px;
        font-size: 14px;
    }}
}}

@media (max-width: 768px) {{
    header {{
        padding: 15px 20px;
    }}
    
    .hero-title {{
        font-size: 36px;
    }}
    
    .section {{
        padding: 40px 20px;
    }}
    
    .statistics {{
        gap: 30px;
    }}
    
    .stat-card {{
        padding: 25px 35px;
    }}
    
    .team-photo {{
        width: 120px;
        height: 120px;
    }}
    
    .hero-subtitle {{
        font-size: 14px;
        letter-spacing: 2px;
    }}
    
    .hero-description {{
        font-size: 16px;
    }}
    
    .btn-primary, .btn-secondary {{
        padding: 10px 25px;
        font-size: 14px;
    }}
}}
</style>
</head>

<body>

<header>
    <div class="logo">🐾 FurEver</div>
    
    <!-- Desktop Navigation -->
    <div class="desktop-nav">
        <a href="#home">Главная</a>
        <a href="/catalog">Каталог</a>
        <a href="#about">О нас</a>
        <a href="#team">Команда</a>
        <a href="#reviews">Отзывы</a>
        <a href="#contact">Контакты</a>
    </div>
    
    <!-- Hamburger Menu Button -->
    <div class="hamburger" id="hamburger">
        <span></span>
        <span></span>
        <span></span>
    </div>
    
    <div class="social-icons">
        <a href="https://facebook.com" target="_blank">📘</a>
        <a href="https://instagram.com" target="_blank">📷</a>
        <a href="https://twitter.com" target="_blank">🐦</a>
        <a href="https://youtube.com" target="_blank">📺</a>
    </div>
    
    <div class="auth-links">
        {auth_block}
    </div>
</header>

<!-- Mobile Navigation Menu -->
<div class="mobile-nav" id="mobileNav">
    <a href="#home" onclick="closeMenu()">🏠 Главная</a>
    <a href="/catalog" onclick="closeMenu()">🐕 Каталог</a>
    <a href="#about" onclick="closeMenu()">📖 О нас</a>
    <a href="#team" onclick="closeMenu()">👥 Команда</a>
    <a href="#reviews" onclick="closeMenu()">⭐ Отзывы</a>
    <a href="#contact" onclick="closeMenu()">📞 Контакты</a>
</div>

<!-- Overlay -->
<div class="overlay" id="overlay"></div>

<!-- Hero Section -->
<div id="home" class="hero">
    <img src="/static/hero.png" class="hero-bg" onerror="this.style.display='none'">
    <div class="hero-overlay"></div>
    <div class="hero-content">
        <div class="hero-subtitle">🐾 ЛЮБОВЬ ЖДЕТ ЗДЕСЬ</div>
        <h1 class="hero-title">Подари лапу,<br><span>Спаси жизнь!</span></h1>
        <p class="hero-description">Дарим тепло и дружбу в каждый дом. Каждое животное заслуживает любящей семьи.</p>
        <div class="hero-buttons">
            <a href="/catalog" class="btn-primary">🐕 Усыновить сейчас</a>
            <a href="#about" class="btn-secondary">Узнать больше</a>
        </div>
    </div>
</div>

<!-- About Section -->
<div id="about" class="section about-section">
    <h2 class="section-title">О нас</h2>
    <div class="about-content">
        <p>FurEver — это платформа, которая соединяет приюты с любящими семьями. Мы верим, что каждое животное заслуживает второго шанса и любящего дома. Наша миссия — сделать процесс усыновления простым, прозрачным и радостным для всех участников.</p>
        <p style="margin-top:20px;">С 2023 года мы помогли сотням животных найти свои навсегда-дома. Мы сотрудничаем только с проверенными приютами и проводим тщательную модерацию всех профилей питомцев.</p>
    </div>
</div>

<!-- Team Section with Real Photos -->
<div id="team" class="section team-section">
    <h2 class="section-title">Наша команда</h2>
    <div class="team-content">
        <p>Профессионалы, которые любят животных и знают, как помочь им найти дом.</p>
        <div class="team-grid">
            <div class="team-member">
                <img src="https://randomuser.me/api/portraits/women/68.jpg" alt="Анна Петрова" class="team-photo">
                <h4>👩‍💼 Анна Петрова</h4>
                <p>Основатель & CEO</p>
                <p style="font-size:12px; margin-top:10px;">10+ лет опыта в защите животных</p>
            </div>
            <div class="team-member">
                <img src="https://randomuser.me/api/portraits/men/32.jpg" alt="Михаил Иванов" class="team-photo">
                <h4>👨‍💻 Михаил Иванов</h4>
                <p>Технический директор</p>
                <p style="font-size:12px; margin-top:10px;">Эксперт в веб-разработке</p>
            </div>
            <div class="team-member">
                <img src="https://randomuser.me/api/portraits/women/45.jpg" alt="Елена Смирнова" class="team-photo">
                <h4>👩‍⚕️ Елена Смирнова</h4>
                <p>Ветеринарный консультант</p>
                <p style="font-size:12px; margin-top:10px;">Ветеринар с 15-летним стажем</p>
            </div>
            <div class="team-member">
                <img src="https://randomuser.me/api/portraits/men/75.jpg" alt="Дмитрий Козлов" class="team-photo">
                <h4>🐕 Дмитрий Козлов</h4>
                <p>Менеджер приютов</p>
                <p style="font-size:12px; margin-top:10px;">Координатор более 50 приютов</p>
            </div>
        </div>
    </div>
</div>

<!-- Reviews Section with Photos -->
<div id="reviews" class="section reviews-section">
    <h2 class="section-title">Что говорят наши пользователи</h2>
    <div class="reviews-content">
        <div class="reviews-grid">
            <div class="review-card">
                <div class="review-header">
                    <img src="https://randomuser.me/api/portraits/women/33.jpg" alt="Мария" class="review-photo">
                    <div class="review-info">
                        <div class="review-name">Мария К.</div>
                        <div class="review-location">📍 Москва</div>
                    </div>
                </div>
                <div class="review-stars">⭐⭐⭐⭐⭐</div>
                <div class="review-text">"Благодаря FurEver мы нашли замечательного щенка! Процесс был очень простым и прозрачным. Теперь у нас появился новый член семьи — лабрадор Рекс."</div>
            </div>
            <div class="review-card">
                <div class="review-header">
                    <img src="https://randomuser.me/api/portraits/men/52.jpg" alt="Алексей" class="review-photo">
                    <div class="review-info">
                        <div class="review-name">Алексей П.</div>
                        <div class="review-location">📍 Санкт-Петербург</div>
                    </div>
                </div>
                <div class="review-stars">⭐⭐⭐⭐⭐</div>
                <div class="review-text">"Отличная платформа! Все питомцы с подробными описаниями и фото. Рекомендую всем, кто хочет найти верного друга!"</div>
            </div>
            <div class="review-card">
                <div class="review-header">
                    <img src="https://randomuser.me/api/portraits/women/89.jpg" alt="Ольга" class="review-photo">
                    <div class="review-info">
                        <div class="review-name">Ольга В.</div>
                        <div class="review-location">📍 Екатеринбург</div>
                    </div>
                </div>
                <div class="review-stars">⭐⭐⭐⭐⭐</div>
                <div class="review-text">"Наша кошка Маша теперь счастлива! Спасибо команде FurEver за помощь в поиске идеального питомца для нашей семьи."</div>
            </div>
            <div class="review-card">
                <div class="review-header">
                    <img src="https://randomuser.me/api/portraits/men/41.jpg" alt="Денис" class="review-photo">
                    <div class="review-info">
                        <div class="review-name">Денис Н.</div>
                        <div class="review-location">📍 Новосибирск</div>
                    </div>
                </div>
                <div class="review-stars">⭐⭐⭐⭐⭐</div>
                <div class="review-text">"Очень удобный сервис! Нашел своего питомца за 2 дня. Особенно понравился фильтр поиска и возможность общаться с приютом напрямую."</div>
            </div>
        </div>
    </div>
</div>

<!-- Statistics Section -->
<div class="statistics">
    <div class="stat-card">
        <div class="stat-number" id="volunteers">0</div>
        <div class="stat-label">🐾 Волонтеров</div>
    </div>
    <div class="stat-card">
        <div class="stat-number" id="adoptions">0</div>
        <div class="stat-label">🏠 Усыновлений</div>
    </div>
    <div class="stat-card">
        <div class="stat-number" id="donations">0</div>
        <div class="stat-label">❤️ Пожертвований</div>
    </div>
</div>

<!-- Contact Section -->
<div id="contact" class="section contact-section">
    <h2 class="section-title">Связаться с нами</h2>
    <div class="contact-content">
        <div class="contact-grid">
            <div class="contact-item">
                <h4>📧 Email</h4>
                <p>info@furever.ru</p>
            </div>
            <div class="contact-item">
                <h4>📱 Телефон</h4>
                <p>+7 (999) 123-45-67</p>
            </div>
            <div class="contact-item">
                <h4>📍 Адрес</h4>
                <p>г. Москва, ул. Приютская, 10</p>
            </div>
            <div class="contact-item">
                <h4>⏰ Время работы</h4>
                <p>Пн-Пт: 9:00-18:00</p>
            </div>
        </div>
    </div>
    <div class="contact-item contact-form">
        <h4>✉️ Отправить сообщение</h4>
        <form method="POST" action="/contact">
            <input type="text" name="fullname" placeholder="Ваше имя" required>
            <input type="tel" name="phone" placeholder="Номер телефона" required>
            <input type="email" name="email" placeholder="Email" required>
            <textarea name="message" placeholder="Ваше сообщение..." rows="4" required></textarea>
            <button type="submit">📨 Отправить сообщение</button>
        </form>
    </div>
</div>

<!-- Recent Pets Section -->
<div class="section">
    <h2 style="color:white; text-align:center; margin-bottom:40px;">🐾 Недавно добавленные питомцы</h2>
    <div class="catalog-grid">
        {recent_cards}
    </div>
</div>

<footer>
    💙 FurEver — дарим дом тем, кто ждет 🧡
</footer>

<script>
// Hamburger menu functionality
const hamburger = document.getElementById('hamburger');
const mobileNav = document.getElementById('mobileNav');
const overlay = document.getElementById('overlay');

function openMenu() {{
    mobileNav.classList.add('open');
    overlay.classList.add('active');
    document.body.style.overflow = 'hidden';
}}

function closeMenu() {{
    mobileNav.classList.remove('open');
    overlay.classList.remove('active');
    document.body.style.overflow = '';
}}

hamburger.addEventListener('click', () => {{
    if (mobileNav.classList.contains('open')) {{
        closeMenu();
    }} else {{
        openMenu();
    }}
}});

overlay.addEventListener('click', closeMenu);

// Close menu when clicking on a link
function closeMenuOnLink() {{
    closeMenu();
}}

// Add click handlers to mobile nav links
document.querySelectorAll('.mobile-nav a').forEach(link => {{
    link.addEventListener('click', closeMenuOnLink);
}});

// Animation for statistics
function animateValue(id, start, end, duration, suffix) {{
    suffix = suffix || "";
    let obj = document.getElementById(id);
    if(!obj) return;
    let range = end - start;
    let current = start;
    let increment = end > start ? 1 : -1;
    let stepTime = Math.abs(Math.floor(duration / range));
    let timer = setInterval(function() {{
        current += increment;
        obj.innerHTML = current + suffix;
        if (current == end) {{
            clearInterval(timer);
        }}
    }}, stepTime);
}}

window.onload = function() {{
    animateValue("volunteers", 0, 90, 1500, "+");
    animateValue("adoptions", 0, 540, 2000, "+");
    animateValue("donations", 0, 40, 2000, "k+");
}}
</script>
</body>
</html>"""