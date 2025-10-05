@echo off
setlocal EnableDelayedExpansion

REM Script'in bulundugu dizine git
cd /d "%~dp0"

echo ========================================
echo Brother Assistant Otomatik Kurulum
echo ========================================
echo.

echo 1. Python kontrol ediliyor...
python --version >nul 2>&1
if errorlevel 1 (
    echo HATA: Python bulunamadi!
    echo Python otomatik olarak indiriliyor...
    
    REM Python indirme ve kurma
    powershell -Command "& {Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile 'python_installer.exe'}"
    if exist python_installer.exe (
        echo Python kuruluyor...
        python_installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
        del python_installer.exe
        echo Python kuruldu. Lutfen terminali yeniden baslatin ve scripti tekrar calistirin.
        pause
        exit /b 1
    ) else (
        echo Python indirilemedi. Manuel olarak kurun: https://python.org/downloads
        pause
        exit /b 1
    )
) else (
    for /f "tokens=2" %%i in ('python --version 2^>^&1') do echo OK: Python %%i bulundu
)

echo.
echo 2. Proje dizini kontrol ediliyor...
if not exist "requirements.txt" (
    echo HATA: requirements.txt bulunamadi!
    echo Lutfen scripti proje klasorunde calistirin.
    pause
    exit /b 1
)
echo OK: Proje dosyalari bulundu

echo.
echo 3. Virtual environment olusturuluyor...
if exist "venv" rmdir /s /q venv
python -m venv venv
if errorlevel 1 (
    echo HATA: Virtual environment olusturulamadi!
    pause
    exit /b 1
)

echo 4. Virtual environment aktif ediliyor...
call venv\Scripts\activate

echo 5. Pip guncelleniyor...
python -m pip install --upgrade pip

echo 6. Bagimliliklar yukleniyor...
pip install -r requirements.txt
if errorlevel 1 (
    echo UYARI: Bazi bagimliliklar yapilamadi, devam ediliyor...
)

echo.
echo 7. Ollama kontrol ediliyor...
ollama --version >nul 2>&1
if errorlevel 1 (
    echo Ollama bulunamadi, otomatik olarak indiriliyor...
    
    REM Ollama indirme ve kurma
    powershell -Command "& {Invoke-WebRequest -Uri 'https://ollama.ai/download/OllamaSetup.exe' -OutFile 'ollama_installer.exe'}"
    if exist ollama_installer.exe (
        echo Ollama kuruluyor...
        ollama_installer.exe /S
        del ollama_installer.exe
        echo Ollama kuruldu. PATH'i guncellemek icin terminal yeniden baslatilacak...
        pause
    ) else (
        echo Ollama otomatik kurulumu basarisiz.
        echo Manuel kurulum:
        echo 1. https://ollama.ai/download adresine gidin
        echo 2. Windows surum indirin ve kurun
        echo 3. Bilgisayari yeniden baslatin
        pause
    )
) else (
    for /f "tokens=3" %%i in ('ollama --version 2^>^&1') do echo OK: Ollama %%i bulundu
)

echo.
echo 8. Ollama servisi baslatiliyor...
start /b ollama serve
timeout /t 5 /nobreak >nul

echo 9. Model indiriliyor...
ollama pull tinyllama
if errorlevel 1 (
    echo UYARI: Model indirilemedi
    echo Ollama servisinin calistigini kontrol edin
) else (
    echo OK: tinyllama modeli basariyla indirildi
)

echo.
echo ========================================
echo      KURULUM TAMAMLANDI!
echo ========================================
echo.
echo Uygulama otomatik olarak baslatiliyor...
echo Tarayicinizda http://localhost:8501 adresini acin
echo.

REM Uygulamayi baslat
start /b streamlit run main.py
echo Uygulama baslatildi!
echo Kapatmak icin Ctrl+C basin
pause