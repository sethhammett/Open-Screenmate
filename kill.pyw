import psutil # pip install psutil

PROCNAME = "Open-Screenmate.exe"

for proc in psutil.process_iter():
    if proc.name() == PROCNAME:
        proc.kill();
