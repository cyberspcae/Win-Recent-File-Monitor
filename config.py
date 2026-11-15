# config.py
import os
import tempfile

# ===================== WebDAV 配置 =====================
WEBDAV_URL = "https://dav.jianguoyun.com/dav/"
WEBDAV_USER = "e3om1@icloud.com"
WEBDAV_PASS = "ayg92w7qd2e5z28a"
WEBDAV_REMOTE_PATH = "/backups"

# ===================== 推送通知配置 =====================
PUSH_URLS = [
    "https://api.day.app/seEPG4TAX6kjmh5navtra6/",
]

# ===================== 校园网登录配置 =====================
CAMPUS_LOGIN_URL = "http://192.168.254.203/drcom/login?callback=dr1003&DDDDD=2026200135&upass=0%5B%3A89(B%7BF%3CQU%2F%40-(-L%24%5D%3An%24%2CO&0MKKey=123456&R1=0&R3=0&R6=1&para=00&v6ip=&v=7314"
INTERNET_CHECK_IP = "8.8.8.8"
CAMPUS_CHECK_IP = "192.168.254.203"

# ===================== 监控配置 =====================
RECENT_FOLDER = os.path.join(os.environ["APPDATA"], r"Microsoft\Windows\Recent")
UPLOAD_COOLDOWN = 60  # 秒
MAX_CACHE_SIZE = 1000

# ===================== 临时存储配置 =====================
APP_NAME = "RecentFilesBackup"
TEMP_FOLDER = os.path.join(tempfile.gettempdir(), APP_NAME)
FILE_STORE_FOLDER = os.path.join(TEMP_FOLDER, "file_store") # 实体文件本地备份库
RECENT_FILES_JSON = os.path.join(TEMP_FOLDER, "recent_files.json")
LOG_FILE = os.path.join(TEMP_FOLDER, "app.log")

# ===================== Web 服务器配置 =====================
WEB_SERVER_HOST = "0.0.0.0"
WEB_SERVER_PORT = 5000
WEB_SERVER_DEBUG = False

# ===================== U 盘配置 =====================
USB_BACKUP_MARKER_FILE = ".1999001101"
USB_BACKUP_FOLDER = "Backups"
USB_POLLING_INTERVAL = 2  # 秒

# 网络检测配置
NETWORK_CHECK_INTERVAL = 300  
NETWORK_CHECK_TIMEOUT = 3  
UPLOAD_RETRY_TIMES = 3