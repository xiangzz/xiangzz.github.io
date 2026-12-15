#!/usr/bin/env python3
"""with_timeout.py <秒> <命令...> —— 带硬超时的命令执行器（超时退出码 124）"""
import subprocess
import sys
import threading

secs = float(sys.argv[1])
cmd = sys.argv[2:]
killed = False

p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

def kill():
    global killed
    killed = True
    p.kill()

timer = threading.Timer(secs, kill)
timer.start()
out, _ = p.communicate()
timer.cancel()
print(out, end="")
sys.exit(124 if killed else p.returncode)
