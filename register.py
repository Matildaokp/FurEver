import sqlite3
import os
import urllib.parse


def handle(request):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")

    parsed = urllib.parse.urlparse(request.path)
    params = urllib.parse.parse_qs(parsed.query)

    adopt_id = params.get("adopt", [None])[0]

    # ---- проверка авторизации ----
    user_id = None
    if "Cookie" in request.headers:
        cookies = request.headers["Cookie"].split(";")
        for c in cookies:
            if "user_id=" in c:
                user_id = c.strip().split("=")[1]

    # если уже авторизован
    if user_id:
        request.send_response(302)
        if adopt_id:
            request.send_header("Location", f"/profile?adopt={adopt_id}")
        else:
            request.send_header("Location", "/profile")
        request.end_headers()
        return ""

    message = ""
    show_form = True

    name = params.get("name", [""])[0].strip()
    email = params.get("email", [""])[0].strip()
    phone = params.get("phone", [""])[0].strip()
    password = params.get("password", [""])[0].strip()

    if "name" in params and "email" in params and "password" in params:

        if not name or not email or not password:
            message = "❌ Заполните обязательные поля"
        else:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            cursor.execute(
                "SELECT id_пользователя FROM Пользователь WHERE email=?",
                (email,)
            )
            exists = cursor.fetchone()

            if exists:
                login_link = f"/login?adopt={adopt_id}" if adopt_id else "/login"
                message = f"""
✅ Пользователь уже зарегистрирован.<br><br>
<a href="{login_link}" class="btn-main">🔑 Войти в аккаунт</a>
"""
                show_form = False
            else:
                cursor.execute("""
                    INSERT INTO Пользователь
                    (имя, email, телефон, пароль_hash, роль)
                    VALUES (?, ?, ?, ?, 'владелец')
                """, (name, email, phone, password))
                conn.commit()

                login_link = f"/login?adopt={adopt_id}" if adopt_id else "/login"

                message = f"""
🎉 Регистрация завершена успешно!<br><br>
<a href="{login_link}" class="btn-main">🔑 Войти в аккаунт</a>
"""
                show_form = False

            conn.close()

    form_block = f"""
<form method="GET" action="/register">
<input type="hidden" name="adopt" value="{adopt_id if adopt_id else ''}">

<div class="input-group">
<label>👤 Имя</label>
<input type="text" name="name" placeholder="Введите ваше имя" required>
</div>

<div class="input-group">
<label>📧 Email</label>
<input type="email" name="email" placeholder="example@mail.ru" required>
</div>

<div class="input-group">
<label>📞 Телефон</label>
<input type="tel" name="phone" placeholder="+7 (999) 123-45-67">
</div>

<div class="input-group">
<label>🔒 Пароль</label>
<input type="password" name="password" placeholder="Минимум 4 символа" required>
</div>

<button type="submit" class="btn-register">📝 Зарегистрироваться</button>
</form>
""" if show_form else ""

    # Auth block for header
    auth_block = """
<a href="/login" class="auth-link">Войти</a>
<a href="/register" class="register-btn-active">Регистрация</a>
"""

    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Регистрация | FurEver</title>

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

.auth-link {{
    text-decoration:none;
    color:white;
    font-weight:600;
    margin-right: 15px;
}}

.register-btn-active {{
    background: #ff9a44;
    color:white;
    padding:8px 18px;
    border-radius:20px;
    text-decoration:none;
    font-weight:600;
    transition:0.3s;
}}

.register-btn-active:hover {{
    background: #e8852a;
    transform:translateY(-2px);
}}

.section {{
    padding: 60px 80px;
    min-height: calc(100vh - 150px);
    display: flex;
    align-items: center;
    justify-content: center;
}}

.form-wrapper {{
    max-width:550px;
    width: 100%;
    margin:0 auto;
    background:white;
    padding:50px;
    border-radius:25px;
    box-shadow:0 20px 40px rgba(0,0,0,0.15);
}}

.form-wrapper h2 {{
    text-align:center;
    margin-bottom:10px;
    font-size:32px;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}}

.subtitle {{
    text-align:center;
    color: #666;
    margin-bottom: 30px;
    font-size: 14px;
}}

.input-group {{
    margin-bottom: 20px;
}}

.input-group label {{
    display: block;
    font-weight:600;
    margin-bottom: 8px;
    color: #333;
    font-size: 14px;
}}

.input-group input {{
    width:100%;
    padding:14px 16px;
    border-radius:12px;
    border:2px solid #e0e0e0;
    font-size: 15px;
    transition:0.3s;
    font-family: inherit;
}}

.input-group input:focus {{
    outline: none;
    border-color: #4facfe;
    box-shadow: 0 0 0 3px rgba(79,172,254,0.1);
}}

.input-group input::placeholder {{
    color: #bbb;
}}

.btn-register {{
    width:100%;
    padding:14px;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    border: none;
    color:white;
    font-size:18px;
    font-weight:600;
    border-radius:12px;
    cursor:pointer;
    transition:0.3s;
    margin-top: 10px;
}}

.btn-register:hover {{
    transform:translateY(-2px);
    box-shadow:0 5px 15px rgba(79,172,254,0.4);
}}

.message {{
    text-align:center;
    margin-bottom:25px;
    padding: 12px;
    border-radius: 10px;
    background: #f8f9fa;
    font-size: 14px;
}}

.btn-main {{
    display:inline-block;
    padding:12px 24px;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
    color:white;
    border-radius:25px;
    text-decoration:none;
    font-weight:600;
    transition:0.3s;
    margin-top: 10px;
}}

.btn-main:hover {{
    transform:translateY(-2px);
    box-shadow:0 5px 15px rgba(79,172,254,0.4);
}}

footer {{
    text-align:center;
    padding:30px;
    color:white;
    background: rgba(0,0,0,0.1);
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
        padding: 30px 20px;
    }}
    .form-wrapper {{
        padding: 30px 20px;
    }}
    .form-wrapper h2 {{
        font-size: 28px;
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
        {auth_block}
    </div>
</header>

<div class="section">
    <div class="form-wrapper">
        <h2>🐾 Добро пожаловать</h2>
        <div class="subtitle">Создайте аккаунт чтобы начать поиск друга</div>

        <div class="message">{message}</div>

        {form_block}
        
        <div style="text-align: center; margin-top: 25px; padding-top: 20px; border-top: 1px solid #eee;">
            <span style="color: #666; font-size: 14px;">Уже есть аккаунт?</span>
            <a href="/login{f'?adopt={adopt_id}' if adopt_id else ''}" style="color: #4facfe; text-decoration: none; margin-left: 8px; font-weight: 600;">🔑 Войти</a>
        </div>
    </div>
</div>

<footer>
    💙 FurEver — дарим дом тем, кто ждет 🧡
</footer>

</body>
</html>
"""