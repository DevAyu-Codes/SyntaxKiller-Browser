import sys
import os
import urllib.parse
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage, QWebEngineProfile, QWebEngineSettings

# 1. Custom View to remove "View Source" from right-click menu
class SyntaxKillerView(QWebEngineView):
    def contextMenuEvent(self, event):
        # Create the standard right-click menu
        menu = self.page().createStandardContextMenu()
        
        # Find and remove the "View Page Source" action
        view_source_action = self.page().action(QWebEnginePage.ViewSource)
        if view_source_action:
            menu.removeAction(view_source_action)
            
        # Show the menu
        menu.exec_(event.globalPos())

# 2. Custom Page to handle internal actions (Settings/History)
class SyntaxKillerPage(QWebEnginePage):
    def __init__(self, profile, parent, browser_ref):
        super().__init__(profile, parent)
        self.browser_ref = browser_ref

    def acceptNavigationRequest(self, url, _type, isMainFrame):
        url_str = url.toString()
        if url.scheme() == "action":
            self.browser_ref.handle_settings_save(url_str)
            return False 
        return super().acceptNavigationRequest(url, _type, isMainFrame)

class Browser(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.settings = QSettings("SyntaxKiller", "BrowserApp")
        self.homepage = self.settings.value("homepage", "https://ayu-page-for-browser.vercel.app/")
        
        # History & Downloads Data
        self.history_list = self.settings.value("history", [])
        if not isinstance(self.history_list, list): self.history_list = []
        self.downloaded_files = [] 
            
        self.setWindowTitle("SyntaxKiller Browser")
        self.resize(1200, 800)

        # UI Setup
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.tab_changed)

        self.nav_bar = QHBoxLayout()
        self.nav_bar.setContentsMargins(15, 10, 15, 10)
        self.nav_bar.setSpacing(10)

        self.back_btn = self.create_nav_btn(" < ", lambda: self.current_browser().back())
        self.forward_btn = self.create_nav_btn(" > ", lambda: self.current_browser().forward())
        self.reload_btn = self.create_nav_btn(" ↻ ", lambda: self.current_browser().reload())
        
        self.url_bar = QLineEdit()
        self.url_bar.setFixedHeight(38)
        self.url_bar.setPlaceholderText("Search or enter URL...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)

        self.add_tab_btn = self.create_nav_btn(" + ", lambda: self.add_new_tab())
        self.menu_btn = self.create_nav_btn(" ≡ ", None)
        self.setup_menu()

        self.nav_bar.addWidget(self.back_btn)
        self.nav_bar.addWidget(self.forward_btn)
        self.nav_bar.addWidget(self.reload_btn)
        self.nav_bar.addWidget(self.url_bar)
        self.nav_bar.addWidget(self.add_tab_btn)
        self.nav_bar.addWidget(self.menu_btn)

        self.layout.addLayout(self.nav_bar)
        self.layout.addWidget(self.tabs)

        # Connect Default Profile Download Signal ONCE
        QWebEngineProfile.defaultProfile().downloadRequested.connect(self.handle_download)

        self.add_new_tab(QUrl(self.homepage), "Home")
        self.apply_theme() # Always applies Light Mode now

    def create_nav_btn(self, text, func):
        btn = QPushButton(text)
        btn.setFixedSize(38, 38)
        btn.setCursor(Qt.PointingHandCursor)
        if func: btn.clicked.connect(func)
        return btn

    def setup_menu(self):
        menu = QMenu(self)
        menu.addAction("New Tab", lambda: self.add_new_tab())
        menu.addAction("New Incognito Tab", self.open_incognito)
        menu.addSeparator()
        menu.addAction("History", self.show_history_page)
        menu.addAction("Downloads", self.show_downloads_page)
        menu.addAction("Settings", self.show_settings_page)
        menu.addSeparator()
        menu.addAction("Clear History", self.clear_history)
        self.menu_btn.setMenu(menu)

    def add_new_tab(self, qurl=None, label="New Tab", incognito=False):
        if qurl is None: qurl = QUrl(self.homepage)
        
        # Use our custom View class to control the context menu
        browser = SyntaxKillerView()
        browser.setProperty("is_incognito", incognito)
        
        if incognito:
            profile = QWebEngineProfile("", browser)
            profile.downloadRequested.connect(self.handle_download)
            label = "🕵️ Incognito"
        else:
            profile = QWebEngineProfile.defaultProfile()
            browser.settings().setAttribute(QWebEngineSettings.PluginsEnabled, True)
            browser.settings().setAttribute(QWebEngineSettings.JavascriptEnabled, True)
            browser.settings().setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
            browser.settings().setAttribute(QWebEngineSettings.LocalStorageEnabled, True)
        
        page = SyntaxKillerPage(profile, browser, self)
        browser.setPage(page)

        browser.setUrl(qurl)
        i = self.tabs.addTab(browser, label)
        self.tabs.setCurrentIndex(i)

        browser.urlChanged.connect(lambda qurl, b=browser: self.update_urlbar(qurl, b))
        browser.loadFinished.connect(lambda _, b=browser: self.update_tab_title(b))
        if not incognito:
            browser.urlChanged.connect(self.save_to_history)

    def handle_download(self, download):
        suggested_name = download.suggestedFileName()
        path, _ = QFileDialog.getSaveFileName(self, "Save File", suggested_name)
        if path:
            download.setPath(path)
            download.accept()
            # Add to internal download list
            self.downloaded_files.append(f"{suggested_name} <span style='color:gray; font-size:0.8em'>({path})</span>")
            self.show_custom_message("Download Started", f"Saving {suggested_name}...")

    def show_custom_message(self, title, message):
        msg = QMessageBox(self)
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.setStyleSheet(self.styleSheet())
        msg.exec_()

    def update_tab_title(self, browser):
        index = self.tabs.indexOf(browser)
        title = browser.page().title()
        if len(title) > 20: title = title[:20] + "..."
        prefix = "🕵️ " if browser.property("is_incognito") else ""
        self.tabs.setTabText(index, f"{prefix}{title}")

    def current_browser(self):
        return self.tabs.currentWidget()

    def navigate_to_url(self):
        text = self.url_bar.text().strip()
        if "." in text and " " not in text:
            url = QUrl(text if text.startswith("http") else "https://" + text)
        else:
            url = QUrl(f"https://www.google.com/search?q={text}")
        self.current_browser().setUrl(url)

    def save_to_history(self, q):
        if self.history_list is None: self.history_list = []
        url = q.toString()
        if "browser://" not in url and "action://" not in url and not url.startswith("data:") and len(url) < 200:
            if url not in self.history_list:
                self.history_list.append(url)
                self.settings.setValue("history", self.history_list)

    def get_internal_css(self):
        # Always Light Mode Styling
        bg = "#f9f9f9"
        color = "#333333"
        card_bg = "#ffffff"
        border = "#e0e0e0"
        
        return f"""
            <style>
                body {{ font-family: 'Segoe UI', sans-serif; background: {bg}; color: {color}; text-align: center; padding: 50px; }}
                .container {{ max-width: 600px; margin: auto; background: {card_bg}; padding: 40px; border-radius: 20px; border: 1px solid {border}; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }}
                h1 {{ font-weight: 300; margin-bottom: 30px; color: #222; }}
                input {{ width: 100%; padding: 12px; border-radius: 8px; border: 1px solid #ccc; background: #fff; color: #333; margin-bottom: 20px; }}
                .btn {{ background: #0078d7; color: white; border: none; padding: 12px; border-radius: 8px; cursor: pointer; width: 100%; font-weight: 600; font-size: 14px; }}
                .btn:hover {{ background: #005a9e; }}
                ul {{ list-style: none; padding: 0; text-align: left; }}
                li {{ padding: 15px; border-bottom: 1px solid {border}; word-break: break-all; }}
                a {{ color: #0078d7; text-decoration: none; }}
                footer {{ margin-top: 40px; font-size: 0.8em; opacity: 0.6; }}
            </style>
        """

    def show_history_page(self):
        if not self.history_list: self.history_list = []
        items = "".join([f"<li><a href='{u}'>{u}</a></li>" for u in reversed(self.history_list)])
        html = f"<html>{self.get_internal_css()}<body><div class='container'><h1>History</h1><ul>{items}</ul></div></body></html>"
        self.create_internal_tab(html, "History")

    def show_downloads_page(self):
        if not self.downloaded_files:
            content = "<p style='opacity:0.6'>No files downloaded in this session.</p>"
        else:
            content = "<ul>" + "".join([f"<li>{f}</li>" for f in reversed(self.downloaded_files)]) + "</ul>"
            
        html = f"<html>{self.get_internal_css()}<body><div class='container'><h1>Downloads</h1>{content}</div></body></html>"
        self.create_internal_tab(html, "Downloads")

    def show_settings_page(self):
        # Settings page now ONLY has Homepage input (Theme is gone)
        html = f"""
            <html>{self.get_internal_css()}<body>
                <div class='container'>
                    <h1>Settings</h1>
                    <label style='display:block;text-align:left;margin-bottom:8px;font-weight:bold;'>Homepage URL</label>
                    <input type='text' id='hp' value='{self.homepage}'>
                    <button class='btn' onclick="save()">Save Changes</button>
                    <footer>Made with ❤️ by <a href="https://github.com/DevAyu-Codes">DevAyu</a></footer>
                </div>
                <script>
                    function save() {{
                        const h = document.getElementById('hp').value;
                        window.location.href = 'action://save?hp=' + encodeURIComponent(h);
                    }}
                </script>
            </body></html>
        """
        self.create_internal_tab(html, "Settings")

    def handle_settings_save(self, url_str):
        parsed = urllib.parse.urlparse(url_str)
        params = urllib.parse.parse_qs(parsed.query)
        if 'hp' in params: 
            self.homepage = params['hp'][0]
            self.settings.setValue("homepage", self.homepage)
            
        self.show_custom_message("Success", "Settings saved successfully.")
        self.show_settings_page()

    def create_internal_tab(self, html, title):
        browser = SyntaxKillerView()
        browser.setPage(SyntaxKillerPage(QWebEngineProfile.defaultProfile(), browser, self))
        browser.setHtml(html)
        self.tabs.addTab(browser, title)
        self.tabs.setCurrentWidget(browser)

    def open_incognito(self):
        self.add_new_tab(QUrl(self.homepage), incognito=True)

    def clear_history(self):
        self.history_list = []
        self.settings.setValue("history", [])
        self.show_custom_message("Clear History", "Browsing history has been cleared.")

    def close_tab(self, i):
        if self.tabs.count() > 1: self.tabs.removeTab(i)

    def tab_changed(self, i):
        browser = self.tabs.widget(i)
        if browser and isinstance(browser, QWebEngineView):
            self.update_urlbar(browser.url(), browser)
            if browser.property("is_incognito"):
                self.setWindowTitle("Incognito - SyntaxKiller")
            else:
                self.setWindowTitle("SyntaxKiller Browser")

    def update_urlbar(self, q, browser=None):
        if browser == self.current_browser():
            url = q.toString()
            if not url.startswith("data:") and len(url) < 300:
                self.url_bar.setText(url)
            elif "browser://" in url:
                self.url_bar.setText(url)

    def apply_theme(self):
        # Clean Light Mode Theme for SyntaxKiller
        bg = "#f0f2f5"
        fg = "#000000"
        card = "#ffffff"
        accent = "#0078d7"

        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {bg}; }}
            QTabWidget::pane {{ border: none; }}
            QTabBar::tab {{ background: {card}; color: {fg}; padding: 10px 20px; border-radius: 15px 15px 0 0; margin-right: 5px; min-width: 120px; }}
            QTabBar::tab:selected {{ background: {bg}; border-bottom: 3px solid {accent}; font-weight: bold; }}
            QLineEdit {{ border-radius: 19px; padding: 5px 15px; background: {card}; color: {fg}; border: 1px solid #ccc; }}
            
            /* Main Button Styling */
            QPushButton {{ 
                border-radius: 19px; 
                background: {card}; 
                color: {fg}; 
                border: 1px solid #ccc; 
                font-weight: bold; 
                padding: 0px; /* Reset padding to help centering */
            }}
            QPushButton:hover {{ background: {accent}; color: white; border: none; }}
            
            /* FIX: Remove the down arrow (menu-indicator) completely */
            QPushButton::menu-indicator {{
                image: none;
                width: 0px;
            }}

            QMenu {{ background: {card}; color: {fg}; border-radius: 10px; padding: 5px; border: 1px solid #ccc; }}
            QMenu::item:selected {{ background: {accent}; color: white; border-radius: 5px; }}
            QMessageBox {{ background-color: {bg}; color: {fg}; }}
            QMessageBox QPushButton {{ padding: 5px 15px; border-radius: 5px; }}
        """)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    os.environ["QT_QPA_PLATFORM"] = "wayland" 
    window = Browser()
    window.show()
    sys.exit(app.exec_())