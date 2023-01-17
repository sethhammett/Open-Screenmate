@echo off
rem pip install pyinstaller
pyinstaller --name="Open-Screenmate" ^
            --icon="icon.ico" ^
            --add-data="Screenmates;Screenmates" ^
            --add-data="global.yml;." ^
            --add-data="icon.png;." ^
            --noconfirm ^
            --noupx ^
            --clean ^
            main.pyw