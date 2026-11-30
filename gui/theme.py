"""Dark theme in the spirit of macOS Sonoma: deep graphite, soft cards, blue→violet accent."""

BG = "#0e1014"
SIDEBAR = "#14171d"
CARD = "#1a1d25"
CARD_HOVER = "#20242e"
BORDER = "#272b36"
TEXT = "#eceef3"
SUB = "#8d93a5"
ACCENT = "#4f8cff"
ACCENT2 = "#9b6bff"
OK = "#34d399"
WARN = "#fbbf24"
BAD = "#f87171"

QSS = f"""
* {{
    color: {TEXT};
    font-size: 13px;
    outline: none;
}}
QMainWindow, #Root {{ background: {BG}; }}
#Sidebar {{ background: {SIDEBAR}; border-right: 1px solid {BORDER}; }}
#Brand {{ font-size: 20px; font-weight: 700; }}
#BrandSub {{ color: {SUB}; font-size: 10px; }}
#PageTitle {{ font-size: 26px; font-weight: 700; }}
#PageSub {{ color: {SUB}; font-size: 13px; }}
#Section {{ color: {SUB}; font-size: 11px; font-weight: 700; letter-spacing: 1px; }}
#Muted {{ color: {SUB}; }}
#Platform {{ color: {SUB}; font-size: 11px; }}

QPushButton#Nav {{
    text-align: left; padding: 9px 12px; border-radius: 9px;
    background: transparent; border: none; color: {SUB}; font-size: 14px;
}}
QPushButton#Nav:hover {{ background: #1c2029; color: {TEXT}; }}
QPushButton#Nav:checked {{ background: #222839; color: {TEXT}; font-weight: 600; }}

QPushButton {{
    background: #232733; border: 1px solid {BORDER}; border-radius: 9px;
    padding: 8px 16px; font-weight: 600;
}}
QPushButton:hover {{ background: #2a2f3d; }}
QPushButton:pressed {{ background: #1e222c; }}
QPushButton:disabled {{ color: #5b6072; background: #1a1d25; }}
QPushButton#Primary {{
    border: none; color: white; padding: 11px 26px; font-size: 14px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT2});
}}
QPushButton#Primary:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6a9dff, stop:1 #ad85ff);
}}
QPushButton#Primary:disabled {{ background: #2a2e3a; color: #6b7083; }}
QPushButton#PrimarySmall {{
    border: none; color: white;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT2});
}}
QPushButton#PrimarySmall:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6a9dff, stop:1 #ad85ff);
}}
QPushButton#Danger {{ color: {BAD}; }}
QPushButton#Link {{ background: transparent; border: none; color: {ACCENT}; padding: 4px 6px; }}
QPushButton#Link:hover {{ color: #7fa9ff; }}

#Card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px; }}
#BottomBar {{ background: {SIDEBAR}; border-top: 1px solid {BORDER}; }}

QProgressBar {{
    background: #232733; border: none; border-radius: 4px; height: 8px;
    text-align: center; color: transparent;
}}
QProgressBar::chunk {{
    border-radius: 4px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT2});
}}

QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #2d3240; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}

QPlainTextEdit {{
    background: #0b0d11; border: 1px solid {BORDER}; border-radius: 12px; padding: 10px;
    font-family: "JetBrains Mono", "SF Mono", Menlo, Consolas, monospace; font-size: 12px;
    color: #b9c0d0;
}}
QComboBox, QLineEdit {{
    background: #232733; border: 1px solid {BORDER}; border-radius: 9px; padding: 8px 12px;
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {CARD}; border: 1px solid {BORDER}; selection-background-color: #2a3350;
}}
QMessageBox {{ background: {CARD}; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 6px; }}
"""
