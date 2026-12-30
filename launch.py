import socket, threading, webbrowser, sys, uvicorn, provider
from settings import URL, PORT
from app import api
from analytics_engine import report


def open_dialog():
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("CausalIQ 3.0.1  |  Groq sign-in")
    root.resizable(False, False)
    box = ttk.Frame(root, padding=20)
    box.pack()
    ttk.Label(box, text="Connect CausalIQ to Groq", font=("Segoe UI", 14, "bold")).pack(
        anchor="w"
    )
    ttk.Label(box, text="Copy your API key, then click Paste key or use Ctrl+V.").pack(
        anchor="w", pady=8
    )
    entry = ttk.Entry(box, width=52, show="*", exportselection=False)
    entry.pack(fill="x")
    status = tk.StringVar(value="The app keeps the key in memory for this run only.")
    ttk.Label(box, textvariable=status, wraplength=380).pack(anchor="w", pady=10)
    actions = ttk.Frame(box)
    actions.pack(fill="x")
    connected = False

    def paste(event=None):
        try:
            value = root.clipboard_get().strip()
        except tk.TclError:
            status.set("Copy your key first, then click Paste key.")
            return "break"
        entry.delete(0, "end")
        entry.insert(0, value)
        status.set(
            "Key pasted. Click Connect."
            if value
            else "Clipboard empty. Copy the key again."
        )
        return "break"

    def connect(event=None):
        nonlocal connected
        token = entry.get().strip()
        if (
            not token.startswith("gsk_")
            or not token.isascii()
            or not token.isprintable()
            or " " in token
        ):
            status.set("Copy the complete Groq key beginning with gsk_ and try again.")
            return
        status.set("Checking access with Groq...")
        root.update_idletasks()
        error = provider.connect(token)
        entry.delete(0, "end")
        if error:
            status.set(error.replace("Restart and enter", "Please enter"))
            return
        connected = True
        root.destroy()

    ttk.Button(actions, text="Paste key", command=paste).pack(side="left")
    ttk.Button(actions, text="Connect", command=connect).pack(side="right")
    ttk.Button(actions, text="Use local mode", command=root.destroy).pack(
        side="right", padx=6
    )
    entry.bind("<Control-v>", paste)
    root.bind("<Return>", connect)
    root.bind("<Escape>", lambda e: root.destroy())
    entry.focus_set()
    root.lift()
    root.mainloop()
    return connected


if __name__ == "__main__":
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", PORT)) == 0:
            raise SystemExit(
                f"Port {PORT} already in use. Stop the previous server first."
            )
    if "--groq" in sys.argv:
        open_dialog()
    print("CausalIQ 3.0.1 |", "Groq available" if provider.key() else "Local mode")
    print("Preparing experiment. Keep this window open.")
    report()
    print(URL)
    threading.Timer(1.5, webbrowser.open, args=(URL,)).start()
    uvicorn.run(api, host="127.0.0.1", port=PORT)
