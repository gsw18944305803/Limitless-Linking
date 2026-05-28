@echo off
chcp 65001 >nul
title 无限链接 V5.0
cd /d "%~dp0"

set WEBVIEW2_OK=0
if exist "C:\Program Files (x86)\Microsoft\EdgeWebView\Application\*\msedgewebview2.exe" set WEBVIEW2_OK=1
reg query "HKLM\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" >nul 2>&1 && set WEBVIEW2_OK=1

if %WEBVIEW2_OK% equ 0 (
    echo WebView2 Runtime 未安装，正在打开下载页面...
    start "" "https://go.microsoft.com/fwlink/p/?LinkId=2124703"
    pause
)

start "" "无限链接 V5.0.exe"
exit
