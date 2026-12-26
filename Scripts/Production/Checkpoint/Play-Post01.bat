@echo off
setlocal
pushd "%~dp0..\..\.." || exit /b 1
if not defined POST_ENGINE set "POST_ENGINE=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%POST_ENGINE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" (
  echo Unreal Engine 5.9 not found at "%POST_ENGINE%". Check POST_ENGINE.
  goto failure
)
set "PYTHON_EXE=%POST_ENGINE%\Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe"
if exist "%PYTHON_EXE%" (
  "%PYTHON_EXE%" -I -B -c "import subprocess, pathlib, statistics" >nul 2>&1
  if not errorlevel 1 goto ready
)
set "PYTHON_EXE=%CD%\Saved\SurfaceVenv\Scripts\python.exe"
if exist "%PYTHON_EXE%" (
  "%PYTHON_EXE%" -I -B -c "import subprocess, pathlib, statistics" >nul 2>&1
  if not errorlevel 1 goto ready
)
echo Python unavailable. Check the UE Python installation or Saved\SurfaceVenv.
goto failure
:ready
set "MODE=walk"
if /i "%~1"=="--test" set "MODE=travel"
if not exist "Saved\Post01\Binaries\Win64\UnrealEditor-Post01.dll" (
  "%PYTHON_EXE%" -I -B "%~dp0Run.py" build
  if errorlevel 1 goto failure
)
"%PYTHON_EXE%" -I -B "%~dp0Run.py" restore %MODE%
if errorlevel 1 goto failure
popd
exit /b 0
:failure
popd
if /i not "%~1"=="--test" pause
exit /b 1
