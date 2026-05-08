import sqlite3
import os
import urllib.parse


def handle(request):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")

    parsed = urllib.parse.urlparse(request.path)
    params = urllib.parse.parse_qs(parsed.query)

    # --- получаем user_id из cookie ---
    user_id = None
    if "Cookie" in request.headers:
        cookies = request.headers["Cookie"].split(";")
        for c in cookies:
            if "user_id=" in c:
                user_id = c.strip().split("=")[1]

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    shelter_id = None
    role = None
    username = None

    # --- если пользователь авторизован ---
    if user_id:
        cursor.execute("""
            SELECT имя, роль, id_приюта
            FROM Пользователь
            WHERE id_пользователя=?
        """, (user_id,))
        user = cursor.fetchone()

        if user:
            username = user[0]
            role = user[1]
            user_shelter_id = user[2]

            # если сотрудник приюта — открываем его приют автоматически
            if role == "приют":
                shelter_id = user_shelter_id

    # если администратор и передан id вручную
    if role == "администратор":
        shelter_id = params.get("id", [None])[0]

    if not shelter_id:
        conn.close()
        return "<h2>Приют не указан</h2>"

    # --- данные приюта ---
    cursor.execute("""
        SELECT название, адрес, телефон, email
        FROM Приют
        WHERE id_приюта=?
    """, (shelter_id,))
    shelter = cursor.fetchone()

    if not shelter:
        conn.close()
        return "<h2>Приют не найден</h2>"

    # --- животные приюта ---
    cursor.execute("""
        SELECT 
            Питомец.id_питомца,
            Питомец.кличка,
            Питомец.возраст,
            Питомец.порода,
            Питомец.размер,
            Питомец.описание,
            Статус_питомца.название,
            Питомец.вид
        FROM Питомец
        JOIN Статус_питомца 
            ON Питомец.id_статуса = Статус_питомца.id_статуса
        WHERE Питомец.id_приюта=?
        ORDER BY Питомец.id_питомца DESC
    """, (shelter_id,))

    pets = cursor.fetchall()
    conn.close()

    cards = ""

    for pet in pets:

        icon = "🐶" if pet[7] == "Собака" else "🐱"

        cards += f"""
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
                </div>
            </div>
        </div>
        """

    if not cards:
        cards = "<p>У этого приюта пока нет животных</p>"

    header_right = ""
    if username:
        header_right = f"{username} | <a href='/logout'>Выход</a>"
    else:
        header_right = "<a href='/login'>Войти</a>"

    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>{shelter[0]}</title>
<style>
body {{ margin:0; font-family:Segoe UI, Arial; background:#f4f6f9; }}
header {{ display:flex; justify-content:space-between; align-items:center; padding:30px 70px; background:white; box-shadow:0 4px 25px rgba(0,0,0,0.05); }}
.logo {{ font-size:44px; font-weight:700; }}
nav {{ display:flex; gap:40px; }}
nav a {{ text-decoration:none; color:#2c3e50; font-weight:500; }}
.section {{ padding:100px 80px; }}
.card {{ background:white; padding:40px; border-radius:20px; box-shadow:0 12px 35px rgba(0,0,0,0.08); margin-bottom:40px; }}
.catalog-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:45px; }}
.pet-card {{ background:white; border-radius:18px; box-shadow:0 12px 35px rgba(0,0,0,0.08); overflow:hidden; }}
.img-wrap {{ height:420px; display:flex; align-items:center; justify-content:center; background:#f8f9fa; }}
.img-wrap img {{ max-width:100%; max-height:100%; object-fit:contain; }}
.card-content {{ padding:22px; }}
.status {{ display:inline-block; margin-top:12px; padding:8px 16px; background:#e74c3c; color:white; border-radius:12px; }}
.card-buttons {{ margin-top:15px; }}
.btn-main {{ padding:10px 18px; background:#27ae60; color:white; border-radius:8px; text-decoration:none; }}
footer {{ background:white; text-align:center; padding:60px; color:#777; margin-top:60px; }}
</style>
</head>
<body>

<header>
<div class="logo">FurEver</div>
<nav>
<a href="/">Главная</a>
<a href="/catalog">Каталог</a>
</nav>
<div>{header_right}</div>
</header>

<div class="section">

<div class="card">
<h2>{shelter[0]}</h2>
<p>{shelter[1]}</p>
<p>{shelter[2]}</p>
<p>{shelter[3]}</p>
</div>

<h2>Питомцы приюта</h2>

<div class="catalog-grid">
{cards}
</div>

</div>

<footer>
FurEver — система подбора животных из приютов
</footer>

</body>
</html>
"""