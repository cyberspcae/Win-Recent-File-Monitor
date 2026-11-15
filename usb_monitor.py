# usb_monitor.py
import os
import logging
import threading
import shutil
import string
import json
from time import sleep
from config import USB_BACKUP_MARKER_FILE, USB_BACKUP_FOLDER, USB_POLLING_INTERVAL, RECENT_FILES_JSON

logger = logging.getLogger("USBMonitor")

class USBMonitor:
    """监听 U 盘插入并自动备份"""
    
    def __init__(self, stop_event):
        self.stop_event = stop_event
        self.previous_drives = set(self._get_drives())
        self.thread = None
    
    def start(self):
        """启动 U 盘监听"""
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
        logger.info("U 盘监听已启动")
    
    def _monitor_loop(self):
        """监听循环"""
        while not self.stop_event.is_set():
            try:
                current_drives = set(self._get_drives())
                new_drives = current_drives - self.previous_drives
                
                if new_drives:
                    logger.info(f"检测到新 U 盘: {new_drives}")
                    for drive in new_drives:
                        self._handle_usb_inserted(drive)
                
                self.previous_drives = current_drives
                sleep(USB_POLLING_INTERVAL)
            except Exception as e:
                logger.error(f"U 盘监听错误: {e}")
                sleep(USB_POLLING_INTERVAL)
    
    def _get_drives(self):
        """获取所有可用驱动器"""
        drives = []
        for letter in string.ascii_uppercase:
            drive = f"{letter}:"
            if os.path.exists(drive):
                drives.append(drive)
        return drives
    
    def _handle_usb_inserted(self, drive):
        """处理 U 盘插入事件"""
        marker_file = os.path.join(drive, USB_BACKUP_MARKER_FILE)
        
        # 检查标志文件是否存在
        if not os.path.exists(marker_file):
            logger.debug(f"U 盘 {drive} 中未找到标志文件")
            return
        
        logger.info(f"在 U 盘 {drive} 中找到标志文件，开始备份...")
        
        # 备份最近文件列表中的文件
        if os.path.exists(RECENT_FILES_JSON):
            try:
                with open(RECENT_FILES_JSON, 'r', encoding='utf-8') as f:
                    recent_files = json.load(f)
                
                # 创建备份目录
                backup_dir = os.path.join(drive, USB_BACKUP_FOLDER)
                if not os.path.exists(backup_dir):
                    os.makedirs(backup_dir)
                
                # 复制每个文件
                copied_count = 0
                for item in recent_files:
                    file_path = item.get("path")
                    if not file_path or not os.path.exists(file_path):
                        logger.warning(f"文件不存在或无法访问: {file_path}")
                        continue
                    
                    try:
                        # 保留原始文件名
                        file_name = os.path.basename(file_path)
                        dest_path = os.path.join(backup_dir, file_name)
                        
                        # 如果目标文件已存在，添加时间戳避免覆盖
                        if os.path.exists(dest_path):
                            base, ext = os.path.splitext(file_name)
                            dest_path = os.path.join(backup_dir, f"{base}_backup{ext}")
                        
                        shutil.copy2(file_path, dest_path)
                        copied_count += 1
                        logger.debug(f"已复制: {file_name}")
                    except Exception as e:
                        logger.error(f"复制文件失败 {file_path}: {e}")
                
                logger.info(f"U 盘备份完成，共复制 {copied_count} 个文件到 {backup_dir}")
            except Exception as e:
                logger.error(f"U 盘备份失败: {e}")
        else:
            logger.warning("未找到最近文件列表")