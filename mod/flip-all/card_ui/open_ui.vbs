' open_ui.vbs - desktop launcher for the card_ui page (http://127.0.0.1:8765/).
' Clicking the desktop shortcut runs this file: if the local server is not up, it
' starts server.py hidden with --lan (phone browser on the same Wi-Fi, pairing key
' required), waits for it, then opens the page in the default browser. It uses
' python.exe hidden because the Windows Firewall allows python.exe (pythonw.exe is
' blocked on Public networks). Run with --check to test the server start only (no browser).
Option Explicit
Dim fso, sh, here, url, checkOnly, arg, py, i
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
here = fso.GetParentFolderName(WScript.ScriptFullName)
url = "http://127.0.0.1:8765/"
checkOnly = False
For Each arg In WScript.Arguments
  If LCase(arg) = "--check" Then checkOnly = True
Next

Function ServerUp(ByVal needLan)
  Dim x, mode
  ServerUp = False
  On Error Resume Next
  Set x = CreateObject("WinHttp.WinHttpRequest.5.1")
  x.SetTimeouts 1000, 1000, 1000, 1000
  x.Open "GET", url, False
  x.Send
  If Err.Number = 0 Then
    ' A 200 from some other program on this port is not our page: check the title.
    If x.Status = 200 Then
      If InStr(x.ResponseText, "Card filter") > 0 Then
        If Not needLan Then
          ServerUp = True
        Else
          mode = x.GetResponseHeader("X-Card-UI-Mode")
          If LCase(Trim(mode)) = "lan" Then ServerUp = True
        End If
      End If
    End If
  End If
  On Error GoTo 0
End Function

If Not ServerUp(True) Then
  If ServerUp(False) Then
    ' Our page is on 8765 but in loopback-only mode: the phone link is off.
    If Not checkOnly Then
      MsgBox "A card_ui server is already running on port 8765 without --lan, so the phone link is off." & vbCrLf & _
        "Stop that server (close its terminal or restart the computer), then open this shortcut again.", 48, "Card filter & chip picker"
    End If
    WScript.Quit 1
  End If
  If fso.FileExists("C:\Python315\python.exe") Then
    py = """C:\Python315\python.exe"""
  Else
    py = "python"
  End If
  sh.CurrentDirectory = here
  ' Window style 0 = hidden console; False = do not wait for the server to exit.
  sh.Run py & " """ & here & "\server.py"" --port 8765 --no-browser --lan", 0, False
  For i = 1 To 40
    WScript.Sleep 500
    If ServerUp(True) Then Exit For
  Next
End If

If Not ServerUp(True) Then
  If Not checkOnly Then
    MsgBox "The card UI server did not start on port 8765 with LAN access." & vbCrLf & _
      "Port 8765 may be used by another program. Run start.sh --lan or check that Python is installed.", 48, "Card filter & chip picker"
  End If
  WScript.Quit 1
End If

' Shell.Run on an http URL opens it in the default browser.
If Not checkOnly Then sh.Run url, 1, False
WScript.Quit 0
