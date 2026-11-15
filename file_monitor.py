# file_monitor.py
import os
import time
import logging
import pythoncom
import winshell
from functools import wraps
from collections import OrderedDict
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import threading

from config import RECENT_FOLDER, UPLOAD_COOLDOWN, MAX_CACHE_SIZE

logger = logging.getLogger("FileMonitor")

def with_com_init(func):
    """自动初始化和卸载 COM"""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        pythoncom.CoInitialize()
        try:
            return func(self, *args, **kwargs)
        finally:
            pythoncom.CoUninitialize()
    return wrapper

class RecentFileHandler(FileSystemEventHandler):
    def __init__(self, backup_manager, notifier, webdav_manager, network_manager, max_cache_size=MAX_CACHE_SIZE):
        super().__init__()
        self.backup_manager = backup_manager
        self.notifier = notifier
        self.webdav_manager = webdav_manager
        self.network_manager = network_manager
        self.last_process_time = OrderedDict()
        self.max_cache_size = max_cache_size
        self.lock = threading.RLock()

    @with_com_init
    def on_created(self, event):
        self._handle_event(event)

    @with_com_init
    def on_modified(self, event):
        self._handle_event(event)

    @with_com_init
    def on_moved(self, event):
        self._handle_event_path(event.dest_path)

    def _handle_event(self, event):
        self._handle_event_path(event.src_path)

    def _handle_event_path(self, path):
        if not path or os.path.isdir(path):
            return
        if not path.lower().endswith(".lnk"):
            return
        self.process_lnk(path)

    def process_lnk(self, lnk_path):
        try:
            target_path = self.resolve_lnk_target(lnk_path)
            if not target_path:
                return

            target_path = os.path.normpath(target_path)
            
            if not os.path.exists(target_path):
                logger.debug(f"目标文件不存在: {target_path}")
                return

            if self.is_cooled_down(target_path):
                return

            logger.info(f"成功检测到打开文件: {os.path.basename(target_path)}")
            self.handle_file(target_path)

        except Exception as e:
            logger.error(f"处理 LNK 出错: {lnk_path} | 错误: {e}", exc_info=True)

    def resolve_lnk_target(self, lnk_path, max_retries=3):
        for attempt in range(max_retries):
            try:
                time.sleep(0.2 * (attempt + 1))
                shell_link = winshell.shortcut(lnk_path)
                return shell_link.path
            except Exception as e:
                if attempt == max_retries - 1:
                    logger.error(f"winshell 解析失败 (第 {attempt+1} 次): {lnk_path} | {e}")
                    return None

    def is_cooled_down(self, target_path):
        with self.lock:
            now = time.time()
            last_time = self.last_process_time.get(target_path, 0)
            
            if now - last_time < UPLOAD_COOLDOWN:
                return True
            
            self.last_process_time[target_path] = now
            
            if len(self.last_process_time) > self.max_cache_size:
                self.last_process_time.popitem(last=False)
            
            return False

    def handle_file(self, target_path):
        """核心业务处理：保存到临时备份、上传 WebDAV、发送推送通知"""
        try:
            # 1. 备份到本地临时文件夹
            self.backup_manager.add_recent_file(target_path)
            
            # 2. 检查网络状态
            net_status = self.network_manager.check_connectivity()
            if not net_status["online"]:
                logger.warning("当前无网络连接，跳过 WebDAV 上传和远程推送")
                return
            
            # 3. 上传到 WebDAV
            success = self.webdav_manager.upload_file(target_path)
            
            # 4. 发送推送通知
            file_name = os.path.basename(target_path)
            if success:
                self.notifier.send_notification("文件上传成功", f"文件 {file_name} 已自动上传到 WebDAV")
            else:
                self.notifier.send_notification("文件上传失败", f"文件 {file_name} 上传失败")
                
        except Exception as e:
            logger.error(f"处理文件异常: {target_path} | {e}", exc_info=True)