Set WshShell = CreateObject("WScript.Shell")
    ' Run standard python.exe but with window style 0 (completely hidden)
    WshShell.Run """C:\Users\yashs\AppData\Local\Programs\Python\Python313\python.exe"" ""F:\Mark-XXXIX-OR-main new\Mark-XXXIX-OR-main\listener.pyw""", 0, False