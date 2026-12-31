@echo off
setlocal
pushd "%~dp0" || exit /b 1
where py >nul 2>&1
if errorlevel 1 (
    where python >nul 2>&1
    if errorlevel 1 (
        echo Install Python 3.11 or later, then open OpenStudy.cmd again.
        pause
        popd
        exit /b 1
    )
    python start.py %*
) else (
    py -3 start.py %*
)
set "OPENSTUDY_EXIT=%errorlevel%"
if not "%OPENSTUDY_EXIT%"=="0" pause
popd
exit /b %OPENSTUDY_EXIT%
