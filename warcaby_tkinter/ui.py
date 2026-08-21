"""Tkinter interface for the checkers game."""
from __future__ import annotations
import queue, threading, tkinter as tk
from tkinter import ttk, messagebox
from game import *
from engine import Engine, SearchInfo

LIGHT, DARK, SELECT, TARGET = "#ead9bd", "#7d4f35", "#f4c95d", "#76c893"
BOARD_SIZE = 640
SQUARE_SIZE = BOARD_SIZE // 8
PANEL_WIDTH = 320

class CheckersUI:
    def __init__(self, root):
        self.root = root; root.title("Warcaby 8×8 — English draughts")
        root.geometry("1020x700"); root.resizable(False, False); root.configure(bg="#20242b")
        self.board = initial_board(); self.side = WHITE; self.human_side = WHITE
        self.selected = None; self.thinking = False; self.engine = Engine(); self.events = queue.Queue()
        self.depth = tk.IntVar(value=5); self.first = tk.StringVar(value="Gracz")
        self.status = tk.StringVar(value="Twój ruch — białe")
        self.stats = {k: tk.StringVar(value="—") for k in ("eval","depth","nodes","cutoffs","time","nps","reason","best")}
        self._build(); self.draw(); root.after(50, self._poll)

    def _build(self):
        style = ttk.Style(); style.theme_use("clam")
        style.configure("TFrame", background="#20242b"); style.configure("TLabel", background="#20242b", foreground="#edf2f4", font=("Arial", 11))
        outer = ttk.Frame(self.root, padding=18); outer.pack(fill="both", expand=True)
        left = ttk.Frame(outer, width=BOARD_SIZE, height=BOARD_SIZE)
        left.pack(side="left", anchor="nw")
        left.pack_propagate(False)
        self.canvas = tk.Canvas(left, width=BOARD_SIZE, height=BOARD_SIZE, bg=DARK, highlightthickness=0)
        # Keep the board anchored to a constant left margin.  Centering it in
        # an expanding column made that margin change with the window width.
        self.canvas.pack(anchor="nw"); self.canvas.bind("<Button-1>", self.click)
        panel = ttk.Frame(outer, width=PANEL_WIDTH, height=BOARD_SIZE,
                          padding=(22, 5))
        panel.pack(side="left", fill="y", anchor="n")
        # Text in the live statistics must never resize or move the panel.
        panel.pack_propagate(False)
        ttk.Label(panel, text="WARCABY", font=("Arial", 22, "bold")).pack(anchor="w", pady=(0,15))
        ttk.Label(panel, textvariable=self.status, wraplength=250, font=("Arial", 12, "bold")).pack(anchor="w", pady=(0,15))
        ttk.Label(panel, text="Głębokość bazowa").pack(anchor="w")
        ttk.Spinbox(panel, from_=1, to=10, textvariable=self.depth, width=7).pack(anchor="w", pady=(3,12))
        ttk.Label(panel, text="Kto zaczyna").pack(anchor="w")
        ttk.Combobox(panel, values=("Gracz", "Komputer"), textvariable=self.first, state="readonly", width=14).pack(anchor="w", pady=(3,12))
        ttk.Button(panel, text="Nowa gra", command=self.restart).pack(fill="x", pady=(0,18))
        ttk.Separator(panel).pack(fill="x", pady=8)
        labels = (("Ocena AI","eval"),("Depth bazowy / rzeczywisty","depth"),("Węzły","nodes"),("Odcięcia alpha-beta","cutoffs"),("Czas","time"),("NPS","nps"),("Najlepszy ruch","best"),("Powód pogłębienia","reason"))
        for title, key in labels:
            ttk.Label(panel, text=title, foreground="#9fb3c8").pack(anchor="w", pady=(7,0))
            ttk.Label(panel, textvariable=self.stats[key], wraplength=260).pack(anchor="w")
        ttk.Label(panel, text="Zielone pola: legalne cele\nŻółte pole: wybrany pionek", foreground="#aeb8c2").pack(anchor="w", side="bottom", pady=10)

    def restart(self):
        if self.thinking: return
        self.board = initial_board(); self.selected = None
        self.human_side = WHITE if self.first.get() == "Gracz" else BLACK
        self.side = WHITE; self.draw()
        if self.human_side == BLACK: self._start_ai()
        else: self.status.set("Twój ruch — białe")

    def draw(self):
        if not hasattr(self, "canvas"): return
        self.canvas.delete("all"); s = SQUARE_SIZE
        moves = legal_moves(self.board, self.side) if not self.thinking else []
        targets = {m.path[-1] for m in moves if self.selected and m.path[0] == self.selected}
        for r in range(8):
            for c in range(8):
                color = LIGHT if (r+c)%2==0 else DARK
                if (r,c)==self.selected: color=SELECT
                elif (r,c) in targets: color=TARGET
                self.canvas.create_rectangle(c*s,r*s,(c+1)*s,(r+1)*s,fill=color,outline=color)
                p=self.board[r][c]
                if p != EMPTY:
                    fill="#f4f4f4" if p in (WM,WK) else "#20252b"; edge="#d6b15e" if p in (WK,BK) else "#111"
                    pad=s*.14; self.canvas.create_oval(c*s+pad,r*s+pad,(c+1)*s-pad,(r+1)*s-pad,fill=fill,outline=edge,width=4)
                    self.canvas.create_oval(c*s+pad*1.55,r*s+pad*1.55,(c+1)*s-pad*1.55,(r+1)*s-pad*1.55,outline="#9b7b45" if p in (WK,BK) else edge,width=2)
                    if p in (WK,BK): self.canvas.create_text((c+.5)*s,(r+.5)*s,text="♛",fill="#c89b3c",font=("Arial",int(s*.38),"bold"))

    def click(self, event):
        if self.thinking or self.side != self.human_side: return
        s = SQUARE_SIZE
        c,r=int(event.x/s),int(event.y/s)
        if not (0<=r<8 and 0<=c<8): return
        moves=legal_moves(self.board,self.side)
        candidates=[m for m in moves if self.selected and m.path[0]==self.selected and m.path[-1]==(r,c)]
        if candidates:
            self.board=apply_move(self.board,candidates[0]); self.side=opponent(self.side); self.selected=None; self.draw(); self._after_move(); return
        if owns(self.board[r][c],self.side) and any(m.path[0]==(r,c) for m in moves): self.selected=(r,c)
        else: self.selected=None
        self.draw()

    def _after_move(self):
        win=winner(self.board,self.side)
        if win:
            self.status.set("Wygrywają " + ("białe" if win==WHITE else "czarne")); messagebox.showinfo("Koniec gry",self.status.get()); return
        if self.side != self.human_side: self._start_ai()
        else: self.status.set("Twój ruch")

    def _start_ai(self):
        self.thinking=True; self.status.set("Komputer analizuje…"); self.draw(); board=self.board; depth=max(1,min(10,self.depth.get()))
        def work():
            move, info=self.engine.best_move(board,depth,lambda i:self.events.put(("info",i)), ai_side=self.side)
            self.events.put(("done",move,info))
        threading.Thread(target=work,daemon=True).start()

    def _show_info(self, i: SearchInfo):
        self.stats["eval"].set(f"{i.score:+d}"); self.stats["depth"].set(f"{i.base_depth} / {i.depth}")
        self.stats["nodes"].set(f"{i.nodes:,}".replace(","," ")); self.stats["cutoffs"].set(str(i.cutoffs))
        self.stats["time"].set(f"{i.elapsed:.3f} s"); self.stats["nps"].set(f"{i.nps:,}".replace(","," "))
        self.stats["reason"].set(i.reason); self.stats["best"].set(i.best_move.notation() if i.best_move else "—")
        self.status.set(f"Analiza depth {i.depth}: {self.stats['best'].get()}")

    def _poll(self):
        try:
            while True:
                event=self.events.get_nowait()
                if event[0]=="info": self._show_info(event[1])
                else:
                    _,move,info=event; self._show_info(info); self.thinking=False
                    if move: self.board=apply_move(self.board,move); self.side=opponent(self.side)
                    self.draw(); self._after_move()
        except queue.Empty: pass
        self.root.after(50,self._poll)
