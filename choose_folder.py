import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog


if __name__=='__main__':
    parent=tk.Tk()
    parent.withdraw()
    parent.attributes('-topmost',True)
    try:
        initial=Path(sys.argv[1])
        selected=filedialog.askdirectory(parent=parent,title='选择风暴英雄录像文件夹',
                                         initialdir=str(initial if initial.is_dir() else Path.home()),
                                         mustexist=True)
        sys.stdout.buffer.write(selected.encode('utf-8'))
    finally:
        parent.destroy()
