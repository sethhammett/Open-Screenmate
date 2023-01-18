@echo off
rem pip install pyinstaller
pyinstaller --name="Open-Screenmate" ^
            --icon="icon.ico" ^
            --add-data="Screenmates;Screenmates" ^
            --add-data="settings.yml;." ^
            --add-data="icon.ico;." ^
            --add-data="icon.png;." ^
            --noconfirm ^
            --noupx ^
            --clean ^
            main.pyw