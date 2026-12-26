@echo off
setlocal
pushd "%~dp0..\..\.."
if not exist "Saved\Post01\Binaries\Win64\UnrealEditor-Post01.dll" (
  py -3.13 -B Scripts\Production\Checkpoint\Run.py build
  if errorlevel 1 goto failure
)
py -3.13 -B Scripts\Production\Checkpoint\Run.py restore walk
if errorlevel 1 goto failure
popd
exit /b 0
:failure
echo See Saved\Post01\build.log or Saved\Post01\walk.log
popd
pause
exit /b 1
