@echo off
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw launcher.pyw & exit /b)
where pythonw >nul 2>nul && (start "" pythonw launcher.pyw & exit /b)
echo Python nao encontrado. Instale em https://www.python.org/downloads/ marcando "Add python.exe to PATH".
pause
