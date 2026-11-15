# file_backup.py
import json
import os
import shutil
import logging
import threading
from datetime import datetime
from config import TEMP_FOLDER, FILE_STORE_FOLDER, RECENT_FILES_JSON

logger = logging.getLogger("FileBackup")

class FileBackupManager:
    """管理最近文件的信息记录与实体文件本地备份"""
    
    def __init__(self):
        # 确保临时文件夹和实体存储文件夹存在
        for folder in [TEMP_FOLDER, FILE_STORE_FOLDER]:
            if not os.path.exists(folder):
                os.makedirs(folder)
                logger.info(f"创建临时存储文件夹: {folder}")
        
        self.lock = threading.Lock()
        self.max_items = 1000
    
    def add_recent_file(self, file_path):
        """将文件信息记录到列表，并自动复制实体文件到临时备份目录"""
        if not os.path.exists(file_path):
            return
            
        try:
            file_path_norm = os.path.normpath(file_path)
            file_name = os.path.basename(file_path)
            
            # 1. 实体文件备份到本地 FILE_STORE_FOLDER
            backup_file_path = self._copy_to_temp_store(file_path_norm, file_name)

            with self.lock:
                recent_files = self._load_recent_files()
                
                # 如果记录已存在，更新其时间戳和备份路径
                for item in recent_files:
                    if item["path"].lower() == file_path_norm.lower():
                        item["timestamp"] = datetime.now().isoformat()
                        item["backup_path"] = backup_file_path
                        logger.info(f"更新记录并刷新本地实体备份: {file_name}")
                        self._save_recent_files(recent_files)
                        return
                
                # 新增记录
                new_item = {
                    "path": file_path_norm,
                    "backup_path": backup_file_path, # 实体备份文件路径
                    "name": file_name,
                    "timestamp": datetime.now().isoformat(),
                    "size": os.path.getsize(file_path)
                }
                recent_files.insert(0, new_item)
                
                if len(recent_files) > self.max_items:
                    recent_files = recent_files[:self.max_items]
                
                self._save_recent_files(recent_files)
                logger.info(f"成功添加文件并已实体备份到临时目录: {file_name}")
        except Exception as e:
            logger.error(f"添加文件实体备份失败: {e}")

    def _copy_to_temp_store(self, file_path, file_name):
        """复制实体文件到临时备份库，防止冲突覆盖"""
        try:
            dest_path = os.path.join(FILE_STORE_FOLDER, file_name)
            
            # 如果同名但源文件不同，加时间戳标记防覆盖
            if os.path.exists(dest_path):
                time_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                base, ext = os.path.splitext(file_name)
                dest_path = os.path.join(FILE_STORE_FOLDER, f"{base}_{time_str}{ext}")
            
            shutil.copy2(file_path, dest_path)
            return dest_path
        except Exception as e:
            logger.error(f"复制实体文件到临时目录出错: {e}")
            return ""

    def get_recent_files(self):
        """获取最近打开的文件列表"""
        with self.lock:
            return self._load_recent_files()
    
    def _load_recent_files(self):
        if not os.path.exists(RECENT_FILES_JSON):
            return []
        try:
            with open(RECENT_FILES_JSON, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"加载最近文件列表失败: {e}")
            return []
    
    def _save_recent_files(self, files):
        try:
            with open(RECENT_FILES_JSON, 'w', encoding='utf-8') as f:
                json.dump(files, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存最近文件列表失败: {e}")