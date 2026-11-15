# main.py
import os
import time
import logging
import threading
from watchdog.observers import Observer

from config import RECENT_FOLDER, LOG_FILE, WEB_SERVER_PORT
from network_manager import NetworkManager
from push_notifier import PushNotifier
from webdav_manager import WebDAVManager
from file_backup import FileBackupManager
from usb_monitor import USBMonitor
from web_server import run_server
from file_monitor import RecentFileHandler

# 配置日志同时输出到文件和控制台
def setup_logging():
    log_dir = os.path.dirname(LOG_FILE)
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
        
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] [%(name)s]: %(message)s")
    
    # 文件处理器
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # 控制台处理器
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

def main():
    setup_logging()
    logger = logging.getLogger("Main")
    
    logger.info("系统正在启动...")
    
    # 1. 初始化各模块
    stop_event = threading.Event()
    network_manager = NetworkManager()
    notifier = PushNotifier()
    webdav_manager = WebDAVManager()
    backup_manager = FileBackupManager()
    
    # 2. 初始网络检查
    net_status = network_manager.check_connectivity(force_check=True)
    logger.info(f"初始网络状态: {net_status}")
    
    # 3. 启动 U 盘监听线程
    usb_monitor = USBMonitor(stop_event)
    usb_monitor.start()
    
    # 4. 启动 Web 服务器线程
    web_thread = threading.Thread(target=run_server, daemon=True)
    web_thread.start()
    logger.info(f"Web 控制面板已启动，访问地址: http://127.0.0.1:{WEB_SERVER_PORT}")
    
    # 5. 启动最近文件监控 (Watchdog)
    if not os.path.exists(RECENT_FOLDER):
        logger.error(f"无法找到 Recent 文件夹: {RECENT_FOLDER}")
        return

    event_handler = RecentFileHandler(
        backup_manager=backup_manager,
        notifier=notifier,
        webdav_manager=webdav_manager,
        network_manager=network_manager
    )
    observer = Observer()
    observer.schedule(event_handler, RECENT_FOLDER, recursive=False)

    try:
        observer.start()
        logger.info("最近文件监控已启动，系统运行中...")
        
        # 主线程循环保持
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("收到终止信号，正在关闭系统...")
    except Exception as e:
        logger.error(f"主程序发生异常: {e}", exc_info=True)
    finally:
        stop_event.set()
        observer.stop()
        observer.join()
        notifier.shutdown()
        logger.info("系统已安全退出。")

if __name__ == "__main__":
    main()