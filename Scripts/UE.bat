@echo off
setlocal
if not defined UE_ROOT for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.6" /v InstalledDirectory 2^>nul') do set "UE_ROOT=%%B"
if not defined UE_ROOT set "UE_ROOT=C:\Program Files\Epic Games\UE_5.6"
set "PROJECT=%~dp0..\SignalFromTheVoid.uproject"
set "BUILD=%UE_ROOT%\Engine\Build\BatchFiles\Build.bat"
set "EDITOR=%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%BUILD%" goto missing
if not exist "%EDITOR%" goto missing
set "SFV_ZEN_ARG="
if /I "%SFV_ZEN_IPV4%"=="1" (
    for %%T in (test pie nav coretest corepie coretransfer package) do if /I "%~1"=="%%T" goto localzen
    for %%T in (ch01 ch01pie ch01dx) do if /I "%~1"=="%%T" goto localzen
)
if /I "%SFV_ZEN_IPV4%"=="attached" set "SFV_ZEN_ARG=-NoZenAutoLaunch=127.0.0.1:8558"
for %%T in (ch01 ch01pie ch01dx) do if /I "%~1"=="%%T" goto chapter
if /I "%~1"=="build" goto build
if /I "%~1"=="game" goto game
if /I "%~1"=="clion" goto clion
if /I "%~1"=="db" goto db
if /I "%~1"=="editor" goto editor
if /I "%~1"=="play" goto play
if /I "%~1"=="r17" goto r17
if /I "%~1"=="test" goto test
if /I "%~1"=="pie" goto pie
if /I "%~1"=="nav" goto nav
if /I "%~1"=="coretransfer" goto coretransfer
if /I "%~1"=="corelow" goto corelow
if /I "%~1"=="corelow720" goto corelow720
for %%T in (qa profiles core coretest corepie coreqa corecontinue corebench) do if /I "%~1"=="%%T" goto verify
if /I "%~1"=="assets" goto assets
if /I "%~1"=="package" goto package
echo Chapter 01: ch01 ^| ch01pie ^| ch01dx
echo Usage: UE.bat build ^| game ^| db ^| clion ^| editor ^| r17 ^| play ^| test ^| pie ^| nav ^| assets ^| package ^| qa ^| profiles
echo Production: core ^| coretest ^| corepie ^| coreqa ^| corecontinue ^| corebench ^| corelow ^| corelow720 ^| coretransfer
exit /b 2
:localzen
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I "%~dp0LocalZen.py" "%~1"
exit /b %errorlevel%
:missing
echo Unreal Engine 5.6 not found. Check UE_ROOT and docs\BUILD_GUIDE.md.
exit /b 1
:build
call "%BUILD%" SignalFromTheVoidEditor Win64 Development -Project="%PROJECT%" -WaitMutex -MaxParallelActions=2
exit /b %errorlevel%
:game
call "%BUILD%" SignalFromTheVoid Win64 Development -Project="%PROJECT%" -WaitMutex -MaxParallelActions=2
exit /b %errorlevel%
:chapter
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I -B "%~dp0ChapterRoute.py" "%~1" "%EDITOR%"
exit /b %errorlevel%
:clion
if not defined CLION_EXE for /d %%D in ("%ProgramFiles%\JetBrains\CLion*") do if exist "%%D\bin\clion64.exe" set "CLION_EXE=%%D\bin\clion64.exe"
if not exist "%CLION_EXE%" (
    echo Set CLION_EXE to the full path of clion64.exe.
    exit /b 1
)
call :db
if errorlevel 1 exit /b 1
if not exist "%~dp0..\compile_commands.json" exit /b 1
start "" "%CLION_EXE%" "%~dp0..\compile_commands.json"
exit /b %errorlevel%
:db
call "%BUILD%" -Mode=GenerateClangDatabase SignalFromTheVoidEditor Win64 Development -Project="%PROJECT%" -OutputDir="%~dp0.." -Include=".../Source/SignalFromTheVoid/..." -NoExecCodeGenActions
exit /b %errorlevel%
:editor
start "" "%EDITOR%" "%PROJECT%" -dx11
exit /b %errorlevel%
:r17
start "" "%EDITOR%" "%PROJECT%" /Game/SFV/Maps/L_R17 -game -dx11 -windowed -ResX=1280 -ResY=720 -NoLiveCoding
exit /b %errorlevel%
:play
start "" "%EDITOR%" "%PROJECT%" -game -dx11 -windowed -ResX=1280 -ResY=720 -NoLiveCoding
exit /b %errorlevel%
:test
set "SFV_AUTOMATION_ID=%RANDOM%-%RANDOM%-%RANDOM%-%RANDOM%"
"%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJECT%" %SFV_ZEN_ARG% -game -nullrhi -unattended -nosound -NoLiveCoding -nop4 -ExecCmds="Automation RunTests SFV.Prototype.;SoftQuit" -SFVRunId=%SFV_AUTOMATION_ID% -stdout -FullStdOutLogOutput
if errorlevel 1 exit /b 1
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I "%~dp0VerifyAutomation.py" --log "%~dp0..\Saved\Logs\SignalFromTheVoid.log"
exit /b %errorlevel%
:pie
set "SFV_AUTOMATION_ID=%RANDOM%-%RANDOM%-%RANDOM%-%RANDOM%"
"%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJECT%" %SFV_ZEN_ARG% -nullrhi -RenderOffscreen -unattended -nosound -NoLiveCoding -nop4 -nosplash -LogCmds="LogAutomationTest Log" -culture=en -UserDir="%~dp0..\Saved\PIEQA" -ExecCmds="Automation RunTests SFV.Prototype.Witness;SoftQuit" -SFVRunId=%SFV_AUTOMATION_ID% -stdout -FullStdOutLogOutput
if errorlevel 1 exit /b 1
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I "%~dp0VerifyAutomation.py" --pie --log "%~dp0..\Saved\PIEQA\Saved\Logs\SignalFromTheVoid.log"
exit /b %errorlevel%
:nav
set "SFV_AUTOMATION_ID=%RANDOM%-%RANDOM%-%RANDOM%-%RANDOM%"
"%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJECT%" %SFV_ZEN_ARG% -game -nullrhi -unattended -nosound -NoLiveCoding -nop4 -SFVNavQA -ini:Engine:[/Script/NavigationSystem.RecastNavMesh]:RuntimeGeneration=Dynamic -UserDir="%~dp0..\Saved\NavQA" -ExecCmds="Automation RunTests SFV.Integration.Navigation;SoftQuit" -SFVRunId=%SFV_AUTOMATION_ID% -stdout -FullStdOutLogOutput
if errorlevel 1 exit /b 1
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I "%~dp0VerifyAutomation.py" --nav --log "%~dp0..\Saved\NavQA\Saved\Logs\SignalFromTheVoid.log"
exit /b %errorlevel%
:coretransfer
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I -B "%~dp0Production\Transfer\CheckTransfer.py" "%EDITOR%"
exit /b %errorlevel%
:corelow
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I -B "%~dp0MeasureLow.py" --resolution 1080
exit /b %errorlevel%
:corelow720
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I -B "%~dp0MeasureLow.py" --resolution 720
exit /b %errorlevel%
:verify
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I "%~dp0VerifyAutomation.py" --run "%~1" "%EDITOR%"
exit /b %errorlevel%
:assets
"%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" -I "%~dp0ValidateAssets.py"
exit /b %errorlevel%
:package
call :assets
if errorlevel 1 exit /b 1
call :build
if errorlevel 1 exit /b 1
call :test
if errorlevel 1 exit /b 1
call :verify coretest
if errorlevel 1 exit /b 1
call :game
if errorlevel 1 exit /b 1
call "%UE_ROOT%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%PROJECT%" -noP4 -platform=Win64 -clientconfig=Development -skipbuild -nocompileeditor -cook -map=/Game/SFV/Maps/L_Relay+/Game/SFV/Maps/L_R17+/Engine/Maps/Entry -stage -pak -iostore -archive -archivedirectory="%~dp0..\Builds\Production" -nodebuginfo -unattended -utf8output %SFV_ZEN_ARG%
if errorlevel 1 exit /b 1
call :verify launcher
exit /b %errorlevel%
