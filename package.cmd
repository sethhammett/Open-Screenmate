@echo off
rem pip install pyinstaller
pyinstaller --name="Open-Screenmate" ^
            --icon="file.ico" ^
            --add-data="Screenmates;Screenmates" ^
            --add-data="global.yml;." ^
            --noconfirm ^
            --noupx ^
            --clean ^
            main.pyw
pyinstaller --name="Kill All Screenmates" ^
            --icon="kill.ico" ^
            --noconfirm ^
            --noupx ^
            --clean ^
            kill.pyw
xcopy ".\dist\Kill All Screenmates" ".\dist\Open-Screenmate" /s /y /f
rmdir /s /q ".\dist\Kill All Screenmates"