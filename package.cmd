@echo off
rem pip install pyinstaller
pyinstaller --name="Open-Screenmate" ^
            --icon="file.ico" ^
            --add-data="Screenmates;Screenmates" ^
            --add-data="global.yml;." ^
            --add-data="file.ico;." ^
            --noconfirm ^
            --noupx ^
            --clean ^
            main.pyw