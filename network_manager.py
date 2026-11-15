# network_manager.py
import logging
import time
import requests
from config import (
    CAMPUS_LOGIN_URL, INTERNET_CHECK_IP, CAMPUS_CHECK_IP,
    NETWORK_CHECK_TIMEOUT
)

logger = logging.getLogger("NetworkManager")

class NetworkManager:
    """管理网络连接和校园网登录"""
    
    def __init__(self):
        self.last_check_time = 0
        self.current_status = None
    
    def check_connectivity(self, force_check=False):
        """
        检查网络连接状态
        返回: {"online": True/False, "method": "internet"/"campus"/"none"}
        """
        now = time.time()
        
        # 如果在 30 秒内已检查过，直接返回缓存结果
        if not force_check and self.current_status and (now - self.last_check_time < 30):
            return self.current_status
        
        logger.info("开始检查网络连接...")
        
        # 尝试访问外网
        if self._check_internet():
            self.current_status = {"online": True, "method": "internet"}
            logger.info("检测到互联网连接")
        else:
            logger.warning("互联网连接失败，尝试校园网登录...")
            
            # 尝试校园网登录
            if self._login_campus():
                time.sleep(2)
                if self._check_internet():
                    self.current_status = {"online": True, "method": "campus"}
                    logger.info("校园网登录成功")
                else:
                    self.current_status = {"online": False, "method": "none"}
                    logger.warning("校园网登录后仍无法连接互联网")
            else:
                self.current_status = {"online": False, "method": "none"}
                logger.warning("校园网登录失败")
        
        self.last_check_time = now
        return self.current_status
    
    def _check_internet(self):
        """检查互联网连接"""
        try:
            response = requests.head(f"http://captive.apple.com", timeout=NETWORK_CHECK_TIMEOUT)
            return response.status_code < 500
        except Exception as e:
            logger.debug(f"互联网检查失败: {e}")
            return False
    
    def _login_campus(self):
        """尝试校园网登录"""
        try:
            response = requests.get(CAMPUS_LOGIN_URL, timeout=NETWORK_CHECK_TIMEOUT)
            logger.info(f"校园网登录请求发送，状态码: {response.status_code}")
            return response.status_code < 500
        except Exception as e:
            logger.error(f"校园网登录失败: {e}")
            return False
