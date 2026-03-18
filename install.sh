#!/bin/bash
echo "====================================="
echo "    УСТАНОВКА KAMUFER"
echo "====================================="
echo ""

# Проверяем, что мы в правильной папке
if [ ! -f "app.py" ]; then
    echo "❌ Ошибка: файл app.py не найден!"
    echo "Запусти install.sh из папки с программой"
    exit 1
fi

echo "📦 Создаю виртуальное окружение..."
python3 -m venv venv --system-site-packages

echo "📚 Устанавливаю библиотеки..."
source venv/bin/activate
pip install --upgrade pip
pip install pyperclip pynput pyqt5 --break-system-packages

echo "⚙️ Настраиваю автозагрузку..."
# Получаем текущую папку
CURRENT_DIR=$(pwd)

# Создаем файл автозагрузки
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/kamufer.desktop << EOF
[Desktop Entry]
Type=Application
Name=Kamufer
Exec=$CURRENT_DIR/venv/bin/python $CURRENT_DIR/app.py
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
EOF

echo ""
echo "✅ УСТАНОВКА ЗАВЕРШЕНА!"
echo "====================================="
echo ""
echo "🚀 Чтобы запустить сейчас:"
echo "   python3 app.py"
echo ""
echo "🔑 Горячая клавиша: Ctrl + Alt + V"
echo ""
echo "📌 Программа будет запускаться автоматически"
echo "   при каждом входе в систему"
echo "====================================="
