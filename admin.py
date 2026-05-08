import sqlite3
import os
import urllib.parse


def handle(request):

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")

    parsed = urllib.parse.urlparse(request.path)
    params = urllib.parse.parse_qs(parsed.query)

    # --- авторизация ---
    user_id = None
    if "Cookie" in request.headers:
        cookies = request.headers["Cookie"].split(";")
        for c in cookies:
            if "user_id=" in c:
                user_id = c.strip().split("=")[1]

    if not user_id:
        return "<h2>Необходимо войти</h2>"

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT имя, роль
        FROM Пользователь
        WHERE id_пользователя=?
    """, (user_id,))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return "<h2>Пользователь не найден</h2>"

    name, role = user

    if role != "администратор":
        conn.close()
        return "<h2>Доступ запрещен</h2>"

    message = ""

    # -----------------------------
    # ADD PET
    # -----------------------------
    if "add_pet" in params:

        name_pet = params.get("name", [""])[0]
        breed = params.get("breed", [""])[0]
        age = params.get("age", [""])[0]
        photo = params.get("photo", [""])[0]
        description = params.get("description", [""])[0]

        cursor.execute("""
            SELECT id_статуса FROM Статус_питомца
            WHERE название='доступен'
        """)
        status_id = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO Питомец
            (кличка, порода, возраст, фото, описание, id_статуса)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name_pet, breed, age, photo, description, status_id))

        conn.commit()
        message = "Питомец добавлен"

    # -----------------------------
    # DELETE PET
    # -----------------------------
    if "delete_pet" in params:

        pet_id = params.get("pet_id")[0]

        cursor.execute("""
            DELETE FROM Питомец
            WHERE id_питомца=?
        """, (pet_id,))

        conn.commit()
        message = "Питомец удален"

    # -----------------------------
    # UPDATE PET STATUS
    # -----------------------------
    if "pet_status" in params:

        pet_id = params.get("pet_id")[0]
        new_status = params.get("pet_status")[0]

        cursor.execute("""
            SELECT id_статуса
            FROM Статус_питомца
            WHERE название=?
        """, (new_status,))
        status_id = cursor.fetchone()[0]

        cursor.execute("""
            UPDATE Питомец
            SET id_статуса=?
            WHERE id_питомца=?
        """, (status_id, pet_id))

        conn.commit()
        message = "Статус питомца обновлен"

    # -----------------------------
    # UPDATE APPLICATION STATUS
    # -----------------------------
    if "app_id" in params and "new_status" in params:

        app_id = params.get("app_id")[0]
        new_status = params.get("new_status")[0]

        cursor.execute("""
            SELECT id_питомца, статус
            FROM Заявка_на_усыновление
            WHERE id_заявки=?
        """, (app_id,))
        row = cursor.fetchone()

        if row:

            pet_id = row[0]
            old_status = row[1]

            cursor.execute("""
                UPDATE Заявка_на_усыновление
                SET статус=?, дата_обновления=CURRENT_TIMESTAMP
                WHERE id_заявки=?
            """, (new_status, app_id))

            cursor.execute("""
                INSERT INTO История_статусов_заявки
                (id_заявки, старый_статус, новый_статус, изменил)
                VALUES (?, ?, ?, ?)
            """, (app_id, old_status, new_status, user_id))

            cursor.execute("SELECT id_статуса, название FROM Статус_питомца")
            pet_status_map = {row[1]: row[0] for row in cursor.fetchall()}

            if new_status == "одобрено":
                new_pet_status = pet_status_map["усыновлен"]

            elif new_status in ("связались", "встреча_запланирована"):
                new_pet_status = pet_status_map["на_рассмотрении"]

            else:
                new_pet_status = pet_status_map["доступен"]

            cursor.execute("""
                UPDATE Питомец
                SET id_статуса=?
                WHERE id_питомца=?
            """, (new_pet_status, pet_id))

            conn.commit()
            message = "Статусы обновлены"

    # -----------------------------
    # LOAD APPLICATIONS
    # -----------------------------
    cursor.execute("""
        SELECT 
            z.id_заявки,
            u.имя,
            p.кличка,
            z.дата_подачи,
            z.статус
        FROM Заявка_на_усыновление z
        JOIN Пользователь u ON z.id_пользователя = u.id_пользователя
        JOIN Питомец p ON z.id_питомца = p.id_питомца
        ORDER BY z.id_заявки DESC
    """)

    apps = cursor.fetchall()

    # -----------------------------
    # LOAD PETS
    # -----------------------------
    cursor.execute("""
        SELECT 
            p.id_питомца,
            p.кличка,
            p.порода,
            p.возраст,
            p.описание,
            s.название
        FROM Питомец p
        JOIN Статус_питомца s
        ON p.id_статуса = s.id_статуса
        ORDER BY p.id_питомца DESC
    """)

    pets = cursor.fetchall()

    conn.close()

    # -----------------------------
    # APPLICATION TABLE
    # -----------------------------
    rows = ""

    for app in apps:

        app_id, username, pet_name, date, current_status = app

        statuses = [
            "ожидает",
            "связались",
            "встреча_запланирована",
            "одобрено",
            "отклонено"
        ]

        options = f'<option selected>{current_status}</option>'

        for s in statuses:
            if s != current_status:
                options += f'<option value="{s}">{s}</option>'

        rows += f"""
        <tr>
            <td>{app_id}</td>
            <td>{username}</td>
            <td>{pet_name}</td>
            <td>{date}</td>
            <td>{current_status}</td>
            <td>
                <form method="GET" action="/admin">
                    <input type="hidden" name="app_id" value="{app_id}">
                    <select name="new_status">
                        {options}
                    </select>
                    <button type="submit">Сохранить</button>
                </form>
            </td>
        </tr>
        """

    if not rows:
        rows = "<tr><td colspan='6'>Заявок нет</td></tr>"

    # -----------------------------
    # PET TABLE
    # -----------------------------
    pet_rows = ""

    for pet in pets:

        pet_id, name_pet, breed, age, description, status = pet

        statuses = ["доступен", "на_рассмотрении", "усыновлен"]

        options = f'<option selected>{status}</option>'

        for s in statuses:
            if s != status:
                options += f'<option value="{s}">{s}</option>'

        pet_rows += f"""
        <tr>
        <td>{pet_id}</td>
        <td>{name_pet}</td>
        <td>{breed}</td>
        <td>{age}</td>
        <td>{description}</td>
        <td>{status}</td>

        <td>
            <form method="GET" action="/admin">
                <input type="hidden" name="pet_id" value="{pet_id}">
                <select name="pet_status">
                    {options}
                </select>
                <button type="submit">Обновить</button>
            </form>
        </td>

        <td>
            <form method="GET" action="/admin">
                <input type="hidden" name="pet_id" value="{pet_id}">
                <button name="delete_pet">Удалить</button>
            </form>
        </td>
        </tr>
        """

    return f"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>FurEver Admin</title>

<style>
body {{
    margin:0;
    font-family:'Segoe UI', Arial;
    background: linear-gradient(135deg, #4facfe, #ff9a44);
}}

.section {{
    padding:80px;
}}

.card {{
    background:white;
    padding:40px;
    border-radius:30px;
    box-shadow:0 20px 40px rgba(0,0,0,0.15);
}}

table {{
    width:100%;
    border-collapse:collapse;
}}

th, td {{
    padding:12px;
    border-bottom:1px solid #eee;
}}

button {{
    padding:8px 16px;
    border:none;
    border-radius:20px;
    background:#ff7b00;
    color:white;
    cursor:pointer;
}}

select {{
    padding:6px;
}}

</style>
</head>

<body>

<div class="section">

<div class="card">
<h2>🐶 Все заявки на усыновление</h2>

{"<p>" + message + "</p>" if message else ""}

<table>
<tr>
<th>ID</th>
<th>Пользователь</th>
<th>Питомец</th>
<th>Дата</th>
<th>Статус</th>
<th>Изменить</th>
</tr>

{rows}

</table>
</div>

<div class="card" style="margin-top:40px;">

<h2>🐾 Управление питомцами</h2>

<form method="GET" action="/admin">

<input name="name" placeholder="Кличка" required>
<input name="breed" placeholder="Порода" required>
<input name="age" placeholder="Возраст" required>
<input name="photo" placeholder="Ссылка на фото">
<input name="description" placeholder="Описание">

<button name="add_pet">Добавить питомца</button>

</form>

<table>

<tr>
<th>ID</th>
<th>Имя</th>
<th>Порода</th>
<th>Возраст</th>
<th>Описание</th>
<th>Статус</th>
<th>Изменить</th>
<th>Удалить</th>
</tr>

{pet_rows}

</table>

</div>

</div>

</body>
</html>
"""