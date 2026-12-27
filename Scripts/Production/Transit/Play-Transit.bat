@echo off
setlocal
pushd "%~dp0..\..\.." || exit /b 1
if not defined TRANSIT_ENGINE set "TRANSIT_ENGINE=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%TRANSIT_ENGINE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" (
  echo Unreal Engine 5.9 not found at "%TRANSIT_ENGINE%". Check TRANSIT_ENGINE.
  goto failure
)
set "PYTHON_EXE=%TRANSIT_ENGINE%\Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe"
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
if /i "%~1"=="--test" set "MODE=route"
"%PYTHON_EXE%" -I -B "%~dp0Run.py" prepare %MODE%
if errorlevel 1 goto failure
popd
exit /b 0
:failure
popd
if /i not "%~1"=="--test" pause
exit /b 1
