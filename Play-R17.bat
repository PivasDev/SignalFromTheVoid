@echo off
setlocal
pushd "%~dp0"
if not exist "Binaries\Win64\UnrealEditor-SignalFromTheVoid.dll" (
    call Scripts\UE.bat build
    if errorlevel 1 goto failed
)
call Scripts\UE.bat r17
if errorlevel 1 goto failed
popd
exit /b 0
:failed
popd
pause
exit /b 1
