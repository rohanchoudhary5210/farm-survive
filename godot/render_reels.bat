@echo off
rem Renders the reels into godot\reels\ as MP4 (1080x1920, 30 fps).
rem The game window opens small and off screen while it renders.
cd /d "%~dp0"
set GODOT=C:\Users\Asus\Downloads\Godot_v4.7-stable_win64.exe\Godot_v4.7-stable_win64_console.exe
if not exist reels mkdir reels
copy /y reel_override.cfg override.cfg >nul
for %%R in (story pov) do (
  echo Rendering %%R ...
  "%GODOT%" --path . --write-movie reels\%%R.avi --fixed-fps 30 --position -4000,-4000 -- reel=%%R
  ffmpeg -y -loglevel error -i reels\%%R.avi -c:v libx264 -preset slow -crf 23 -maxrate 12M -bufsize 24M -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 160k -movflags +faststart reels\%%R.mp4
  if exist reels\%%R.mp4 del reels\%%R.avi
)
del override.cfg
echo Done: reels\story.mp4 and reels\pov.mp4
