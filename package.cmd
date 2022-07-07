rem pip install pyinstaller
pyinstaller --name="Open Screenmate" ^
            --icon="file.ico" ^
            --add-data="Screenmates;Screenmates" ^
            --add-data="icon.png;." ^
            --noconfirm ^
            --noupx ^
            main.pyw