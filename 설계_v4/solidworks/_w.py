import win32gui, win32process, sys
pid = int(open('_sw_pid.txt').read())
def cb(h, _):
    if win32gui.IsWindowVisible(h) and win32process.GetWindowThreadProcessId(h)[1] == pid:
        t = win32gui.GetWindowText(h); c = win32gui.GetClassName(h)
        if t or c == '#32770':
            print(c[:12], '|', t[:110])
            if c == '#32770':
                def ch(x, _): 
                    s = win32gui.GetWindowText(x)
                    if s: print('     ', win32gui.GetClassName(x), s[:150])
                win32gui.EnumChildWindows(h, ch, None)
win32gui.EnumWindows(cb, None)
