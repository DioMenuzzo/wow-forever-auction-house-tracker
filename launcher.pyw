"""AH Forever: janela de controle.

Liga o servidor do painel e o coletor em segundo plano, mostra o que eles estão fazendo
e tem um botão para abrir o painel no navegador. Feche a janela para desligar tudo.

Windows: dois cliques em "AH Forever.bat" (ou neste arquivo).
Outros sistemas: python3 launcher.pyw
"""
from __future__ import annotations

import locale
import os
import queue
import socket
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk

BASE = Path(__file__).resolve().parent
PORT = 8000
URL = f"http://localhost:{PORT}"
IS_WIN = sys.platform.startswith("win")
NO_WINDOW = 0x08000000 if IS_WIN else 0  # CREATE_NO_WINDOW: sem janelas pretas de console

# ------------------------------------------------------------------ textos
TEXT = {
    "pt": {
        "title": "AH Forever",
        "subtitle": "Casa de leilões do WoW: Forever",
        "open": "Abrir painel",
        "server": "Servidor do painel",
        "collector": "Coletor de dados",
        "running": "ligado",
        "stopped": "desligado",
        "starting": "iniciando…",
        "start": "Ligar",
        "stop": "Desligar",
        "demo": "Usar dados de demonstração",
        "log": "Atividade",
        "env": "Editar .env",
        "folder": "Abrir pasta",
        "shortcut": "Criar atalho na área de trabalho",
        "shortcut_ok": "Atalho \"AH Forever\" criado na área de trabalho.",
        "shortcut_fail": "Não consegui criar o atalho:\n{err}",
        "no_env": "Credenciais da Blizzard não configuradas. Clique em \"Editar .env\" e preencha "
                  "BLIZZARD_CLIENT_ID e BLIZZARD_CLIENT_SECRET. Enquanto isso, o coletor fica desligado.",
        "env_created": "Criei o arquivo .env a partir do modelo. Preencha as duas chaves e salve.",
        "port_busy": "A porta {port} já está em uso. Talvez o painel já esteja aberto em outra janela.",
        "missing_deps": "Faltam bibliotecas do Python. Rode instalar.bat (ou: py -m pip install -r requirements.txt).",
        "demo_needs": "Gerando dados de demonstração…",
        "closing": "Desligando…",
        "lang": "EN",
    },
    "en": {
        "title": "AH Forever",
        "subtitle": "WoW: Forever auction house",
        "open": "Open dashboard",
        "server": "Dashboard server",
        "collector": "Data collector",
        "running": "running",
        "stopped": "stopped",
        "starting": "starting…",
        "start": "Start",
        "stop": "Stop",
        "demo": "Use demo data",
        "log": "Activity",
        "env": "Edit .env",
        "folder": "Open folder",
        "shortcut": "Create desktop shortcut",
        "shortcut_ok": "\"AH Forever\" shortcut created on your desktop.",
        "shortcut_fail": "Couldn't create the shortcut:\n{err}",
        "no_env": "Blizzard credentials are not set. Click \"Edit .env\" and fill in "
                  "BLIZZARD_CLIENT_ID and BLIZZARD_CLIENT_SECRET. The collector stays off until then.",
        "env_created": "Created .env from the template. Fill in both keys and save.",
        "port_busy": "Port {port} is already in use. The dashboard may already be open in another window.",
        "missing_deps": "Python libraries are missing. Run instalar.bat (or: py -m pip install -r requirements.txt).",
        "demo_needs": "Generating demo data…",
        "closing": "Shutting down…",
        "lang": "PT",
    },
}

# ------------------------------------------------------------------ cores
BG, SURFACE, BORDER = "#111111", "#1c1c1c", "#2e2e2e"
TEXT_1, TEXT_2, GOLD = "#efefef", "#9c9c9c", "#e2b44f"
GREEN, GRAY, AMBER = "#5ccf72", "#6f6f6f", "#e2b44f"


def credentials_ok() -> bool:
    env = BASE / ".env"
    if not env.exists():
        return False
    values = {}
    for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip()
    return bool(values.get("BLIZZARD_CLIENT_ID")) and bool(values.get("BLIZZARD_CLIENT_SECRET"))


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def python_for_children() -> str:
    """Usa python.exe (não pythonw.exe) para os processos filhos: o stdout funciona melhor."""
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe" and (exe.parent / "python.exe").exists():
        return str(exe.parent / "python.exe")
    return sys.executable


class Service:
    """Um processo em segundo plano (servidor ou coletor) com a saída enviada para o log."""

    def __init__(self, name: str, log_queue: queue.Queue):
        self.name = name
        self.log_queue = log_queue
        self.proc: subprocess.Popen | None = None
        self.stopping = False

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, args: list[str]) -> None:
        if self.running:
            return
        self.stopping = False
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        self.proc = subprocess.Popen(
            [python_for_children(), "-u", *args],
            cwd=BASE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW,
        )
        threading.Thread(target=self._pump, args=(self.proc,), daemon=True).start()

    def _pump(self, proc: subprocess.Popen) -> None:
        assert proc.stdout
        for raw in iter(proc.stdout.readline, b""):
            line = raw.decode("utf-8", errors="replace").rstrip()
            if line:
                self.log_queue.put((self.name, line))
        proc.wait()
        if not self.stopping:  # parou sozinho: mostra o código de saída para ajudar a achar o erro
            self.log_queue.put((self.name, f"[exit {proc.returncode}]"))

    def stop(self) -> None:
        if not self.running:
            return
        assert self.proc
        self.stopping = True
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        sys_lang = (locale.getlocale()[0] or os.environ.get("LANG", "")).lower()
        self.lang = "pt" if sys_lang.startswith("pt") or "portuguese" in sys_lang else "en"
        self.log_queue: queue.Queue = queue.Queue()
        self.server = Service("server", self.log_queue)
        self.collector = Service("collector", self.log_queue)
        self.demo = tk.BooleanVar(value=False)
        self.server_started_at = 0.0

        root.title("AH Forever")
        root.configure(bg=BG)
        root.geometry("720x520")
        root.minsize(560, 420)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        try:  # ícone da janela e da barra de tarefas
            self._icon = tk.PhotoImage(file=str(BASE / "assets" / "icon.png"))
            root.iconphoto(True, self._icon)
        except tk.TclError:
            pass
        self._style()
        self._build()
        self.refresh_texts()
        self.root.after(200, self.auto_start)
        self.root.after(150, self.poll)

    # ---------------------------------------------------------- aparência
    def _style(self) -> None:
        st = ttk.Style(self.root)
        st.theme_use("clam")
        st.configure(".", background=BG, foreground=TEXT_1, font=("Segoe UI", 10))
        st.configure("Card.TFrame", background=SURFACE)
        st.configure("Card.TLabel", background=SURFACE, foreground=TEXT_1)
        st.configure("Muted.TLabel", background=BG, foreground=TEXT_2)
        st.configure("CardMuted.TLabel", background=SURFACE, foreground=TEXT_2)
        st.configure("Title.TLabel", background=BG, foreground=GOLD, font=("Segoe UI", 18, "bold"))
        st.configure("TButton", background=SURFACE, foreground=TEXT_1, bordercolor=BORDER,
                     focusthickness=0, padding=(12, 6))
        st.map("TButton", background=[("active", "#2a2a2a"), ("disabled", SURFACE)],
               foreground=[("disabled", GRAY)])
        st.configure("Accent.TButton", background=GOLD, foreground="#1a1a1a",
                     font=("Segoe UI", 11, "bold"), padding=(18, 9))
        st.map("Accent.TButton", background=[("active", "#f0c763"), ("disabled", "#5a4a26")])
        st.configure("Link.TButton", background=BG, foreground=TEXT_2, padding=(6, 3), borderwidth=0)
        st.map("Link.TButton", foreground=[("active", TEXT_1)], background=[("active", BG)])
        st.configure("TCheckbutton", background=BG, foreground=TEXT_2)
        st.map("TCheckbutton", background=[("active", BG)], foreground=[("active", TEXT_1)])

    def _build(self) -> None:
        pad = {"padx": 18}
        top = ttk.Frame(self.root)
        top.pack(fill="x", pady=(16, 10), **pad)
        title_box = ttk.Frame(top)
        title_box.pack(side="left")
        ttk.Label(title_box, text="💰 AH Forever", style="Title.TLabel").pack(anchor="w")
        self.subtitle = ttk.Label(title_box, style="Muted.TLabel")
        self.subtitle.pack(anchor="w")
        self.lang_btn = ttk.Button(top, style="Link.TButton", command=self.toggle_lang, width=4)
        self.lang_btn.pack(side="right", anchor="n")
        self.open_btn = ttk.Button(top, style="Accent.TButton", command=self.open_dashboard)
        self.open_btn.pack(side="right", padx=(0, 10))

        # cartões de status
        cards = ttk.Frame(self.root)
        cards.pack(fill="x", **pad)
        cards.columnconfigure((0, 1), weight=1, uniform="c")
        self.server_card = self._card(cards, 0, self.toggle_server)
        self.collector_card = self._card(cards, 1, self.toggle_collector)

        opts = ttk.Frame(self.root)
        opts.pack(fill="x", pady=(10, 0), **pad)
        self.demo_chk = ttk.Checkbutton(opts, variable=self.demo, command=self.on_demo_toggle)
        self.demo_chk.pack(side="left")

        self.notice = tk.Label(self.root, bg="#2a2416", fg=AMBER, anchor="w", justify="left",
                               font=("Segoe UI", 9), padx=10, pady=6, wraplength=660)

        # barra de baixo empacotada antes do log, para nunca ser espremida
        self.bottom = ttk.Frame(self.root)
        self.bottom.pack(side="bottom", fill="x", pady=(8, 12), **pad)

        # log
        self.log_title = ttk.Label(self.root, style="Muted.TLabel")
        self.log_title.pack(anchor="w", pady=(12, 4), **pad)
        frame = tk.Frame(self.root, bg=BORDER, bd=0)
        frame.pack(fill="both", expand=True, **pad)
        self.log = tk.Text(frame, bg="#0c0c0c", fg=TEXT_1, insertbackground=TEXT_1, relief="flat",
                           font=("Consolas", 9), wrap="word", padx=10, pady=8, state="disabled",
                           highlightthickness=0)
        scroll = ttk.Scrollbar(frame, command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        self.log.tag_configure("server", foreground="#7fb6f0")
        self.log.tag_configure("collector", foreground="#d6b46a")
        self.log.tag_configure("app", foreground=TEXT_2)
        self.log.tag_configure("error", foreground="#eb6263")

        bottom = self.bottom
        self.env_btn = ttk.Button(bottom, style="Link.TButton", command=self.edit_env)
        self.env_btn.pack(side="left")
        self.folder_btn = ttk.Button(bottom, style="Link.TButton", command=lambda: self.open_path(BASE))
        self.folder_btn.pack(side="left")
        self.shortcut_btn = ttk.Button(bottom, style="Link.TButton", command=self.create_shortcut)
        if IS_WIN:
            self.shortcut_btn.pack(side="left")

    def _card(self, parent: ttk.Frame, col: int, command) -> dict:
        f = ttk.Frame(parent, style="Card.TFrame", padding=(14, 10))
        f.grid(row=0, column=col, sticky="ew", padx=(0, 8) if col == 0 else (8, 0))
        name = ttk.Label(f, style="CardMuted.TLabel")
        name.grid(row=0, column=0, sticky="w")
        status_row = ttk.Frame(f, style="Card.TFrame")
        status_row.grid(row=1, column=0, sticky="w", pady=(2, 0))
        dot = tk.Label(status_row, text="●", bg=SURFACE, fg=GRAY, font=("Segoe UI", 12))
        dot.pack(side="left")
        status = ttk.Label(status_row, style="Card.TLabel", font=("Segoe UI", 11, "bold"))
        status.pack(side="left", padx=(4, 0))
        btn = ttk.Button(f, command=command, width=10)
        btn.grid(row=0, column=1, rowspan=2, sticky="e")
        f.columnconfigure(0, weight=1)
        return {"name": name, "dot": dot, "status": status, "btn": btn}

    def t(self, key: str, **kw) -> str:
        return TEXT[self.lang][key].format(**kw)

    def refresh_texts(self) -> None:
        self.subtitle.configure(text=self.t("subtitle"))
        self.open_btn.configure(text=self.t("open"))
        self.lang_btn.configure(text=self.t("lang"))
        self.server_card["name"].configure(text=self.t("server"))
        self.collector_card["name"].configure(text=self.t("collector"))
        self.demo_chk.configure(text=self.t("demo"))
        self.log_title.configure(text=self.t("log"))
        self.env_btn.configure(text=self.t("env"))
        self.folder_btn.configure(text=self.t("folder"))
        self.shortcut_btn.configure(text=self.t("shortcut"))
        self.update_status()

    def toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "pt" else "pt"
        self.refresh_texts()

    # ---------------------------------------------------------- serviços
    def auto_start(self) -> None:
        self.start_server()
        if credentials_ok():
            self.start_collector()
        self.update_notice()

    def start_server(self) -> None:
        if port_in_use(PORT) and not self.server.running:
            self.write("app", self.t("port_busy", port=PORT), "error")
            return
        args = ["api.py"]
        if self.demo.get():
            if not (BASE / "data" / "demo.sqlite").exists():
                self.write("app", self.t("demo_needs"))
                subprocess.run([python_for_children(), "demo_data.py"], cwd=BASE, creationflags=NO_WINDOW)
            args.append("--demo")
        self.server.start(args)
        self.server_started_at = time.time()

    def start_collector(self) -> None:
        if not credentials_ok():
            self.update_notice()
            return
        self.collector.start(["collector.py", "--loop"])

    def toggle_server(self) -> None:
        if self.server.running:
            self.server.stop()
        else:
            self.start_server()
        self.update_status()

    def toggle_collector(self) -> None:
        if self.collector.running:
            self.collector.stop()
        else:
            self.start_collector()
        self.update_status()

    def on_demo_toggle(self) -> None:
        if self.server.running:
            self.server.stop()
        if self.demo.get() and self.collector.running:
            self.collector.stop()
        self.start_server()
        self.update_status()
        self.update_notice()

    # ---------------------------------------------------------- ações
    def open_dashboard(self) -> None:
        if not self.server.running:
            self.start_server()
            self.root.after(1500, lambda: webbrowser.open(URL))
        else:
            webbrowser.open(URL)

    def edit_env(self) -> None:
        env = BASE / ".env"
        if not env.exists():
            example = BASE / ".env.example"
            env.write_text(example.read_text(encoding="utf-8") if example.exists() else
                           "BLIZZARD_CLIENT_ID=\nBLIZZARD_CLIENT_SECRET=\n", encoding="utf-8")
            self.write("app", self.t("env_created"))
        if IS_WIN:
            subprocess.Popen(["notepad.exe", str(env)])
        else:
            self.open_path(env)

    def open_path(self, path: Path) -> None:
        if IS_WIN:
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])

    def create_shortcut(self) -> None:
        """Cria um atalho .lnk na área de trabalho apontando para o launcher (sem console)."""
        target = Path(sys.executable)
        pyw = target.with_name("pythonw.exe")
        if pyw.exists():
            target = pyw
        ps = (
            "$s=(New-Object -ComObject WScript.Shell);"
            "$d=[Environment]::GetFolderPath('Desktop');"
            "$l=$s.CreateShortcut((Join-Path $d 'AH Forever.lnk'));"
            f"$l.TargetPath='{target}';"
            f"$l.Arguments='\"{BASE / 'launcher.pyw'}\"';"
            f"$l.WorkingDirectory='{BASE}';"
            f"$l.IconLocation='{BASE / 'assets' / 'icon.ico'}';"
            "$l.Save()"
        )
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True,
                           creationflags=NO_WINDOW, capture_output=True, timeout=20)
            messagebox.showinfo("AH Forever", self.t("shortcut_ok"))
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("AH Forever", self.t("shortcut_fail", err=exc))

    # ---------------------------------------------------------- atualização da tela
    def update_notice(self) -> None:
        if not credentials_ok() and not self.demo.get():
            self.notice.configure(text=self.t("no_env"))
            if not self.notice.winfo_ismapped():
                self.notice.pack(fill="x", padx=18, pady=(10, 0), before=self.log_title)
        else:
            self.notice.pack_forget()

    def update_status(self) -> None:
        for svc, card in ((self.server, self.server_card), (self.collector, self.collector_card)):
            if svc.running:
                booting = svc is self.server and time.time() - self.server_started_at < 2.5
                card["dot"].configure(fg=AMBER if booting else GREEN)
                card["status"].configure(text=self.t("starting" if booting else "running"))
                card["btn"].configure(text=self.t("stop"))
            else:
                card["dot"].configure(fg=GRAY)
                card["status"].configure(text=self.t("stopped"))
                card["btn"].configure(text=self.t("start"))
        demo = self.demo.get()
        self.collector_card["btn"].state(["disabled"] if demo or not credentials_ok() else ["!disabled"])

    def write(self, source: str, line: str, tag: str | None = None) -> None:
        stamp = time.strftime("%H:%M:%S")
        label = {"server": "server   ", "collector": "collector", "app": "app      "}[source]
        if tag is None:
            low = line.lower()
            tag = "error" if ("erro" in low or "error" in low or "traceback" in low) else source
        if "modulenotfounderror" in line.lower():
            self.write("app", self.t("missing_deps"), "error")
        self.log.configure(state="normal")
        self.log.insert("end", f"{stamp}  {label}  {line}\n", tag)
        lines = int(self.log.index("end-1c").split(".")[0])
        if lines > 2000:
            self.log.delete("1.0", f"{lines - 2000}.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def poll(self) -> None:
        try:
            while True:
                source, line = self.log_queue.get_nowait()
                # o uvicorn registra cada requisição do navegador; esconde para não poluir o log
                if '"GET /' in line and " 200" in line:
                    continue
                self.write(source, line)
        except queue.Empty:
            pass
        self.update_status()
        self._ticks = getattr(self, "_ticks", 0) + 1
        if self._ticks % 10 == 0:  # a cada ~3 s, vê se o .env foi preenchido
            self.update_notice()
        self.root.after(300, self.poll)

    def on_close(self) -> None:
        self.write("app", self.t("closing"))
        self.root.update_idletasks()
        self.collector.stop()
        self.server.stop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
