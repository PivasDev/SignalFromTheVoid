@echo off
setlocal
if not defined UE_ROOT for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.6" /v InstalledDirectory 2^>nul') do set "UE_ROOT=%%B"
if not defined UE_ROOT if exist "C:\Program Files\Epic Games\UE_5.6\Engine\Build\Build.version" set "UE_ROOT=C:\Program Files\Epic Games\UE_5.6"
if not defined UE_ROOT set "UE_ROOT=%USERPROFILE%\Epic Games\UE_5.6"
set "EDITOR=%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
set "PYTHON=%UE_ROOT%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe"
for %%I in ("%~dp0..\..\..") do set "ROOT=%%~fI"
if not exist "%EDITOR%" goto missing
if not exist "%PYTHON%" goto missing
"%PYTHON%" -I -B -c "import json,sys; v=json.load(open(sys.argv[1],encoding='utf-8-sig')); sys.exit(tuple(v[k] for k in ('MajorVersion','MinorVersion','PatchVersion','Changelist'))!=(5,6,1,44394996))" "%UE_ROOT%\Engine\Build\Build.version"
if errorlevel 1 goto missing
if not exist "%ROOT%\Content\SFV\Production\Chapter01\L_Descent.umap" goto nolevel
if not exist "%ROOT%\Source\SignalFromTheVoid\Private\Production\SFVProductionMode.h" goto nocore
if not exist "%ROOT%\Binaries\Win64\UnrealEditor-SignalFromTheVoid.dll" (
    call "%ROOT%\Scripts\UE.bat" build
    if errorlevel 1 exit /b 1
)
start "" "%EDITOR%" "%ROOT%\SignalFromTheVoid.uproject" /Game/SFV/Production/Chapter01/L_Descent -game -dx11 -windowed -ResX=1920 -ResY=1080 -NoLiveCoding -ddc=InstalledNoZenLocalFallback -ExecCmds="sg.ViewDistanceQuality 3,sg.AntiAliasingQuality 3,sg.ShadowQuality 3,sg.PostProcessQuality 3,sg.TextureQuality 3,sg.EffectsQuality 3,sg.ReflectionQuality 3,sg.ShadingQuality 3,r.ScreenPercentage 100,r.ScreenPercentage,sg.ShadowQuality,sg.TextureQuality,sg.PostProcessQuality,sg.ReflectionQuality" %*
exit /b %errorlevel%
:missing
echo Set UE_ROOT to UE 5.6.1 CL 44394996.
exit /b 1
:nolevel
echo L_Descent is missing. Run git lfs pull in the environment checkout.
exit /b 1
:nocore
echo See docs\Production\Environment\Descent56\README.md to prepare the production player in a separate worktree.
exit /b 1
