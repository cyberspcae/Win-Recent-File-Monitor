# web_server.py
import os
import json
import logging
import base64
import string
import ctypes
from datetime import datetime
from flask import Flask, jsonify, request, send_file, render_template_string
from config import WEB_SERVER_HOST, WEB_SERVER_PORT, WEB_SERVER_DEBUG, LOG_FILE, RECENT_FILES_JSON, TEMP_FOLDER

logger = logging.getLogger("WebServer")

app = Flask(__name__)

def encode_path(p):
    if not p:
        return ""
    return base64.urlsafe_b64encode(p.encode('utf-8')).decode('utf-8')

def decode_path(p):
    if not p:
        return ""
    try:
        return base64.urlsafe_b64decode(p.encode('utf-8')).decode('utf-8')
    except Exception:
        return p

def format_size(size):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"

def get_drive_info(drive_letter):
    drive_path = f"{drive_letter}:\\"
    drive_type_code = ctypes.windll.kernel32.GetDriveTypeW(drive_path)
    type_names = {2: "可移动磁盘", 3: "本地固定磁盘", 4: "网络驱动器", 5: "光盘驱动器", 6: "RAM 磁盘"}
    drive_type_name = type_names.get(drive_type_code, "未知设备")
    is_removable = (drive_type_code == 2)
    
    free_bytes, total_bytes, total_free_bytes = ctypes.c_ulonglong(0), ctypes.c_ulonglong(0), ctypes.c_ulonglong(0)
    success = ctypes.windll.kernel32.GetDiskFreeSpaceExW(
        drive_path, ctypes.byref(free_bytes), ctypes.byref(total_bytes), ctypes.byref(total_free_bytes)
    )
    
    if not success or total_bytes.value == 0:
        return {
            "name": f"{drive_type_name} ({drive_letter}:)", "letter": drive_letter,
            "type_name": drive_type_name, "is_removable": is_removable,
            "enc_path": encode_path(drive_path), "accessible": False
        }
    
    total, free = total_bytes.value, free_bytes.value
    used = total - free
    used_percent = round((used / total) * 100, 1)
    
    return {
        "name": f"{'可移动磁盘' if is_removable else '本地磁盘'} ({drive_letter}:)",
        "letter": drive_letter, "type_name": drive_type_name, "is_removable": is_removable,
        "enc_path": encode_path(drive_path), "total_str": format_size(total),
        "free_str": format_size(free), "used_str": format_size(used),
        "used_percent": used_percent, "accessible": True
    }

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>文件备份管理系统</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { background: #2c3e50; color: white; padding: 20px; border-radius: 5px; margin-bottom: 20px; }
        .tabs { display: flex; gap: 10px; margin-bottom: 20px; border-bottom: 2px solid #ddd; }
        .tab-btn { padding: 10px 20px; cursor: pointer; border: none; background: none; font-size: 16px; border-bottom: 3px solid transparent; }
        .tab-btn.active { border-bottom-color: #3498db; color: #3498db; }
        .tab-content { display: none; background: white; padding: 20px; border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .tab-content.active { display: block; }
        .log-box { background: #ecf0f1; padding: 15px; border-radius: 5px; font-family: monospace; font-size: 12px; max-height: 400px; overflow-y: auto; }
        .log-line { padding: 3px 0; border-bottom: 1px solid #bdc3c7; }
        .file-list { list-style: none; }
        .file-item, .browser-item { padding: 10px; background: #f9f9f9; margin: 5px 0; border-radius: 3px; display: flex; justify-content: space-between; align-items: center; }
        .file-item button, .browser-item button { padding: 5px 10px; background: #3498db; color: white; border: none; border-radius: 3px; cursor: pointer; }
        .file-item button:hover, .browser-item button:hover { background: #2980b9; }
        .browser-item { background: #fff; border: 1px solid #eee; }
        .browser-item:hover { background: #f8f9fa; }
        .clickable { cursor: pointer; color: #2980b9; font-weight: bold; }
        .meta-info { color: #7f8c8d; font-size: 12px; margin-top: 3px; }
        .drive-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 15px; margin-top: 15px; }
        .drive-card { border: 1px solid #e0e0e0; border-radius: 6px; padding: 15px; background: #fafafa; cursor: pointer; transition: all 0.2s ease; }
        .drive-card:hover { border-color: #3498db; background: #f0f7fc; box-shadow: 0 2px 8px rgba(52,152,219,0.15); }
        .drive-header { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
        .drive-title { font-weight: bold; color: #2c3e50; font-size: 15px; }
        .progress-bar-bg { background: #e0e0e0; height: 10px; border-radius: 5px; overflow: hidden; margin-bottom: 8px; }
        .progress-bar-fill { background: #3498db; height: 100%; transition: width 0.3s ease; }
        .progress-bar-fill.high { background: #e74c3c; }
        .drive-info-text { font-size: 12px; color: #7f8c8d; display: flex; justify-content: space-between; }
        .badge { font-size: 10px; padding: 2px 6px; border-radius: 3px; color: white; background: #95a5a6; }
        .badge.usb { background: #27ae60; }
        .badge.backup { background: #e67e22; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 文件备份管理系统</h1>
            <p>实时监控最近打开的文件并进行备份</p>
        </div>
        
        <div class="tabs">
            <button class="tab-btn active" onclick="switchTab(0)">📋 日志</button>
            <button class="tab-btn" onclick="switchTab(1)">📂 最近文件</button>
            <button class="tab-btn" onclick="switchTab(2)">💻 此电脑</button>
        </div>
        
        <div class="tab-content active">
            <h2>实时日志</h2>
            <button onclick="refreshLogs()" style="margin-top: 10px;">刷新日志</button>
            <div class="log-box" id="logBox" style="margin-top: 10px;"></div>
        </div>
        
        <div class="tab-content">
            <h2>最近打开的文件（自带实体文件副本）</h2>
            <button onclick="refreshRecentFiles()" style="margin-top: 10px;">刷新列表</button>
            <ul class="file-list" id="fileList" style="margin-top: 10px;"></ul>
        </div>
        
        <div class="tab-content">
            <h2>本地文件管理器</h2>
            <p style="margin: 10px 0;">当前路径: <strong id="currentPath" style="color: #2c3e50;">-</strong></p>
            <div style="margin-bottom: 15px;">
                <button onclick="browsePath('')" style="padding: 6px 12px; background: #7f8c8d; color: white; border: none; border-radius: 3px; cursor: pointer;">💻 返回“此电脑”</button>
            </div>
            <div id="fileBrowser"></div>
        </div>
    </div>
    
    <script>
        function switchTab(index) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.tab-content')[index].classList.add('active');
            document.querySelectorAll('.tab-btn')[index].classList.add('active');
            
            if (index === 0) refreshLogs();
            if (index === 1) refreshRecentFiles();
            if (index === 2) browsePath('');
        }
        
        function refreshLogs() {
            fetch('/api/logs?limit=100')
                .then(r => r.json())
                .then(data => {
                    let html = data.logs.map(log => `<div class="log-line">${log}</div>`).join('');
                    document.getElementById('logBox').innerHTML = html;
                    document.getElementById('logBox').scrollTop = document.getElementById('logBox').scrollHeight;
                });
        }
        
        function refreshRecentFiles() {
            fetch('/api/recent-files')
                .then(r => r.json())
                .then(data => {
                    let html = data.files.map(file => `
                        <li class="file-item">
                            <div>
                                <strong>${file.name}</strong> <span class="badge backup">已本地备份</span><br>
                                <small>原路径: ${file.path}</small><br>
                                <small class="meta-info">时间: ${file.timestamp}</small>
                            </div>
                            <button onclick="downloadFile('${file.enc_path}', '${file.enc_backup_path}')">下载</button>
                        </li>
                    `).join('');
                    document.getElementById('fileList').innerHTML = html;
                });
        }
        
        function browsePath(encPath) {
            fetch(`/api/browser?path=${encPath}`)
                .then(r => r.json())
                .then(data => {
                    document.getElementById('currentPath').textContent = data.current_path;
                    let html = '';
                    if (data.is_root) {
                        html += '<div class="drive-grid">';
                        data.drives.forEach(drive => {
                            if (!drive.accessible) {
                                html += `<div class="drive-card" style="opacity:0.6;"><div class="drive-header"><span style="font-size:24px;">💿</span><div><div class="drive-title">${drive.name}</div></div></div></div>`;
                            } else {
                                let icon = drive.is_removable ? '🔌' : '💽';
                                let fillClass = drive.used_percent > 90 ? 'progress-bar-fill high' : 'progress-bar-fill';
                                let badgeHtml = drive.is_removable ? '<span class="badge usb">U盘</span>' : '<span class="badge">本地磁盘</span>';
                                html += `
                                    <div class="drive-card" onclick="browsePath('${drive.enc_path}')">
                                        <div class="drive-header"><span style="font-size:24px;">${icon}</span><div class="drive-title">${drive.name} ${badgeHtml}</div></div>
                                        <div class="progress-bar-bg"><div class="${fillClass}" style="width: ${drive.used_percent}%;"></div></div>
                                        <div class="drive-info-text"><span>可用 ${drive.free_str}</span><span>共 ${drive.total_str}</span></div>
                                    </div>
                                `;
                            }
                        });
                        html += '</div>';
                    } else {
                        if (data.parent_enc_path !== null) {
                            html += `<div class="browser-item"><span class="clickable" onclick="browsePath('${data.parent_enc_path}')">📁 .. [返回上一级]</span></div>`;
                        }
                        data.folders.forEach(folder => {
                            html += `<div class="browser-item"><div><span class="clickable" onclick="browsePath('${folder.enc_path}')">📁 ${folder.name}</span><div class="meta-info">修改时间: ${folder.mtime}</div></div></div>`;
                        });
                        data.files.forEach(file => {
                            html += `<div class="browser-item"><div><span>📄 ${file.name}</span><div class="meta-info">大小: ${file.size} | 修改时间: ${file.mtime}</div></div><button onclick="downloadFile('${file.enc_path}', '')">下载</button></div>`;
                        });
                    }
                    document.getElementById('fileBrowser').innerHTML = html;
                });
        }
        
        function downloadFile(encPath, encBackupPath) {
            let url = `/download?file=${encPath}`;
            if (encBackupPath) {
                url += `&backup=${encBackupPath}`;
            }
            window.location.href = url;
        }
        
        window.onload = () => refreshLogs();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/logs')
def get_logs():
    limit = request.args.get('limit', 50, type=int)
    logs = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                logs = [line.strip() for line in lines[-limit:] if line.strip()]
        except Exception as e:
            logs = [f"读取日志失败: {e}"]
    else:
        logs = ["暂无日志"]
    return jsonify({"logs": logs})

@app.route('/api/recent-files')
def get_recent_files():
    files = []
    if os.path.exists(RECENT_FILES_JSON):
        try:
            with open(RECENT_FILES_JSON, 'r', encoding='utf-8') as f:
                raw_files = json.load(f)
                for item in raw_files:
                    p = item.get("path", "")
                    bp = item.get("backup_path", "")
                    files.append({
                        "name": item.get("name", os.path.basename(p)),
                        "timestamp": item.get("timestamp", ""),
                        "path": p,
                        "enc_path": encode_path(p),
                        "enc_backup_path": encode_path(bp)
                    })
        except Exception as e:
            logger.error(f"读取最近文件失败: {e}")
    return jsonify({"files": files})

@app.route('/api/browser')
def browser():
    enc_path = request.args.get('path', '')
    if not enc_path:
        drives = []
        for letter in string.ascii_uppercase:
            drive_path = f"{letter}:\\"
            if os.path.exists(drive_path):
                drives.append(get_drive_info(letter))
        return jsonify({"is_root": True, "current_path": "此电脑", "parent_enc_path": None, "drives": drives})
    
    path = decode_path(enc_path).replace('/', '\\')
    if '..' in path or not os.path.exists(path):
        return jsonify({"error": "非法路径或不存在"}), 400
    
    try:
        items = os.listdir(path)
        folders, files = [], []
        for item in items[:500]:
            full_path = os.path.join(path, item)
            try:
                st = os.stat(full_path)
                mtime_str = datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                if os.path.isdir(full_path):
                    folders.append({"name": item, "enc_path": encode_path(full_path), "mtime": mtime_str})
                else:
                    files.append({"name": item, "enc_path": encode_path(full_path), "size": format_size(st.st_size), "mtime": mtime_str})
            except:
                pass
        
        parent_enc_path = "" if len(path) <= 3 else encode_path(os.path.dirname(path))
        return jsonify({"is_root": False, "current_path": path, "parent_enc_path": parent_enc_path, "folders": sorted(folders, key=lambda x: x["name"].lower()), "files": sorted(files, key=lambda x: x["name"].lower())})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/download')
def download_file():
    enc_file_path = request.args.get('file', '')
    enc_backup_path = request.args.get('backup', '')
    
    file_path = decode_path(enc_file_path).replace('/', '\\')
    backup_path = decode_path(enc_backup_path).replace('/', '\\') if enc_backup_path else ""
    
    target_path = ""
    # 智能检查：优先使用原文件，若原文件已被删除或不存在，退回使用实体备份副本
    if os.path.exists(file_path) and os.path.isfile(file_path):
        target_path = file_path
    elif backup_path and os.path.exists(backup_path) and os.path.isfile(backup_path):
        target_path = backup_path
        logger.info(f"原始文件不存在，已自动切换为本地备份文件: {target_path}")
    
    if not target_path:
        return jsonify({"error": "原始文件与备份副本均不存在"}), 400
    
    try:
        return send_file(
            target_path,
            as_attachment=True,
            download_name=os.path.basename(target_path)
        )
    except Exception as e:
        logger.error(f"下载文件失败: {e}")
        return jsonify({"error": str(e)}), 500

def run_server():
    logger.info(f"Web 服务器启动在 {WEB_SERVER_HOST}:{WEB_SERVER_PORT}")
    app.run(host=WEB_SERVER_HOST, port=WEB_SERVER_PORT, debug=WEB_SERVER_DEBUG, use_reloader=False)