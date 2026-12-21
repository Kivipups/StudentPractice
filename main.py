import os
import sqlite3
import sys
from datetime import datetime

from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_resource_path(rel_path: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, rel_path)
    return os.path.join(BASE_DIR, rel_path)


def get_data_path(rel_path: str) -> str:
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = BASE_DIR
    return os.path.join(base, rel_path)


DB_PATH = get_data_path("practice.db")
SQL_PATH = get_resource_path("practice.db.sql")
MEDIA_DIR = get_data_path("media")
DATE_FORMAT = "%d.%m.%Y"

ROLE_ADMIN = 1
ROLE_CURATOR = 2
ROLE_TEACHER = 3
ROLE_STUDENT = 4
ROLE_GUEST = 5

PASTEL_YELLOW_BG = "#FFF4CC"
PASTEL_YELLOW_BORDER = "#E6C25A"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        uic.loadUi(get_resource_path("main.ui"), self)
        self.setWindowTitle("Управление практикой — Авторизация")

        self._ensure_icon_and_logo()
        self._ensure_db()

        self.user_id = None
        self.role_id = ROLE_GUEST
        self.user_fio = ""

        self._all_orders = []
        self._all_assignments = []

        self._order_edit_open = False
        self._current_order_id = None

        self._assign_edit_open = False
        self._current_assign_id = None

        self.try_to_auth_btn.clicked.connect(self._try_auth)
        self.login_le.returnPressed.connect(self._try_auth)
        self.pass_le.returnPressed.connect(self._try_auth)
        self.guest_btn.clicked.connect(self._login_as_guest)

        self.logout_btn.clicked.connect(self._logout)
        self.orders_btn.clicked.connect(self._open_orders)
        self.assignments_btn.clicked.connect(self._open_assignments)

        self.orders_back_btn.clicked.connect(self._logout)
        self.add_order_btn.clicked.connect(self._open_order_add)
        self.search_le.textChanged.connect(self._apply_order_filters)
        self.type_filter_cb.currentIndexChanged.connect(self._apply_order_filters)
        self.sort_date_cb.currentIndexChanged.connect(self._apply_order_filters)

        self.order_save_btn.clicked.connect(self._save_order)
        self.order_delete_btn.clicked.connect(self._delete_order)
        self.order_back_btn.clicked.connect(self._back_to_orders)

        self.assignments_back_btn.clicked.connect(self._back_to_orders)
        self.add_assignment_btn.clicked.connect(self._open_assignment_add)
        self.assign_save_btn.clicked.connect(self._save_assignment)
        self.assign_delete_btn.clicked.connect(self._delete_assignment)
        self.assign_back_btn.clicked.connect(self._back_to_assignments)

        self._show_auth_page()

    # ------------------------------------------------------------------
    # Иконка, логотип, БД
    # ------------------------------------------------------------------
    def _ensure_icon_and_logo(self):
        icon_path = get_resource_path("Icon.png")
        if not os.path.isfile(icon_path):
            self._generate_default_icon(icon_path)
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))
            self._set_logo(icon_path)

    @staticmethod
    def _generate_default_icon(path: str):
        """Генерация иконки в пастельно-жёлтой гамме."""
        size = 512
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        p.setBrush(QColor("#FFF4CC"))
        p.setPen(QPen(QColor("#E6C25A"), 12))
        p.drawRoundedRect(24, 24, size - 48, size - 48, 90, 90)

        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor("#E6C25A"), 10))
        p.drawRoundedRect(140, 120, 232, 280, 18, 18)

        p.setPen(QPen(QColor("#E6C25A"), 12))
        for y in (190, 240, 290, 340):
            p.drawLine(180, y, 320 if y != 290 else 270, y)

        p.setBrush(QColor("#E6C25A"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(280, 310, 80, 80)
        p.setPen(QPen(QColor("#FFFFFF"), 10))
        p.drawLine(300, 350, 318, 368)
        p.drawLine(318, 368, 345, 335)

        p.end()
        pix.save(path)

    def _set_logo(self, icon_path: str):
        logo_pix = QPixmap(icon_path)
        if logo_pix.isNull():
            return
        scaled = logo_pix.scaled(
            90,
            90,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        canvas = QPixmap(90, 90)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        x = (90 - scaled.width()) // 2
        y = (90 - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)
        painter.end()
        self.logo_lbl.setPixmap(canvas)

    @staticmethod
    def _ensure_db():
        if os.path.isfile(DB_PATH):
            return
        if os.path.isfile(SQL_PATH):
            with sqlite3.connect(DB_PATH) as conn:
                with open(SQL_PATH, "r", encoding="utf-8") as f:
                    conn.executescript(f.read())

    @staticmethod
    def _get_conn():
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # ------------------------------------------------------------------
    # Даты
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_date(text: str):
        s = text.strip()
        if not s:
            raise ValueError("empty")
        if len(s) >= 10 and s[4] == "-" and s[7] == "-":
            return datetime.strptime(s[:10], "%Y-%m-%d").date()
        return datetime.strptime(s, DATE_FORMAT).date()

    @staticmethod
    def _fmt_date_display(value: str) -> str:
        if not value:
            return ""
        text = str(value).strip()
        if len(text) >= 10 and text[4] == "-" and text[7] == "-":
            text = text[:10]
        for fmt in ("%Y-%m-%d", DATE_FORMAT):
            try:
                return datetime.strptime(text, fmt).strftime(DATE_FORMAT)
            except ValueError:
                continue
        return str(value)

    # ------------------------------------------------------------------
    # Авторизация
    # ------------------------------------------------------------------
    def _show_auth_page(self):
        self.setWindowTitle("Управление практикой — Авторизация")
        self.user_id = None
        self.role_id = ROLE_GUEST
        self.user_fio = ""
        self.login_le.clear()
        self.pass_le.clear()
        self.auth_error_lbl.setText("")
        self.auth_error_lbl.setStyleSheet("")
        self._update_header(False, ROLE_GUEST, "")
        self.stackedWidget.setCurrentWidget(self.page_auth)

    def _try_auth(self):
        login = self.login_le.text().strip()
        password = self.pass_le.text().strip()
        if not login or not password:
            self._show_auth_message("Введите логин и пароль.", True)
            return
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT id_user, role_id, fio FROM users WHERE login=? AND pass=?",
                    (login, password),
                )
                row = cur.fetchone()
        except sqlite3.Error as e:
            self._show_auth_message(f"Ошибка БД: {e}", True)
            return
        if not row:
            self._show_auth_message("Неверный логин или пароль.", True)
            return
        self.user_id, self.role_id, self.user_fio = row
        self._show_auth_message("Пользователь найден в базе данных", False)
        self._update_header(True, self.role_id, self.user_fio)
        self._open_orders()

    def _login_as_guest(self):
        self.user_id = None
        self.role_id = ROLE_GUEST
        self.user_fio = "Гость"
        self._update_header(True, ROLE_GUEST, "Гость")
        self._open_orders()

    def _logout(self):
        self._order_edit_open = False
        self._assign_edit_open = False
        self._current_order_id = None
        self._current_assign_id = None
        self._show_auth_page()

    def _show_auth_message(self, text: str, error: bool):
        color = "red" if error else "green"
        self.auth_error_lbl.setStyleSheet(f"color: {color};")
        self.auth_error_lbl.setText(text)

    def _update_header(self, logged_in: bool, role_id: int, fio: str):
        self.fio_lbl.setText(fio)
        self.fio_lbl.setVisible(logged_in and bool(fio))
        self.logout_btn.setVisible(logged_in)
        self.orders_btn.setVisible(True)

        show_assign = role_id in (ROLE_ADMIN, ROLE_CURATOR, ROLE_TEACHER, ROLE_STUDENT)
        self.assignments_btn.setVisible(show_assign)
        if role_id == ROLE_STUDENT:
            self.assignments_btn.setText("Мои назначения")
        else:
            self.assignments_btn.setText("Назначения на практику")

    # ------------------------------------------------------------------
    # Приказы
    # ------------------------------------------------------------------
    def _open_orders(self):
        self.setWindowTitle("Управление практикой — Приказы о практике")
        self._order_edit_open = False
        self._current_order_id = None

        can_filter = self.role_id in (ROLE_ADMIN, ROLE_CURATOR, ROLE_TEACHER, ROLE_STUDENT)
        self.search_le.setVisible(can_filter)
        self.type_filter_cb.setVisible(can_filter)
        self.sort_date_cb.setVisible(can_filter)
        self.add_order_btn.setVisible(self.role_id == ROLE_ADMIN)

        if can_filter:
            self._init_order_filters()

        self._reload_orders()
        self.stackedWidget.setCurrentWidget(self.page_orders)

    def _init_order_filters(self):
        self.type_filter_cb.blockSignals(True)
        self.type_filter_cb.clear()
        self.type_filter_cb.addItem("Все виды практики", None)
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT id_type, name_type FROM practice_types ORDER BY id_type")
                for tid, tname in cur.fetchall():
                    self.type_filter_cb.addItem(tname, tid)
        except sqlite3.Error:
            pass
        self.type_filter_cb.blockSignals(False)

        self.sort_date_cb.blockSignals(True)
        self.sort_date_cb.clear()
        self.sort_date_cb.addItem("Без сортировки", None)
        self.sort_date_cb.addItem("По дате приказа (возр.)", "asc")
        self.sort_date_cb.addItem("По дате приказа (убыв.)", "desc")
        self.sort_date_cb.blockSignals(False)

    def _reload_orders(self):
        query = """
            SELECT o.id_order, o.order_number, o.order_date,
                   pt.name_type, g.name_group,
                   o.date_start, o.date_end, o.report_date,
                   u.fio, so.name_status, o.status_id,
                   o.type_id
            FROM orders o
            LEFT JOIN practice_types pt ON pt.id_type = o.type_id
            LEFT JOIN groups g ON g.id_group = o.group_id
            LEFT JOIN users u ON u.id_user = o.teacher_id
            LEFT JOIN statuses_order so ON so.id_status = o.status_id
            ORDER BY o.id_order
        """
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(query)
                self._all_orders = cur.fetchall()
        except sqlite3.Error:
            self._all_orders = []
        self._apply_order_filters()

    def _apply_order_filters(self):
        rows = list(self._all_orders)

        if self.role_id in (ROLE_ADMIN, ROLE_CURATOR, ROLE_TEACHER, ROLE_STUDENT):
            text = self.search_le.text().strip().lower()
            type_id = self.type_filter_cb.currentData()
            sort_mode = self.sort_date_cb.currentData()

            if type_id is not None:
                rows = [r for r in rows if r[11] == type_id]

            if text:
                words = text.split()

                def match(row):
                    haystack = " ".join(
                        str(x).lower()
                        for x in (
                            row[1], self._fmt_date_display(row[2]),
                            row[3], row[4],
                            self._fmt_date_display(row[5]),
                            self._fmt_date_display(row[6]),
                            self._fmt_date_display(row[7]),
                            row[8], row[9]
                        )
                        if x
                    )
                    return all(w in haystack for w in words)

                rows = [r for r in rows if match(r)]

            if sort_mode == "asc":
                rows.sort(key=lambda r: r[2])
            elif sort_mode == "desc":
                rows.sort(key=lambda r: r[2], reverse=True)

        self._render_orders(rows)

    @staticmethod
    def _clear_layout(layout):
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.deleteLater()

    def _render_orders(self, rows):
        self._clear_layout(self.orders_scroll_layout)
        for row in rows:
            self.orders_scroll_layout.addWidget(self._build_order_card(row))
        if not rows:
            self.orders_scroll_layout.addStretch(0)

    def _order_bg_color(self, row) -> str:
        """Цвет фона карточки приказа по ТЗ (статусы и сроки)."""
        status_id = row[10]
        date_start = self._parse_date_safe(row[5])
        report_date = self._parse_date_safe(row[7])
        today = datetime.now().date()

        if status_id == 2:
            return "#FF6347"
        if status_id == 3:
            return "#C0C0C0"
        if status_id == 1:
            if report_date and 0 <= (report_date - today).days < 7:
                return "#FFD700"
            if date_start and 0 <= (date_start - today).days < 3:
                return "#87CEEB"
        return PASTEL_YELLOW_BG

    def _parse_date_safe(self, value):
        try:
            return self._parse_date(str(value))
        except Exception:
            return None

    def _build_order_card(self, row) -> QFrame:
        (
            oid, number, odate, ptype, group,
            d_start, d_end, report_d, teacher, status_name,
            status_id, _type_id
        ) = row

        card = QFrame(self.orders_scroll_contents)
        card.setObjectName("orderCard")
        card.setFrameShape(QFrame.Shape.Box)
        card.setFrameShadow(QFrame.Shadow.Raised)

        bg = self._order_bg_color(row)
        card.setStyleSheet(
            f"QFrame#orderCard {{ background-color: {bg}; "
            f"border: 1px solid {PASTEL_YELLOW_BORDER}; border-radius: 6px; }} "
            "QLabel { background-color: transparent; color: #000000; }"
        )

        layout = QHBoxLayout(card)
        text_frame = QFrame(card)
        text_frame.setFrameShape(QFrame.Shape.NoFrame)
        v = QVBoxLayout(text_frame)

        title = QLabel(f"Приказ № {number} от {self._fmt_date_display(odate)}", text_frame)
        f = QFont("Calibri", 12)
        f.setBold(True)
        title.setFont(f)
        title.setWordWrap(True)
        v.addWidget(title)

        lines = (
            f"Вид практики: {ptype or ''} | Группа: {group or ''}",
            f"Период практики: {self._fmt_date_display(d_start)} — {self._fmt_date_display(d_end)}",
            f"Дата сдачи отчёта: {self._fmt_date_display(report_d)}",
            f"Ответственный преподаватель: {teacher or ''}",
            f"Статус: {status_name or ''}",
        )
        for line in lines:
            lbl = QLabel(line, text_frame)
            lbl.setWordWrap(True)
            v.addWidget(lbl)

        layout.addWidget(text_frame)

        if self.role_id == ROLE_ADMIN:
            hint = QLabel("Двойной клик — редактировать", card)
            hint.setStyleSheet("color: #333333; font-style: italic;")
            layout.addWidget(hint)

        card.setProperty("order_id", oid)
        card.mouseDoubleClickEvent = (
            lambda event, order_id=oid: self._on_order_double_click(order_id)
        )
        return card

    def _on_order_double_click(self, order_id: int):
        if self.role_id == ROLE_ADMIN:
            self._open_order_edit(order_id)

    # ------------------------------------------------------------------
    # Форма приказа
    # ------------------------------------------------------------------
    def _load_order_edit_combos(self):
        self.order_type_cb.clear()
        self.order_group_cb.clear()
        self.order_teacher_cb.clear()
        self.order_status_cb.clear()
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT id_type, name_type FROM practice_types ORDER BY id_type")
                for tid, tname in cur.fetchall():
                    self.order_type_cb.addItem(tname, tid)
                cur.execute("SELECT id_group, name_group FROM groups ORDER BY name_group")
                for gid, gname in cur.fetchall():
                    self.order_group_cb.addItem(gname, gid)
                cur.execute("SELECT id_user, fio FROM users WHERE role_id=3 ORDER BY fio")
                for uid, fio in cur.fetchall():
                    self.order_teacher_cb.addItem(fio, uid)
                cur.execute("SELECT id_status, name_status FROM statuses_order ORDER BY id_status")
                for sid, sname in cur.fetchall():
                    self.order_status_cb.addItem(sname, sid)
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить справочники: {e}")

    def _open_order_add(self):
        if self.role_id != ROLE_ADMIN:
            return
        if self._order_edit_open:
            self.stackedWidget.setCurrentWidget(self.page_order_edit)
            return

        self.setWindowTitle("Управление практикой — Добавление приказа")
        self._order_edit_open = True
        self._current_order_id = None

        self.order_edit_title_lbl.setText("Добавление приказа")
        self.order_id_le.setVisible(False)
        self.order_delete_btn.setVisible(False)

        self._load_order_edit_combos()

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT COALESCE(MAX(id_order), 0) + 1 FROM orders")
                next_id = cur.fetchone()[0]
        except sqlite3.Error:
            next_id = 1

        self.order_id_le.setText(str(next_id))
        self.order_number_le.clear()
        today_str = datetime.now().strftime(DATE_FORMAT)
        self.order_date_le.setText(today_str)
        self.order_date_start_le.setText(today_str)
        self.order_date_end_le.setText(today_str)
        self.order_report_date_le.setText(today_str)

        for cb in (
            self.order_type_cb,
            self.order_group_cb,
            self.order_teacher_cb,
            self.order_status_cb,
        ):
            if cb.count() > 0:
                cb.setCurrentIndex(0)

        self.stackedWidget.setCurrentWidget(self.page_order_edit)

    def _open_order_edit(self, order_id: int):
        if self.role_id != ROLE_ADMIN:
            return
        if self._order_edit_open:
            self.stackedWidget.setCurrentWidget(self.page_order_edit)
            return

        self.setWindowTitle("Управление практикой — Редактирование приказа")
        self._order_edit_open = True
        self._current_order_id = order_id

        self.order_edit_title_lbl.setText("Редактирование приказа")
        self.order_id_le.setVisible(True)
        self.order_id_le.setReadOnly(True)
        self.order_delete_btn.setVisible(True)

        self._load_order_edit_combos()

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    """SELECT order_number, order_date, type_id, group_id,
                              date_start, date_end, report_date, teacher_id, status_id
                       FROM orders WHERE id_order=?""",
                    (order_id,),
                )
                row = cur.fetchone()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить приказ: {e}")
            self._order_edit_open = False
            return

        if not row:
            QMessageBox.warning(self, "Не найдено", "Приказ не найден в базе данных.")
            self._order_edit_open = False
            self._open_orders()
            return

        number, odate, type_id, group_id, d_start, d_end, report_d, teacher_id, status_id = row
        self.order_id_le.setText(str(order_id))
        self.order_number_le.setText(number or "")
        self.order_date_le.setText(self._fmt_date_display(odate))
        self.order_date_start_le.setText(self._fmt_date_display(d_start))
        self.order_date_end_le.setText(self._fmt_date_display(d_end))
        self.order_report_date_le.setText(self._fmt_date_display(report_d))

        self._select_combo_data(self.order_type_cb, type_id)
        self._select_combo_data(self.order_group_cb, group_id)
        self._select_combo_data(self.order_teacher_cb, teacher_id)
        self._select_combo_data(self.order_status_cb, status_id)

        self.stackedWidget.setCurrentWidget(self.page_order_edit)

    @staticmethod
    def _select_combo_data(combo, value):
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _save_order(self):
        if self.role_id != ROLE_ADMIN:
            return

        number = self.order_number_le.text().strip()
        if not number:
            QMessageBox.warning(self, "Ошибка ввода", "Введите номер приказа.")
            return

        try:
            order_date = self._parse_date(self.order_date_le.text())
            date_start = self._parse_date(self.order_date_start_le.text())
            date_end = self._parse_date(self.order_date_end_le.text())
            report_date = self._parse_date(self.order_report_date_le.text())
        except ValueError:
            QMessageBox.warning(
                self,
                "Ошибка ввода дат",
                "Все даты должны быть в формате ДД.ММ.ГГГГ (например, 01.06.2025).",
            )
            return

        if date_start < order_date:
            QMessageBox.warning(
                self,
                "Ошибка дат",
                "Дата начала практики не может быть раньше даты приказа.",
            )
            return
        if date_end < date_start:
            QMessageBox.warning(
                self,
                "Ошибка дат",
                "Дата окончания практики не может быть раньше даты начала.",
            )
            return
        if report_date < date_end:
            QMessageBox.warning(
                self,
                "Ошибка дат",
                "Дата сдачи отчёта не может быть раньше даты окончания практики.",
            )
            return

        type_id = self.order_type_cb.currentData()
        group_id = self.order_group_cb.currentData()
        teacher_id = self.order_teacher_cb.currentData()
        status_id = self.order_status_cb.currentData()
        if None in (type_id, group_id, teacher_id, status_id):
            QMessageBox.warning(self, "Ошибка", "Заполните все выпадающие списки.")
            return

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                if self._current_order_id is None:
                    cur.execute("SELECT 1 FROM orders WHERE order_number=?", (number,))
                else:
                    cur.execute(
                        "SELECT 1 FROM orders WHERE order_number=? AND id_order<>?",
                        (number, self._current_order_id),
                    )
                if cur.fetchone():
                    QMessageBox.warning(self, "Ошибка", "Приказ с таким номером уже существует.")
                    return

                if self._current_order_id is None:
                    cur.execute(
                        """INSERT INTO orders
                           (order_number, order_date, type_id, group_id,
                            date_start, date_end, report_date, teacher_id, status_id)
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        (
                            number, order_date.isoformat(), type_id, group_id,
                            date_start.isoformat(), date_end.isoformat(),
                            report_date.isoformat(), teacher_id, status_id
                        ),
                    )
                else:
                    cur.execute(
                        """UPDATE orders SET
                             order_number=?, order_date=?, type_id=?, group_id=?,
                             date_start=?, date_end=?, report_date=?, teacher_id=?, status_id=?
                           WHERE id_order=?""",
                        (
                            number, order_date.isoformat(), type_id, group_id,
                            date_start.isoformat(), date_end.isoformat(),
                            report_date.isoformat(), teacher_id, status_id,
                            self._current_order_id
                        ),
                    )
                conn.commit()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось сохранить приказ: {e}")
            return

        self._order_edit_open = False
        self._current_order_id = None
        self._open_orders()

    def _delete_order(self):
        if self.role_id != ROLE_ADMIN or self._current_order_id is None:
            return
        order_id = self._current_order_id

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT 1 FROM assignments WHERE order_id=?", (order_id,))
                if cur.fetchone():
                    QMessageBox.warning(
                        self,
                        "Удаление запрещено",
                        "По этому приказу уже есть назначения студентов на практику, удалить его нельзя.",
                    )
                    return
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Ошибка проверки назначений: {e}")
            return

        answer = QMessageBox.question(
            self,
            "Подтверждение",
            "Удалить приказ? Действие необратимо.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("DELETE FROM orders WHERE id_order=?", (order_id,))
                conn.commit()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось удалить приказ: {e}")
            return

        self._order_edit_open = False
        self._current_order_id = None
        self._open_orders()

    def _back_to_orders(self):
        self._order_edit_open = False
        self._assign_edit_open = False
        self._current_order_id = None
        self._current_assign_id = None
        self._open_orders()

    # ------------------------------------------------------------------
    # Назначения
    # ------------------------------------------------------------------
    def _open_assignments(self):
        if self.role_id not in (ROLE_ADMIN, ROLE_CURATOR, ROLE_TEACHER, ROLE_STUDENT):
            return
        self.setWindowTitle("Управление практикой — Назначения на практику")
        if self.role_id == ROLE_STUDENT:
            self.assignments_title_lbl.setText("Мои назначения на практику")
        else:
            self.assignments_title_lbl.setText("Назначения на практику")

        self.add_assignment_btn.setVisible(self.role_id == ROLE_ADMIN)
        self._assign_edit_open = False
        self._current_assign_id = None
        self._reload_assignments()
        self.stackedWidget.setCurrentWidget(self.page_assignments)

    def _reload_assignments(self):
        query = """
            SELECT a.id_assign, o.order_number, pt.name_type, g.name_group,
                   st.fio, org.name_org, a.position, sup.fio,
                   sa.name_status, a.date_assigned,
                   a.order_id, a.student_id, a.organization_id,
                   a.supervisor_id, a.status_id
            FROM assignments a
            LEFT JOIN orders o ON o.id_order = a.order_id
            LEFT JOIN practice_types pt ON pt.id_type = o.type_id
            LEFT JOIN groups g ON g.id_group = o.group_id
            LEFT JOIN users st ON st.id_user = a.student_id
            LEFT JOIN organisations org ON org.id_org = a.organization_id
            LEFT JOIN users sup ON sup.id_user = a.supervisor_id
            LEFT JOIN statuses_assignment sa ON sa.id_status = a.status_id
            ORDER BY a.id_assign
        """
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(query)
                rows = cur.fetchall()
        except sqlite3.Error:
            rows = []

        if self.role_id == ROLE_STUDENT and self.user_id is not None:
            rows = [r for r in rows if r[11] == self.user_id]

        self._all_assignments = rows
        self._render_assignments(rows)

    def _render_assignments(self, rows):
        self._clear_layout(self.assignments_scroll_layout)
        for row in rows:
            self.assignments_scroll_layout.addWidget(self._build_assignment_card(row))
        if not rows:
            self.assignments_scroll_layout.addStretch(0)

    def _build_assignment_card(self, row) -> QFrame:
        (
            aid, order_num, ptype, group,
            student_fio, org_name, position, supervisor_fio,
            status_name, date_assigned,
            _order_id, _student_id, _org_id, _sup_id, _status_id
        ) = row

        card = QFrame(self.assignments_scroll_contents)
        card.setObjectName("assignCard")
        card.setFrameShape(QFrame.Shape.Box)
        card.setFrameShadow(QFrame.Shadow.Raised)
        card.setStyleSheet(
            f"QFrame#assignCard {{ background-color: {PASTEL_YELLOW_BG}; "
            f"border: 1px solid {PASTEL_YELLOW_BORDER}; border-radius: 6px; }} "
            "QLabel { background-color: transparent; color: #000000; }"
        )

        layout = QHBoxLayout(card)
        text_frame = QFrame(card)
        text_frame.setFrameShape(QFrame.Shape.NoFrame)
        v = QVBoxLayout(text_frame)

        title = QLabel(
            f"Назначение № {aid} — приказ № {order_num} ({ptype}, {group})",
            text_frame,
        )
        f = QFont("Calibri", 12)
        f.setBold(True)
        title.setFont(f)
        title.setWordWrap(True)
        v.addWidget(title)

        lines = (
            f"Студент: {student_fio or ''}",
            f"Организация: {org_name or ''} | Должность: {position or ''}",
            f"Руководитель от техникума: {supervisor_fio or ''}",
            f"Статус: {status_name or ''} | Дата назначения: {self._fmt_date_display(date_assigned)}",
        )
        for line in lines:
            lbl = QLabel(line, text_frame)
            lbl.setWordWrap(True)
            v.addWidget(lbl)

        layout.addWidget(text_frame)

        if self.role_id == ROLE_ADMIN:
            hint = QLabel("Двойной клик — редактировать", card)
            hint.setStyleSheet("color: #333333; font-style: italic;")
            layout.addWidget(hint)

        card.setProperty("assign_id", aid)
        card.mouseDoubleClickEvent = (
            lambda event, assign_id=aid: self._on_assignment_double_click(assign_id)
        )
        return card

    def _on_assignment_double_click(self, assign_id: int):
        if self.role_id == ROLE_ADMIN:
            self._open_assignment_edit(assign_id)

    # ------------------------------------------------------------------
    # Форма назначения
    # ------------------------------------------------------------------
    def _load_assignment_edit_combos(self):
        self.assign_order_cb.clear()
        self.assign_student_cb.clear()
        self.assign_org_cb.clear()
        self.assign_supervisor_cb.clear()
        self.assign_status_cb.clear()

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    """SELECT o.id_order, o.order_number, pt.name_type, g.name_group
                       FROM orders o
                       LEFT JOIN practice_types pt ON pt.id_type = o.type_id
                       LEFT JOIN groups g ON g.id_group = o.group_id
                       ORDER BY o.id_order"""
                )
                for oid, num, ptype, grp in cur.fetchall():
                    self.assign_order_cb.addItem(f"№ {num} — {ptype} ({grp})", oid)

                cur.execute("SELECT id_user, fio FROM users WHERE role_id=4 ORDER BY fio")
                for uid, fio in cur.fetchall():
                    self.assign_student_cb.addItem(fio, uid)

                cur.execute("SELECT id_org, name_org FROM organisations ORDER BY name_org")
                for oid, org_name in cur.fetchall():
                    self.assign_org_cb.addItem(org_name, oid)

                cur.execute("SELECT id_user, fio FROM users WHERE role_id=3 ORDER BY fio")
                for uid, fio in cur.fetchall():
                    self.assign_supervisor_cb.addItem(fio, uid)

                cur.execute("SELECT id_status, name_status FROM statuses_assignment ORDER BY id_status")
                for sid, sname in cur.fetchall():
                    self.assign_status_cb.addItem(sname, sid)
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить справочники: {e}")

    def _open_assignment_add(self):
        if self.role_id != ROLE_ADMIN:
            return
        if self._assign_edit_open:
            self.stackedWidget.setCurrentWidget(self.page_assignment_edit)
            return

        self.setWindowTitle("Управление практикой — Добавление назначения")
        self._assign_edit_open = True
        self._current_assign_id = None

        self.assign_edit_title_lbl.setText("Добавление назначения")
        self.assign_id_le.setVisible(False)
        self.assign_delete_btn.setVisible(False)

        self._load_assignment_edit_combos()

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT COALESCE(MAX(id_assign), 0) + 1 FROM assignments")
                next_id = cur.fetchone()[0]
        except sqlite3.Error:
            next_id = 1

        self.assign_id_le.setText(str(next_id))
        self.assign_position_le.clear()
        self.assign_date_le.setText(datetime.now().strftime(DATE_FORMAT))

        for cb in (
            self.assign_order_cb,
            self.assign_student_cb,
            self.assign_org_cb,
            self.assign_supervisor_cb,
            self.assign_status_cb,
        ):
            if cb.count() > 0:
                cb.setCurrentIndex(0)

        self.stackedWidget.setCurrentWidget(self.page_assignment_edit)

    def _open_assignment_edit(self, assign_id: int):
        if self.role_id != ROLE_ADMIN:
            return
        if self._assign_edit_open:
            self.stackedWidget.setCurrentWidget(self.page_assignment_edit)
            return

        self.setWindowTitle("Управление практикой — Редактирование назначения")
        self._assign_edit_open = True
        self._current_assign_id = assign_id

        self.assign_edit_title_lbl.setText("Редактирование назначения")
        self.assign_id_le.setVisible(True)
        self.assign_id_le.setReadOnly(True)
        self.assign_delete_btn.setVisible(True)

        self._load_assignment_edit_combos()

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    """SELECT order_id, student_id, organization_id, position,
                              supervisor_id, status_id, date_assigned
                       FROM assignments WHERE id_assign=?""",
                    (assign_id,),
                )
                row = cur.fetchone()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить назначение: {e}")
            self._assign_edit_open = False
            return

        if not row:
            QMessageBox.warning(self, "Не найдено", "Назначение не найдено в базе данных.")
            self._assign_edit_open = False
            self._open_assignments()
            return

        order_id, student_id, org_id, position, sup_id, status_id, date_assigned = row
        self.assign_id_le.setText(str(assign_id))
        self._select_combo_data(self.assign_order_cb, order_id)
        self._select_combo_data(self.assign_student_cb, student_id)
        self._select_combo_data(self.assign_org_cb, org_id)
        self.assign_position_le.setText(position or "")
        self._select_combo_data(self.assign_supervisor_cb, sup_id)
        self._select_combo_data(self.assign_status_cb, status_id)
        self.assign_date_le.setText(self._fmt_date_display(date_assigned))

        self.stackedWidget.setCurrentWidget(self.page_assignment_edit)

    def _save_assignment(self):
        if self.role_id != ROLE_ADMIN:
            return

        position = self.assign_position_le.text().strip()
        if not position:
            QMessageBox.warning(self, "Ошибка ввода", "Введите должность.")
            return

        try:
            date_assigned = self._parse_date(self.assign_date_le.text())
        except ValueError:
            QMessageBox.warning(
                self,
                "Ошибка ввода даты",
                "Дата назначения должна быть в формате ДД.ММ.ГГГГ.",
            )
            return

        order_id = self.assign_order_cb.currentData()
        student_id = self.assign_student_cb.currentData()
        org_id = self.assign_org_cb.currentData()
        sup_id = self.assign_supervisor_cb.currentData()
        status_id = self.assign_status_cb.currentData()

        if None in (order_id, student_id, org_id, sup_id, status_id):
            QMessageBox.warning(self, "Ошибка", "Заполните все выпадающие списки.")
            return

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                if self._current_assign_id is None:
                    cur.execute(
                        """INSERT INTO assignments
                           (order_id, student_id, organization_id, position,
                            supervisor_id, status_id, date_assigned)
                           VALUES (?,?,?,?,?,?,?)""",
                        (
                            order_id, student_id, org_id, position,
                            sup_id, status_id, date_assigned.isoformat()
                        ),
                    )
                else:
                    cur.execute(
                        """UPDATE assignments SET
                             order_id=?, student_id=?, organization_id=?, position=?,
                             supervisor_id=?, status_id=?, date_assigned=?
                           WHERE id_assign=?""",
                        (
                            order_id, student_id, org_id, position,
                            sup_id, status_id, date_assigned.isoformat(),
                            self._current_assign_id
                        ),
                    )
                conn.commit()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось сохранить назначение: {e}")
            return

        self._assign_edit_open = False
        self._current_assign_id = None
        self._open_assignments()

    def _delete_assignment(self):
        if self.role_id != ROLE_ADMIN or self._current_assign_id is None:
            return

        answer = QMessageBox.question(
            self,
            "Подтверждение",
            "Удалить назначение? Действие необратимо.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("DELETE FROM assignments WHERE id_assign=?", (self._current_assign_id,))
                conn.commit()
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось удалить назначение: {e}")
            return

        self._assign_edit_open = False
        self._current_assign_id = None
        self._open_assignments()

    def _back_to_assignments(self):
        self._assign_edit_open = False
        self._current_assign_id = None
        self._open_assignments()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Calibri", 12))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()