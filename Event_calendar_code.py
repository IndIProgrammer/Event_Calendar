import tkinter as tk
import sqlite3
from colorsys import rgb_to_hls
from datetime import datetime, date

db_name = "events.db"
weekdays = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
months = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]

# БД
def init_db():
    conn = sqlite3.connect(db_name)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            event_date TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def add_event(title, event_date):
    conn = sqlite3.connect(db_name)
    cur = conn.cursor()
    cur.execute("INSERT INTO events (title, event_date) VALUES (?, ?)", (title, event_date))
    conn.commit()
    conn.close()

def get_events(year, month):
    conn = sqlite3.connect(db_name)
    cur = conn.cursor()
    cur.execute("SELECT title, event_date FROM events")
    rows = cur.fetchall() # собираем все строки результата в список кортежей
    conn.close()

    result = []
    for title, date_str in rows:
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date() # превращаем в объект даты
        except ValueError: # не соответствие формату: год-месяц-день - ошибка
            continue
        if d.year == year and d.month == month: # событие по введенным пользователем году и месяцу
            result.append((title, d))
    result.sort(key=lambda x: x[1]) # по дате
    return result


# Информация о событии
def days_info(event_date):
    today = date.today()
    delta = (event_date - today).days # находим разницу в датах. нам нужны дни (м.б. <0)
    if delta > 0:
        return "осталось %d дн." % delta
    elif delta < 0:
        return "прошло %d дн." % abs(delta)
    else:
        return "Сегодня"


# Окно добавления
def open_add_window(parent):
    win = tk.Toplevel(parent)
    win.title("Добавить событие")
    win.geometry("600x400")

    tk.Label(win, text="Название события:").pack(pady=5)
    title_entry = tk.Entry(win, width=40)
    title_entry.pack()

    tk.Label(win, text="Дата (ГГГГ-ММ-ДД):").pack(pady=5)
    date_entry = tk.Entry(win, width=40)
    date_entry.pack()

    # Label для вывода сообщений
    msg_label = tk.Label(win, text="", fg="red")
    msg_label.pack(pady=5)

    def save():
        title = title_entry.get().strip()
        date_str = date_entry.get().strip()

        # сброс предыдущего сообщения if error
        msg_label.config(text="", fg="red")
        if not title:
            msg_label.config(text="Введите название события")
            return
        try:
            d = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            msg_label.config(text="Дата должна быть в формате ГГГГ-ММ-ДД")
            return

        add_event(title, d.strftime("%Y-%m-%d"))
        msg_label.config(text="Событие добавлено", fg="green")

        # очистить поля, чтобы можно было добавить следующее
        title_entry.delete(0, "end")
        date_entry.delete(0, "end")

    tk.Button(win, text="Сохранить", width=15, command=save).pack(pady=10)
    tk.Button(win, text="Назад", width=15, command=win.destroy).pack(padx=10)

# Окно просмотра
def open_view_window(parent):
    win = tk.Toplevel(parent)
    win.title("Просмотр событий")
    win.geometry("800x500")

    # 1) верхний фрейм — текущая дата и день недели
    top = tk.Frame(win, relief="ridge", bd=2)
    top.pack(fill="x", pady=5)

    today = date.today()
    wd = weekdays[today.weekday()]
    tk.Label(top, text="Сегодня: %s — %s" % (today.strftime("%d.%m.%Y"), wd), font=("Arial", 12, "bold")).pack(pady=5)

    # средняя часть
    middle = tk.Frame(win)
    middle.pack(fill="both", expand=True)

    # 2) левый фрейм — ввод года и месяца
    left = tk.Frame(middle, relief="ridge", bd=2)
    left.pack(side="left", fill="y", padx=5, pady=5)

    tk.Label(left, text="Год:").pack(anchor="w", padx=5, pady=3)
    year_var = tk.StringVar(value=str(today.year)) # год по умолчанию
    tk.Entry(left, textvariable=year_var, width=10).pack(padx=5)

    tk.Label(left, text="Месяц:").pack(anchor="w", padx=5, pady=3)

    # Список месяцев
    month_list = tk.Listbox(left, height=12, exportselection=False, width=15)
    for m in months:
        month_list.insert("end", m)
    #month_list.selection_set(today.month - 1)   # текущий месяц выделен по умолчанию
    month_list.pack(padx=5, pady=5)

    # 3) правый фрейм — вывод событий
    right = tk.Frame(middle, relief="ridge", bd=2)
    right.pack(side="right", fill="both", expand=True, padx=5, pady=5)

    result_text = tk.Text(right, wrap="word")
    result_text.pack(fill="both", expand=True)

    def show_events():
        try:
            year = int(year_var.get())
        except ValueError:
            result_text.delete("1.0", "end") # удаляем всё что было в result_text
            result_text.insert("end", "Ошибка: год должен быть числом\n")
            return

        sel = month_list.curselection()
        if not sel:
            result_text.delete("1.0", "end")
            result_text.insert("end", "Ошибка: выберите месяц в списке\n")
            return

        month = sel[0] + 1  # индекс 0..11 → месяц 1..12
        month_name = months[sel[0]] # сопоставляем индекс месяца с месяцем

        events = get_events(year, month)
        result_text.delete("1.0", "end") # очистка поля от предыдущего успешного запуска

        if not events:
            result_text.insert("end", "За %s %d событий не найдено.\n" % (month_name, year))
            return

        result_text.insert("end", "События за %s %d:\n" % (month_name, year) + "-" * 40 + "\n")

        for title, day in events:
            wd2 = weekdays[day.weekday()]
            info = days_info(day)
            result_text.insert("end", "%s (%s) — %s — %s\n" % (day.strftime("%d.%m.%Y"), wd2, title, info))

    # 4) нижний фрейм — кнопки
    bottom = tk.Frame(win)
    bottom.pack(fill="x", pady=5)
    tk.Button(bottom, text="Просмотр", width=15, command=show_events).pack(side="left", padx=10)
    tk.Button(bottom, text="Назад", width=15, command=win.destroy).pack(side="right", padx=10)


# Главное окно и запуск
init_db()

root = tk.Tk()
root.title("Календарь событий")
root.geometry("800x700")

top_main = tk.Frame(root)
top_main.pack(fill="x", pady=10)

tk.Label(top_main, text="Календарь событий", font=("Arial", 18, "bold")).pack()

logo_img = tk.PhotoImage(file="logo.gif")
tk.Label(top_main, image=logo_img).pack()

# Кнопки главного окна
btn_frame = tk.Frame(root)
btn_frame.pack()
tk.Button(btn_frame, text="Добавить событие", width=20, height=2, command=lambda: open_add_window(root)).pack(side="left", padx=15)
tk.Button(btn_frame, text="Просмотр событий", width=20, height=2, command=lambda: open_view_window(root)).pack(side="left", padx=15)

root.mainloop()
