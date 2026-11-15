# push_notifier.py
import logging
import requests
from concurrent.futures import ThreadPoolExecutor
from config import PUSH_URLS, NETWORK_CHECK_TIMEOUT

logger = logging.getLogger("PushNotifier")

class PushNotifier:
    """发送推送通知"""
    
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=3)
    
    def send_notification(self, title, body):
        """
        发送推送通知
        body: 消息内容（会被 URL 编码）
        """
        if not PUSH_URLS:
            logger.warning("没有配置推送 URL")
            return
        
        message = f"{title} - {body}"
        
        for url in PUSH_URLS:
            # 提交到线程池，不阻塞主线程
            self.executor.submit(self._send_single, url, message)
    
    def _send_single(self, base_url, message):
        """发送单个推送"""
        try:
            # 构造完整 URL，message 会自动被 requests 进行 URL 编码
            full_url = base_url + message
            response = requests.get(full_url, timeout=NETWORK_CHECK_TIMEOUT)
            
            if response.status_code == 200:
                logger.info(f"推送成功: {base_url}")
            else:
                logger.warning(f"推送失败，状态码 {response.status_code}: {base_url}")
        except Exception as e:
            logger.error(f"推送异常: {e}")
    
    def shutdown(self):
        """关闭线程池"""
        self.executor.shutdown(wait=True)
