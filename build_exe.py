import os
import subprocess
import sys

def build():
    print("开始打包项目为独立隐蔽 EXE...")
    
    # 确保安装了 PyInstaller
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])

    # PyInstaller 打包命令参数说明：
    # --noconsole : 隐蔽运行，不弹出 CMD 黑色命令行窗口
    # --onefile   : 打包成单个 .exe 文件
    # --name      : 生成的 exe 名字（可以改成看似系统进程的名字）
    cmd = [
        "pyinstaller",
        "--noconsole",
        "--onefile",
        "--name=WinRecentBackupService",  # 隐蔽服务名称
        "main.py"
    ]
    
    subprocess.run(cmd)
    print("\n打包完成！生成的 EXE 文件位于 dist/WinRecentBackupService.exe")

if __name__ == "__main__":
    build()