import sqlite3
import os
import urllib.parse


def handle(request):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")

    parsed = urllib.parse.urlparse(request.path)
    params = urllib.parse.parse_qs(parsed.query)
    pet_id = params.get("id", [None])[0]

    if not pet_id:
        return "<h2>Питомец не указан</h2>"

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            Питомец.кличка,
            Питомец.вид,
            Питомец.порода,
            Питомец.возраст,
            Питомец.пол,
            Питомец.состояние_здоровья,
            Питомец.размер,
            Питомец.описание,
            Питомец.идеальный_дом,
            Питомец.привит,
            Питомец.кастрирован,
            Питомец.стерилизован,
            Статус_питомца.название,
            Приют.название,
            Приют.id_приюта
        FROM Питомец
        JOIN Статус_питомца ON Питомец.id_статуса = Статус_питомца.id_статуса
        JOIN Приют ON Питомец.id_приюта = Приют.id_приюта
        WHERE Питомец.id_питомца=?
    """, (pet_id,))

    pet = cursor.fetchone()
    conn.close()

    if not pet:
        return "<h2>Питомец не найден</h2>"

    vaccinated = "Да" if pet[9] == 1 else "Нет"
    castrated = "Да" if pet[10] == 1 else "Нет"
    sterilized = "Да" if pet[11] == 1 else "Нет"

    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>{pet[0]}</title>
<style>
body {{ margin:0; font-family:Segoe UI, Arial; background:#f4f6f9; }}
header {{ display:flex; justify-content:space-between; align-items:center; padding:30px 70px; background:white; box-shadow:0 4px 25px rgba(0,0,0,0.05); }}
.logo {{ font-size:44px; font-weight:700; }}
nav {{ display:flex; gap:40px; }}
nav a {{ text-decoration:none; color:#2c3e50; font-weight:500; }}
.section {{ padding:100px 80px; }}
.card {{ background:white; padding:50px; border-radius:20px; box-shadow:0 12px 35px rgba(0,0,0,0.08); }}
.pet-container {{ display:grid; grid-template-columns:1fr 1fr; gap:60px; }}
.img-wrap {{ display:flex; justify-content:center; align-items:center; }}
.img-wrap img {{ max-width:100%; max-height:500px; object-fit:contain; }}
h2 {{ margin-top:0; }}
.info p {{ margin:8px 0; }}
.status {{ display:inline-block; margin-top:15px; padding:8px 16px; background:#e74c3c; color:white; border-radius:12px; }}
.btn-main {{ display:inline-block; margin-top:20px; padding:12px 24px; background:#27ae60; color:white; border-radius:10px; text-decoration:none; }}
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
</header>

<div class="section">
<div class="card">

<div class="pet-container">

<div class="img-wrap">
<img src="/static/{pet_id}.png">
</div>

<div class="info">
<h2>{pet[0]}</h2>

<p><strong>Вид:</strong> {pet[1]}</p>
<p><strong>Порода:</strong> {pet[2]}</p>
<p><strong>Возраст:</strong> {pet[3]} года</p>
<p><strong>Пол:</strong> {pet[4]}</p>
<p><strong>Размер:</strong> {pet[6]}</p>
<p><strong>Состояние здоровья:</strong> {pet[5]}</p>
<p><strong>Привит:</strong> {vaccinated}</p>
<p><strong>Кастрирован:</strong> {castrated}</p>
<p><strong>Стерилизован:</strong> {sterilized}</p>

<p><strong>Описание:</strong><br>{pet[7]}</p>
<p><strong>Идеальный дом:</strong><br>{pet[8]}</p>

<p><strong>Приют:</strong> 
<a href="/shelter?id={pet[14]}">{pet[13]}</a>
</p>

<span class="status">{pet[12]}</span>

<a class="btn-main" href="/profile?adopt={pet_id}">Подать заявку</a>

</div>

</div>

</div>
</div>

<footer>
FurEver — система подбора животных из приютов
</footer>

</body>
</html>
"""