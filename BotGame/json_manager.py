# Файл: json_manager.py
import json
import os

script_dir = os.path.dirname(__file__)
path = os.path.join(script_dir, "user_data.json")


# Створити файл, якщо його немає, та задати базову структуру
def init_json():
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            # Створюємо пусті списки за замовчуванням
            json.dump({"users": [], "admins": [], "banned": []}, f, indent=4)


def load_json():
    init_json()  # Перевірка наявності файлу перед читанням
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_json(data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)


# Реєстрація звичайного користувача
def register(user_id):
    data = load_json()
    if user_id not in data["users"]:
        data["users"].append(user_id)
        write_json(data)


# Перевірка, чи є користувач адміном
def is_admin_user(user_id):
    data = load_json()
    return user_id in data.get("admins", [])


# Перевірка, чи користувач в бані
def is_banned_user(user_id):
    data = load_json()
    return user_id in data.get("banned", [])


# Додання користувача в бан
def ban_user_by_id(user_id):
    data = load_json()
    if "banned" not in data:
        data["banned"] = []

    if user_id not in data["banned"]:
        data["banned"].append(user_id)
        # Вилучаємо з активних користувачів, щоб не йшла розсилка
        if user_id in data["users"]:
            data["users"].remove(user_id)
        write_json(data)
        return True
    return False