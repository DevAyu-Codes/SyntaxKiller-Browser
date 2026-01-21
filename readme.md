# SyntaxKiller Browser

A lightweight, modern web browser built with Python and PyQt5.

## Features
* **Tabbed Browsing:** Open multiple websites simultaneously.
* **Incognito Mode:** Browse privately without saving history (marked with 🕵️).
* **Smart Search:** Automatically detects if you are typing a URL or a Google search query.
* **History & Downloads:** Persistent history log and integrated download manager.
* **Custom Settings:** Set your homepage and enjoy a clean, modern Light Mode interface.
* **Privacy Focused:** "View Page Source" disabled by default in context menus.

---

## 🛠️ Installation & Setup

### 1. Prerequisites
Ensure you have **Python 3.6+** installed on your system.

### 2. Install Dependencies
Open your terminal or command prompt and run the commands for your operating system.

#### 🪟 Windows
```bash
pip install -r requirements.txt
```

#### 🐧 Linux (Ubuntu / Debian / Mint)
On Ubuntu, it is highly recommended to use the system package manager for Qt WebEngine to avoid missing libraries.
```bash
sudo apt update
sudo apt install python3-pyqt5 python3-pyqt5.qtwebengine
pip install -r requirements.txt
```

#### 🎩 Linux (Fedora / Red Hat)
Fedora requires the system-level WebEngine package.
```bash
sudo dnf install python3-pyqt5-webengine
pip install -r requirements.txt
```

#### 🍎 macOS
```bash
pip3 install -r requirements.txt
```

---

## 🚀 How to Run

Navigate to the folder where you saved the code and run the main script.

**Windows:**
```bash
python main.py
```

**Linux (Ubuntu/Fedora) & macOS:**
```bash
python3 main.py
```

### ⚠️ Troubleshooting on Linux (Wayland)
If you are using a modern Linux distro (like Fedora or Ubuntu 22.04+) and the app crashes or shows a black screen, you need to force it to use Wayland.

Run this command instead:
```bash
export QT_QPA_PLATFORM=wayland
python3 main.py
```

---

## 📂 Project Structure

* `main.py`: The core browser source code.
* `requirements.txt`: List of Python libraries required.
* `README.md`: Documentation.

## ❤️ Credits
Made with ❤️ by [DevAyu](https://github.com/DevAyu-Codes).