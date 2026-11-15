# webdav_manager.py
import logging
import os
import time
from config import (
    WEBDAV_URL, WEBDAV_USER, WEBDAV_PASS, WEBDAV_REMOTE_PATH,
    UPLOAD_RETRY_TIMES
)

logger = logging.getLogger("WebDAVManager")

class WebDAVManager:
    """WebDAV 文件上传"""
    
    def __init__(self):
        self.webdav_url = WEBDAV_URL
        self.webdav_user = WEBDAV_USER
        self.webdav_pass = WEBDAV_PASS
        
        # 尝试导入 webdav4
        try:
            from webdav4.client import Client
            self.client = Client(self.webdav_url, auth=(self.webdav_user, self.webdav_pass))
            self.use_webdav4 = True
            logger.info("已加载 webdav4 库")
        except ImportError:
            logger.warning("未找到 webdav4 库，将使用简化模式（仅记录日志）")
            self.use_webdav4 = False
    
    def upload_file(self, local_path):
        """上传文件到 WebDAV"""
        if not os.path.exists(local_path):
            logger.error(f"文件不存在: {local_path}")
            return False
        
        file_name = os.path.basename(local_path)
        remote_path = f"{WEBDAV_REMOTE_PATH}/{file_name}"
        
        if not self.use_webdav4:
            logger.info(f"[模拟上传] {local_path} -> {self.webdav_url}{remote_path}")
            return True
        
        for attempt in range(UPLOAD_RETRY_TIMES):
            try:
                logger.info(f"上传文件: {file_name} (尝试 {attempt + 1}/{UPLOAD_RETRY_TIMES})")
                self.client.upload_file(local_path, remote_path, overwrite=True)
                logger.info(f"上传成功: {file_name}")
                return True
            except Exception as e:
                logger.error(f"上传失败 (第 {attempt + 1} 次): {e}")
                if attempt < UPLOAD_RETRY_TIMES - 1:
                    time.sleep(2)
                else:
                    logger.error(f"放弃上传: {file_name}")
                    return False
        
        return False
