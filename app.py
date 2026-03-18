import sys
import pyperclip
import os
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, 
                             QHBoxLayout, QWidget, QPushButton, 
                             QLabel, QScrollArea, QFrame,
                             QMessageBox, QInputDialog)
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import QMouseEvent

# Загружаем данные из data.py
from data import menu_data, category_names

# Для горячих клавиш используем pynput
from pynput import keyboard as pynput_keyboard

class MenuWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kamufer")
        self.setMinimumSize(400, 500)
        self.resize(550, 700)
        
        # Для перетаскивания окна
        self.drag_position = None
        self.dragging = False
        
        # Для изменения размера
        self.resizing = False
        self.resize_start_pos = None
        self.resize_start_size = None
        
        # Настройки окна
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint
        )
        
        # Прозрачность
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # Главный виджет
        main_widget = QWidget()
        main_widget.setObjectName("main_widget")
        main_widget.setStyleSheet("""
            #main_widget {
                background-color: rgba(20, 20, 30, 0.98);
                border: 2px solid #7B68EE;
                border-radius: 15px;
            }
            QLabel {
                color: #E0E0E0;
                font-size: 14px;
            }
            QPushButton {
                background-color: #2A2A3A;
                color: #FFFFFF;
                border: 1px solid #7B68EE;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
                text-align: left;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3A3A4A;
                border-color: #9B89FF;
            }
            QPushButton:pressed {
                background-color: #7B68EE;
                color: white;
            }
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)
        
        self.setCentralWidget(main_widget)
        
        # Layout
        layout = QVBoxLayout(main_widget)
        layout.setContentsMargins(10, 5, 10, 10)
        layout.setSpacing(8)
        
        # Верхняя панель
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(5, 5, 5, 5)
        
        # Иконка и название
        title = QLabel("📋 Kamufer")
        title.setStyleSheet("font-size: 16px; color: #7B68EE; font-weight: bold; padding: 3px;")
        top_layout.addWidget(title)
        
        top_layout.addStretch()
        
        # Кнопка закрытия
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(30, 30)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF4444;
                border: none;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
                padding: 0px;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #FF6666;
            }
        """)
        close_btn.clicked.connect(self.hide)
        top_layout.addWidget(close_btn)
        
        layout.addLayout(top_layout)
        
        # Панель управления
        control_layout = QHBoxLayout()
        
        # Кнопка добавления элемента
        add_item_btn = QPushButton("➕ Добавить элемент")
        add_item_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                border: none;
                font-weight: bold;
                text-align: center;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #66BB6A;
            }
        """)
        add_item_btn.clicked.connect(self.show_add_dialog_with_number)
        control_layout.addWidget(add_item_btn)
        
        # Кнопка добавления категории
        add_cat_btn = QPushButton("📁 Новая категория")
        add_cat_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                border: none;
                font-weight: bold;
                text-align: center;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #FFB74D;
            }
        """)
        add_cat_btn.clicked.connect(self.add_category_with_number)
        control_layout.addWidget(add_cat_btn)
        
        layout.addLayout(control_layout)
        
        # Подсказка
        hint_label = QLabel("⌨️ Ввод: номер категории → номер элемента (например: 1 → 10)")
        hint_label.setStyleSheet("color: #FFD700; font-size: 11px; padding: 5px; background-color: #1A1A2A; border-radius: 3px;")
        hint_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint_label)
        
        # Тонкий разделитель
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet("background-color: #7B68EE; max-height: 1px;")
        layout.addWidget(separator)
        
        # Создаем область прокрутки для категорий
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background-color: #2A2A3A;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: #7B68EE;
                border-radius: 4px;
            }
        """)
        
        # Виджет для содержимого прокрутки
        scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout(scroll_widget)
        self.scroll_layout.setSpacing(10)
        self.scroll_layout.setContentsMargins(5, 5, 5, 5)
        
        # Добавляем категории
        self.create_categories()
        
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        # Таймер для автоматического закрытия
        self.close_timer = QTimer()
        self.close_timer.setSingleShot(True)
        self.close_timer.timeout.connect(self.hide)
        self.reset_close_timer()
        
        # Переменные для хранения состояния выбора
        self.selected_category = None
        self.input_buffer = ""
        
    def mousePressEvent(self, event: QMouseEvent):
        """Обработка нажатия мыши для перетаскивания и изменения размера"""
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            if pos.x() > self.width() - 20 and pos.y() > self.height() - 20:
                self.resizing = True
                self.resize_start_pos = event.globalPos()
                self.resize_start_size = self.size()
                self.setCursor(Qt.SizeFDiagCursor)
                event.accept()
                return
            else:
                self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
                self.dragging = True
                self.setCursor(Qt.ClosedHandCursor)
                event.accept()
                return
        self.reset_close_timer()
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event: QMouseEvent):
        """Обработка движения мыши"""
        if self.resizing and self.resize_start_pos and self.resize_start_size:
            delta = event.globalPos() - self.resize_start_pos
            new_width = max(self.minimumWidth(), self.resize_start_size.width() + delta.x())
            new_height = max(self.minimumHeight(), self.resize_start_size.height() + delta.y())
            self.resize(new_width, new_height)
            event.accept()
        elif self.dragging and self.drag_position is not None:
            self.move(event.globalPos() - self.drag_position)
            event.accept()
        else:
            pos = event.pos()
            if pos.x() > self.width() - 20 and pos.y() > self.height() - 20:
                self.setCursor(Qt.SizeFDiagCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
            super().mouseMoveEvent(event)
            
    def mouseReleaseEvent(self, event: QMouseEvent):
        """Окончание перемещения или изменения размера"""
        if self.resizing:
            self.resizing = False
            self.setCursor(Qt.ArrowCursor)
            event.accept()
        elif self.dragging:
            self.dragging = False
            self.setCursor(Qt.ArrowCursor)
            event.accept()
        else:
            super().mouseReleaseEvent(event)
        
    def reset_close_timer(self):
        """Сброс таймера закрытия"""
        self.close_timer.start(60000)
        
    def create_categories(self):
        """Создание всех категорий"""
        for i in reversed(range(self.scroll_layout.count())): 
            item = self.scroll_layout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()
        
        self.category_buttons = {}
        self.category_items = {}
        self.occupied_numbers = {}
        
        # Получаем отсортированный список ключей
        sorted_keys = sorted([int(k) for k in category_names.keys()])
        
        # Создаем новый словарь с перенумерованными категориями
        new_category_names = {}
        new_menu_data = {}
        
        for new_num, old_key in enumerate(sorted_keys, 1):
            old_key_str = str(old_key)
            new_key_str = str(new_num)
            
            # Сохраняем данные с новым номером
            new_category_names[new_key_str] = category_names[old_key_str]
            new_menu_data[new_key_str] = menu_data[old_key_str]
        
        # Очищаем и обновляем словари
        category_names.clear()
        category_names.update(new_category_names)
        menu_data.clear()
        menu_data.update(new_menu_data)
        
        # Сохраняем изменения в файл
        self.save_data()
        
        # Отображаем категории
        for cat_key in sorted(category_names.keys(), key=int):
            cat_name = category_names[cat_key]
            if cat_key in menu_data and menu_data[cat_key]:
                self.add_category_to_layout(cat_key, cat_name, menu_data[cat_key])
                
        self.scroll_layout.addStretch()
        
    def add_category_to_layout(self, cat_key, cat_name, items):
        """Добавление одной категории в layout"""
        # Контейнер категории
        cat_frame = QFrame()
        cat_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(35, 35, 45, 0.95);
                border-radius: 8px;
                padding: 8px;
                border: 1px solid #3A3A4A;
            }
        """)
        cat_layout = QVBoxLayout(cat_frame)
        cat_layout.setSpacing(5)
        
        # Заголовок категории с цифрой
        header_layout = QHBoxLayout()
        
        occupied = set(range(1, len(items) + 1))
        self.occupied_numbers[cat_key] = occupied
        
        cat_title = QLabel(f" [{cat_key}] {cat_name}")
        cat_title.setStyleSheet("""
            font-size: 16px; 
            font-weight: bold; 
            color: #7B68EE; 
            padding: 5px;
            background-color: #1A1A2A;
            border-radius: 4px;
        """)
        header_layout.addWidget(cat_title)
        
        header_layout.addStretch()
        
        # Кнопка удаления категории (только если не 1-я)
        if cat_key != "1":
            del_cat_btn = QPushButton("🗑️")
            del_cat_btn.setFixedSize(28, 28)
            del_cat_btn.setToolTip("Удалить категорию")
            del_cat_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FF4444;
                    border: none;
                    border-radius: 4px;
                    font-size: 14px;
                    padding: 0px;
                }
                QPushButton:hover {
                    background-color: #FF6666;
                }
            """)
            del_cat_btn.clicked.connect(lambda checked, k=cat_key: self.delete_category(k))
            header_layout.addWidget(del_cat_btn)
        
        cat_layout.addLayout(header_layout)
        
        # Список элементов
        item_buttons = []
        self.category_items[cat_key] = {}
        
        for i, (value, comment) in enumerate(items, 1):
            if value:
                item_container = QFrame()
                item_container.setStyleSheet("""
                    QFrame {
                        background-color: #252535;
                        border-radius: 6px;
                        padding: 3px;
                    }
                """)
                item_layout = QVBoxLayout(item_container)
                item_layout.setSpacing(2)
                
                # Строка с номером и значением
                row = QHBoxLayout()
                
                # Номер элемента
                number_label = QLabel(f"{i}.")
                number_label.setFixedWidth(35)
                number_label.setStyleSheet("""
                    color: #FFD700; 
                    font-weight: bold; 
                    font-size: 14px;
                """)
                row.addWidget(number_label)
                
                value_btn = QPushButton(value)
                value_btn.setToolTip(comment if comment else "")
                value_btn.clicked.connect(lambda checked, v=value: self.copy_to_clipboard(v))
                value_btn.setStyleSheet("""
                    QPushButton {
                        text-align: left;
                        padding: 6px;
                        font-family: monospace;
                        font-size: 12px;
                    }
                """)
                row.addWidget(value_btn)
                
                # Кнопка редактирования
                edit_btn = QPushButton("✎")
                edit_btn.setFixedSize(28, 28)
                edit_btn.setToolTip("Ред.")
                edit_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #FF9800;
                        border: none;
                        border-radius: 4px;
                        font-size: 14px;
                        padding: 0px;
                    }
                    QPushButton:hover {
                        background-color: #FFB74D;
                    }
                """)
                edit_btn.clicked.connect(lambda checked, k=cat_key, idx=i-1, v=value, c=comment: 
                                        self.edit_item(k, idx, v, c))
                row.addWidget(edit_btn)
                
                # Кнопка удаления элемента
                delete_btn = QPushButton("✕")
                delete_btn.setFixedSize(28, 28)
                delete_btn.setToolTip("Удалить элемент")
                delete_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #FF4444;
                        border: none;
                        border-radius: 4px;
                        font-size: 14px;
                        padding: 0px;
                    }
                    QPushButton:hover {
                        background-color: #FF6666;
                    }
                """)
                delete_btn.clicked.connect(lambda checked, k=cat_key, idx=i-1, v=value: 
                                          self.delete_item(k, idx, v))
                row.addWidget(delete_btn)
                
                item_layout.addLayout(row)
                
                if comment:
                    comment_label = QLabel(f"💬 {comment}")
                    comment_label.setStyleSheet("""
                        color: #B0B0B0; 
                        font-size: 10px; 
                        padding-left: 40px;
                    """)
                    item_layout.addWidget(comment_label)
                
                cat_layout.addWidget(item_container)
                item_buttons.append((i, value_btn))
                self.category_items[cat_key][i] = value_btn
        
        self.category_buttons[cat_key] = item_buttons
        self.scroll_layout.addWidget(cat_frame)
        
    def delete_item(self, cat_key, item_idx, value):
        """Удаление элемента"""
        reply = QMessageBox.question(self, "Удаление", 
                                    f"Удалить элемент '{value}'?",
                                    QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # Удаляем элемент
            menu_data[cat_key].pop(item_idx)
            self.save_data()
            self.refresh_window()
        
    def show_add_dialog_with_number(self):
        """Диалог добавления нового элемента с выбором номера"""
        categories = list(category_names.values())
        cat_keys = list(category_names.keys())
        
        cat_name, ok = QInputDialog.getItem(self, "Выбор категории", 
                                           "Категория:", categories, 0, False)
        if ok and cat_name:
            cat_key = cat_keys[categories.index(cat_name)]
            
            # Показываем занятые и свободные номера
            current_items = menu_data[cat_key]
            occupied = set(range(1, len(current_items) + 1))
            
            free_numbers = []
            for i in range(1, max(occupied) + 2 if occupied else 2):
                if i not in occupied:
                    free_numbers.append(str(i))
            
            free_hint = f"Свободные номера: {', '.join(free_numbers[:5])}"
            if len(free_numbers) > 5:
                free_hint += f" и ещё {len(free_numbers)-5}"
            
            # Спрашиваем номер
            number, ok = QInputDialog.getInt(self, "Выбор номера элемента", 
                                            f"{free_hint}\n\nВведите номер для нового элемента:", 
                                            1, 1, 999)
            
            if ok:
                # Проверяем, занят ли номер
                if number <= len(current_items):
                    current_value = current_items[number-1][0]
                    reply = QMessageBox.question(self, "Номер занят", 
                                                f"Номер {number} уже используется для:\n'{current_value}'\n\nЗаменить его?",
                                                QMessageBox.Yes | QMessageBox.No)
                    
                    if reply != QMessageBox.Yes:
                        return
                
                # Вводим значение
                value, ok = QInputDialog.getText(self, "Новое значение", 
                                                "Текст для копирования:")
                if ok and value:
                    comment, ok = QInputDialog.getText(self, "Комментарий", 
                                                      "Подсказка:")
                    if ok:
                        # Добавляем на указанную позицию
                        if number <= len(current_items):
                            # Замена
                            current_items[number-1] = (value, comment)
                        else:
                            # Добавление в конец
                            while len(current_items) < number - 1:
                                current_items.append(("", ""))
                            current_items.insert(number-1, (value, comment))
                        
                        self.save_data()
                        self.refresh_window()
        
    def add_category_with_number(self):
        """Добавление новой категории с выбором номера"""
        # Получаем все существующие номера
        existing = [int(k) for k in category_names.keys()]
        
        # Показываем свободные номера
        free_numbers = []
        for i in range(1, max(existing) + 2):
            if i not in existing:
                free_numbers.append(str(i))
        
        free_hint = f"Свободные номера: {', '.join(free_numbers[:5])}"
        if len(free_numbers) > 5:
            free_hint += f" и ещё {len(free_numbers)-5}"
        
        # Спрашиваем номер
        number, ok = QInputDialog.getInt(self, "Выбор номера категории", 
                                        f"{free_hint}\n\nВведите номер для новой категории:", 
                                        1, 1, 999)
        
        if ok:
            # Проверяем, занят ли номер
            if str(number) in category_names:
                reply = QMessageBox.question(self, "Номер занят", 
                                            f"Категория с номером {number} уже существует.\n\n"
                                            "Заменить её?",
                                            QMessageBox.Yes | QMessageBox.No)
                
                if reply != QMessageBox.Yes:
                    return
            
            # Вводим название
            name, ok = QInputDialog.getText(self, "Новая категория", 
                                           "Введите название категории:")
            if ok and name:
                # Добавляем категорию
                category_names[str(number)] = name
                
                # Если замена, спрашиваем про элементы
                if str(number) in menu_data:
                    reply = QMessageBox.question(self, "Элементы", 
                                                "Сохранить существующие элементы в категории?",
                                                QMessageBox.Yes | QMessageBox.No)
                    if reply != QMessageBox.Yes:
                        menu_data[str(number)] = []
                else:
                    menu_data[str(number)] = []
                
                self.save_data()
                self.refresh_window()
        
    def delete_category(self, cat_key):
        """Удаление категории"""
        if cat_key == "1":
            QMessageBox.information(self, "Информация", "Первую категорию нельзя удалить")
            return
            
        reply = QMessageBox.question(self, "Удаление категории", 
                                    f"Удалить категорию '{category_names[cat_key]}'?\n\n"
                                    "Все элементы внутри будут удалены!",
                                    QMessageBox.Yes | QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            # Удаляем категорию
            del category_names[cat_key]
            del menu_data[cat_key]
            
            # Сохраняем и обновляем
            self.save_data()
            self.refresh_window()
        
    def copy_to_clipboard(self, text):
        """Копирование текста в буфер обмена"""
        pyperclip.copy(text)
        self.hide()
        
    def edit_item(self, cat_key, item_idx, old_value, old_comment):
        """Редактирование элемента"""
        new_value, ok = QInputDialog.getText(self, "Редактирование", 
                                            "Измените текст:", 
                                            text=old_value)
        if ok:
            new_comment, ok = QInputDialog.getText(self, "Редактирование комментария", 
                                                  "Измените комментарий:", 
                                                  text=old_comment)
            if ok:
                menu_data[cat_key][item_idx] = (new_value, new_comment)
                self.save_data()
                self.refresh_window()
                
    def save_data(self):
        """Сохранение данных в файл с полным путём"""
        try:
            # Используем полный путь к файлу
            file_path = os.path.expanduser('~/kamufer/data.py')
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("# Kamufer - данные\n\n")
                f.write("menu_data = {\n")
                for key in sorted(menu_data.keys(), key=int):
                    items = menu_data[key]
                    f.write(f'    "{key}": [\n')
                    for value, comment in items:
                        # Экранируем кавычки в строках
                        value_escaped = value.replace('"', '\\"')
                        comment_escaped = comment.replace('"', '\\"')
                        f.write(f'        ("{value_escaped}", "{comment_escaped}"),\n')
                    f.write('    ],\n')
                f.write("}\n\n")
                f.write("category_names = {\n")
                for key in sorted(category_names.keys(), key=int):
                    name_escaped = category_names[key].replace('"', '\\"')
                    f.write(f'    "{key}": "{name_escaped}",\n')
                f.write("}\n")
            
            # Создаём резервную копию при каждом сохранении
            backup_path = os.path.expanduser('~/kamufer/data.py.backup')
            with open(backup_path, 'w', encoding='utf-8') as f:
                f.write("# Kamufer - данные (BACKUP)\n\n")
                f.write(f"# Создано: {datetime.now()}\n\n")
                f.write(f"menu_data = {menu_data}\n\n")
                f.write(f"category_names = {category_names}\n")
            
            print(f"✅ Данные сохранены в {file_path}")
        except Exception as e:
            print(f"❌ Ошибка сохранения: {e}")
            
    def refresh_window(self):
        """Обновление окна"""
        self.create_categories()
        
    def keyPressEvent(self, event):
        """Обработка нажатий клавиш"""
        self.reset_close_timer()
        
        key = event.text()
        
        if key.isdigit():
            self.input_buffer += key
            
            if self.selected_category is None:
                if self.input_buffer in self.category_items:
                    self.selected_category = self.input_buffer
                    self.input_buffer = ""
                    self.show_temp_message(f"Категория {self.selected_category}. Введите номер элемента:")
            else:
                QTimer.singleShot(300, self.process_item_selection)
                    
    def process_item_selection(self):
        """Обработка выбора элемента"""
        if not self.input_buffer or not self.selected_category:
            return
            
        try:
            item_num = int(self.input_buffer)
            cat_key = self.selected_category
            
            if cat_key in self.category_items and item_num in self.category_items[cat_key]:
                self.category_items[cat_key][item_num].click()
                self.selected_category = None
                self.input_buffer = ""
        except ValueError:
            pass
            
    def show_temp_message(self, message):
        """Показать временное сообщение"""
        for child in self.findChildren(QLabel):
            if "⌨️" in child.text():
                old_text = child.text()
                child.setText(f"ℹ️ {message}")
                QTimer.singleShot(2000, lambda: child.setText(old_text))
                break

def main():
    app = QApplication(sys.argv)
    window = MenuWindow()
    
    def show_window():
        window.selected_category = None
        window.input_buffer = ""
        window.show()
        window.activateWindow()
        window.raise_()
        window.reset_close_timer()
    
    def run_hotkey_listener():
        with pynput_keyboard.GlobalHotKeys({
            '<ctrl>+<alt>+v': show_window}) as listener:
            listener.join()
    
    import threading
    hotkey_thread = threading.Thread(target=run_hotkey_listener, daemon=True)
    hotkey_thread.start()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
