"""Interactive teaching simulation of PPP LCP and NCP negotiation.

Run with: python3 ppp_lcp_ncp_simulator.py

This visual teaching aid uses only Python's standard library (Tkinter). It is
not a complete PPP implementation and does not send network traffic.
"""

import tkinter as tk
from tkinter import ttk

BG = "#0b1220"
PANEL = "#111c2f"
PANEL_2 = "#16243a"
TEXT = "#e6edf7"
MUTED = "#9db0c9"
CYAN = "#51d6e8"
GREEN = "#54d69a"
YELLOW = "#f6c85f"
PINK = "#f28ba8"


class PppSimulator:
    def __init__(self, root):
        self.root = root
        root.title("PPP LCP + NCP | Interactive Protocol Simulation")
        root.geometry("1120x760")
        root.minsize(930, 650)
        root.configure(bg=BG)

        self.network = tk.StringVar(value="IPv4 (IPCP)")
        self.auth = tk.BooleanVar(value=True)
        self.events = []
        self.index = -1
        self.running = False
        self.auto_id = None
        self.audience_window = None
        self.audience_trace = None
        self.audience_font_size = 18
        self.audience_fullscreen = False

        self._build_ui()
        self.reset()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG, padx=22, pady=15)
        header.pack(fill="x")
        tk.Label(header, text="PPP LINK SETUP", bg=BG, fg=CYAN,
                 font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        tk.Label(header, text="LCP opens the link. NCP prepares the network.",
                 bg=BG, fg=TEXT, font=("TkDefaultFont", 22, "bold")).pack(anchor="w", pady=(3, 2))
        tk.Label(header, text="Step through a point-to-point session and inspect each control message.",
                 bg=BG, fg=MUTED, font=("TkDefaultFont", 11)).pack(anchor="w")

        controls = tk.Frame(self.root, bg=PANEL, padx=16, pady=10)
        controls.pack(fill="x", padx=18, pady=(0, 12))
        tk.Label(controls, text="Network layer", bg=PANEL, fg=MUTED).pack(side="left")
        chooser = ttk.Combobox(controls, textvariable=self.network, state="readonly",
                               values=("IPv4 (IPCP)", "IPv6 (IPv6CP)"), width=17)
        chooser.pack(side="left", padx=(8, 18))
        chooser.bind("<<ComboboxSelected>>", lambda _event: self.reset())
        tk.Checkbutton(controls, text="Include optional CHAP authentication",
                       variable=self.auth, command=self.reset, bg=PANEL, fg=TEXT,
                       selectcolor=PANEL_2, activebackground=PANEL, activeforeground=TEXT,
                       font=("TkDefaultFont", 10)).pack(side="left")
        self.step_button = tk.Button(controls, text="Next step  ▶", command=self.next_step,
                                     bg=CYAN, fg=BG, activebackground="#8de9f3",
                                     relief="flat", padx=15, pady=7,
                                     font=("TkDefaultFont", 10, "bold"))
        self.step_button.pack(side="right", padx=(8, 0))
        self.play_button = tk.Button(controls, text="▶  Auto play", command=self.toggle_play,
                                     bg=PANEL_2, fg=TEXT, activebackground="#243653",
                                     relief="flat", padx=13, pady=7,
                                     font=("TkDefaultFont", 10, "bold"))
        self.play_button.pack(side="right", padx=5)
        tk.Button(controls, text="↺  Reset", command=self.reset, bg=PANEL_2, fg=TEXT,
                  activebackground="#243653", relief="flat", padx=13, pady=7,
                  font=("TkDefaultFont", 10, "bold")).pack(side="right", padx=5)

        phase_row = tk.Frame(self.root, bg=BG)
        phase_row.pack(fill="x", padx=20, pady=(0, 12))
        self.phase_labels = []
        for title in ("1  LCP LINK", "2  AUTHENTICATION", "3  NCP NETWORK", "4  DATA / CLOSE"):
            label = tk.Label(phase_row, text=title, bg=PANEL, fg=MUTED,
                             padx=12, pady=9, font=("TkDefaultFont", 9, "bold"))
            label.pack(side="left", fill="x", expand=True, padx=3)
            self.phase_labels.append(label)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=(0, 18))
        left = tk.Frame(body, bg=PANEL, padx=14, pady=12)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right = tk.Frame(body, bg=PANEL, padx=15, pady=13, width=360)
        right.pack(side="right", fill="both", expand=False, padx=(8, 0))
        right.pack_propagate(False)

        tk.Label(left, text="THE PPP SESSION", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        self.canvas = tk.Canvas(left, bg=PANEL, highlightthickness=0, height=220)
        self.canvas.pack(fill="x", pady=(8, 8))
        self._draw_link()
        self.current_summary = tk.Label(left, text="Ready to start. Select Next step or Auto play.",
                                        bg=PANEL_2, fg=TEXT, padx=12, pady=12,
                                        justify="left", anchor="w", wraplength=650,
                                        font=("TkDefaultFont", 11))
        self.current_summary.pack(fill="x", pady=(0, 10))

        trace_header = tk.Frame(left, bg=PANEL)
        trace_header.pack(fill="x")
        tk.Label(trace_header, text="MESSAGE TRACE", bg=PANEL, fg=MUTED,
                 font=("TkDefaultFont", 9, "bold")).pack(side="left")
        tk.Button(trace_header, text="Audience view ↗", command=self.open_audience_view,
                  bg=PANEL_2, fg=CYAN, activebackground="#243653", relief="flat",
                  padx=10, pady=4, font=("TkDefaultFont", 9, "bold")).pack(side="right")
        trace_box = tk.Frame(left, bg=PANEL_2)
        trace_box.pack(fill="both", expand=True, pady=(5, 0))
        self.trace = tk.Text(trace_box, bg=PANEL_2, fg=TEXT, insertbackground=TEXT,
                             relief="flat", wrap="word", padx=10, pady=8,
                             font=("TkFixedFont", 10), state="disabled")
        self.trace.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(trace_box, command=self.trace.yview)
        scroll.pack(side="right", fill="y")
        self.trace.configure(yscrollcommand=scroll.set)
        self._configure_trace_tags(self.trace)

        tk.Label(right, text="PACKET INSPECTOR", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        self.packet_protocol = self._inspector_row(right, "Protocol", "—")
        self.packet_code = self._inspector_row(right, "Code / message", "—")
        self.packet_id = self._inspector_row(right, "Identifier", "—")
        self.packet_payload = self._inspector_row(right, "Option / payload", "—")
        ttk.Separator(right).pack(fill="x", pady=11)
        tk.Label(right, text="WHAT TO NOTICE", bg=PANEL, fg=YELLOW,
                 font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.explain = tk.Label(right,
                                text="Each PPP control packet has a protocol field. It tells the receiver which control protocol interprets the payload.",
                                bg=PANEL, fg=MUTED, justify="left", anchor="nw",
                                wraplength=315, font=("TkDefaultFont", 10))
        self.explain.pack(fill="x", pady=(7, 14))
        ttk.Separator(right).pack(fill="x", pady=8)
        tk.Label(right, text="STATE", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.state = tk.Label(right, text="LCP: Closed\nAuthentication: not started\nNCP: Closed",
                              bg=PANEL_2, fg=TEXT, justify="left", anchor="w",
                              padx=11, pady=10, font=("TkFixedFont", 10))
        self.state.pack(fill="x", pady=(6, 0))

    def _configure_trace_tags(self, widget):
        widget.tag_configure("LCP", foreground=CYAN)
        widget.tag_configure("NCP", foreground=GREEN)
        widget.tag_configure("NOTE", foreground=YELLOW)

    def _inspector_row(self, parent, title, initial):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", pady=5)
        tk.Label(row, text=title, bg=PANEL, fg=MUTED,
                 font=("TkDefaultFont", 9)).pack(anchor="w")
        value = tk.Label(row, text=initial, bg=PANEL_2, fg=TEXT, anchor="w",
                         padx=9, pady=7, wraplength=310, justify="left",
                         font=("TkFixedFont", 9))
        value.pack(fill="x", pady=(3, 0))
        return value

    def _draw_link(self, active=None, direction=None):
        c = self.canvas
        c.delete("all")
        c.update_idletasks()
        width = max(c.winfo_width(), 560)
        y = 82
        c.create_line(90, y, width - 90, y, fill="#415471", width=5)
        for x, name, subtitle in ((70, "DEVICE A", "Client / router"),
                                  (width - 70, "DEVICE B", "Peer / provider")):
            c.create_rectangle(x - 58, y - 34, x + 58, y + 34, fill=PANEL_2,
                               outline=CYAN if name == active else "#415471", width=2)
            c.create_text(x, y - 4, text=name, fill=TEXT,
                          font=("TkDefaultFont", 10, "bold"))
            c.create_text(x, y + 14, text=subtitle, fill=MUTED,
                          font=("TkDefaultFont", 8))
        c.create_text(width / 2, y + 55, text="PPP point-to-point link", fill=MUTED,
                      font=("TkDefaultFont", 9))
        if direction:
            x1, x2 = (145, width - 145) if direction == "A→B" else (width - 145, 145)
            c.create_line(x1, y - 47, x2, y - 47, fill=YELLOW, width=3,
                          arrow=tk.LAST, arrowshape=(10, 12, 5))
            c.create_text(width / 2, y - 61, text=direction, fill=YELLOW,
                          font=("TkDefaultFont", 9, "bold"))
        c.create_text(width / 2, 190,
                      text="LCP negotiates this link  →  NCP configures the network protocol",
                      fill=CYAN, font=("TkDefaultFont", 9, "bold"))

    def _make_events(self):
        ipv4 = self.network.get().startswith("IPv4")
        ncp, protocol = ("IPCP", "0x8021") if ipv4 else ("IPv6CP", "0x8057")
        proposal = "MRU 1492, authentication CHAP" if self.auth.get() else "MRU 1492"
        initial = "MRU 1600, authentication CHAP" if self.auth.get() else "MRU 1600"
        events = [
            ("A→B", "LCP", "0xC021", "Configure-Request (Code 1)", "ID 1", initial,
             "Device A proposes its receive limit (MRU). An MRU in a Configure-Request describes what its sender can receive.",
             "LCP: Request-Sent at A; negotiation in progress."),
            ("B→A", "LCP", "0xC021", "Configure-Nak (Code 3)", "ID 1", "Suggested MRU 1492",
             "B understands the MRU option but asks A to use 1492. A Nak suggests a value; it does not open the link.",
             "LCP: A revises its proposal."),
            ("A→B", "LCP", "0xC021", "Configure-Request (Code 1)", "ID 2", proposal,
             "A retries with the suggested value. Configure options are negotiated independently in each direction.",
             "LCP: A's request is waiting for an Ack."),
            ("B→A", "LCP", "0xC021", "Configure-Ack (Code 2)", "ID 2", "Exact copy of A's accepted options",
             "B accepts A's complete request. An Ack must match the options exactly; it acknowledges A's direction only.",
             "LCP: A→B direction accepted; B still proposes its own settings."),
            ("B→A", "LCP", "0xC021", "Configure-Request (Code 1)", "ID 7", proposal,
             "B proposes its own receive settings. Both peers need their own request acknowledged before LCP is Opened.",
             "LCP: B's request is waiting for an Ack."),
            ("A→B", "LCP", "0xC021", "Configure-Ack (Code 2)", "ID 7", "Exact copy of B's accepted options",
             "A acknowledges B's request. Both directions completed Configure negotiation: LCP is Opened.",
             "LCP: Opened at both peers."),
        ]
        if self.auth.get():
            events.extend([
                ("B→A", "AUTH", "CHAP 0xC223", "Challenge", "ID 3", "Fresh challenge value",
                 "Authentication is optional. CHAP runs after LCP opens; this demo illustrates the exchange, not real cryptography.",
                 "LCP: Opened. CHAP: challenge sent."),
                ("A→B", "AUTH", "CHAP 0xC223", "Response", "ID 3", "Response derived from challenge and shared secret",
                 "A responds to the challenge. CHAP does not send the shared password itself. The response calculation is omitted.",
                 "LCP: Opened. CHAP: response received."),
                ("B→A", "AUTH", "CHAP 0xC223", "Success", "ID 3", "Peer authenticated",
                 "B accepts A's response. NCP can now configure a network layer.",
                 "LCP: Opened. CHAP: success."),
            ])
        if ipv4:
            events.extend([
                ("A→B", "NCP", protocol, f"{ncp} Configure-Request (Code 1)", "ID 10", "IP address 0.0.0.0",
                 "IPCP is an NCP for IPv4. A asks for an address; LCP already opened the PPP link.",
                 "LCP: Opened. IPCP: Request-Sent."),
                ("B→A", "NCP", protocol, f"{ncp} Configure-Nak (Code 3)", "ID 10", "Suggested IPv4 address 10.0.0.2",
                 "B suggests an address for A. NCP configures network details without renegotiating LCP.",
                 "LCP: Opened. IPCP: A should retry with the suggested address."),
                ("A→B", "NCP", protocol, f"{ncp} Configure-Request (Code 1)", "ID 11", "IP address 10.0.0.2",
                 "A retries with the assigned address.", "LCP: Opened. IPCP: waiting for Ack."),
                ("B→A", "NCP", protocol, f"{ncp} Configure-Ack (Code 2)", "ID 11", "Accepted IPv4 address 10.0.0.2",
                 "B accepts A's IPv4 option. The other direction is negotiated separately; this exchange shows A's result.",
                 "LCP: Opened. IPCP: A's IPv4 setup accepted."),
            ])
        else:
            events.extend([
                ("A→B", "NCP", protocol, f"{ncp} Configure-Request (Code 1)", "ID 10", "Interface-Identifier 0000:0000:0000:0002",
                 "IPv6CP is an NCP for IPv6. It negotiates interface identifiers; IPv6 addresses use additional IPv6 mechanisms.",
                 "LCP: Opened. IPv6CP: Request-Sent."),
                ("B→A", "NCP", protocol, f"{ncp} Configure-Ack (Code 2)", "ID 10", "Accepted interface identifier ending in ::2",
                 "B accepts A's interface identifier. IPv6CP prepares PPP for IPv6; it does not assign an IPv4 address.",
                 "LCP: Opened. IPv6CP: A's option accepted."),
            ])
        ip_protocol = "IPv4 0x0021" if ipv4 else "IPv6 0x0057"
        events.extend([
            ("A→B", "DATA", ip_protocol, "Network-layer packet", "—", "User data can now cross the open PPP link",
             "The protocol field identifies network data. LCP (0xC021) and IPCP (0x8021) were control traffic; this is user IP traffic.",
             f"LCP: Opened. {ncp}: Opened. Network data: flowing."),
            ("A→B", "LCP", "0xC021", "Echo-Request (Code 9)", "ID 20", "Optional link liveness check",
             "LCP Echo messages can check whether the peer responds. Echo is link maintenance, separate from NCP configuration.",
             f"LCP: Opened. {ncp}: Opened. Echo sent."),
            ("B→A", "LCP", "0xC021", "Echo-Reply (Code 10)", "ID 20", "Reply to Echo-Request",
             "The reply shows the peer answered. Echo does not renegotiate or close the link.",
             f"LCP: Opened. {ncp}: Opened. Peer responded."),
            ("A→B", "LCP", "0xC021", "Terminate-Request (Code 5)", "ID 30", "Request to close the PPP link",
             "LCP handles link termination. In a full PPP shutdown, network protocols are brought down before the physical link closes.",
             f"LCP: Termination requested. {ncp}: closing."),
            ("B→A", "LCP", "0xC021", "Terminate-Ack (Code 6)", "ID 30", "Termination acknowledged",
             "The peer confirms termination. The PPP link returns to the Closed state.",
             "LCP: Closed. Network data: stopped."),
        ])
        return events

    def reset(self):
        self._stop_auto()
        self.events = self._make_events()
        self.index = -1
        self._write_trace(clear=True)
        self.current_summary.config(text="Ready to start. Select Next step or Auto play.")
        for widget in (self.packet_protocol, self.packet_code, self.packet_id, self.packet_payload):
            widget.config(text="—")
        self.explain.config(text="Each PPP control packet has a protocol field. It tells the receiver which control protocol interprets the payload.")
        self.state.config(text="LCP: Closed\nAuthentication: not started\nNCP: Closed")
        for label in self.phase_labels:
            label.config(bg=PANEL, fg=MUTED)
        self.step_button.config(state="normal")
        self._draw_link()

    def next_step(self):
        if self.index + 1 >= len(self.events):
            self._stop_auto()
            self.current_summary.config(text="Simulation complete. Reset to replay or choose IPv4 / IPv6 and run it again.")
            self.step_button.config(state="disabled")
            return
        self.index += 1
        direction, kind, protocol, code, ident, payload, explanation, state = self.events[self.index]
        self.packet_protocol.config(text=protocol)
        self.packet_code.config(text=code)
        self.packet_id.config(text=ident)
        self.packet_payload.config(text=payload)
        self.explain.config(text=explanation)
        self.state.config(text=state)
        self.current_summary.config(text=f"Step {self.index + 1} of {len(self.events)}   •   {direction}   •   {code}\n{explanation}")
        self._draw_link(active="DEVICE A" if direction == "A→B" else "DEVICE B", direction=direction)
        self._write_trace(f"{direction}  [{kind}]  {code}\n       Protocol {protocol} | ID {ident} | {payload}\n", kind)
        phase = {"LCP": 0, "AUTH": 1, "NCP": 2, "DATA": 3}[kind]
        colors = (CYAN, YELLOW, GREEN, PINK)
        for i, label in enumerate(self.phase_labels):
            label.config(bg=colors[i] if i == phase else PANEL,
                         fg=BG if i == phase else MUTED)
        if self.index + 1 >= len(self.events):
            self.step_button.config(state="disabled")

    def _write_trace(self, message="", kind="LCP", clear=False):
        tag = kind if kind in ("LCP", "NCP") else "NOTE"
        for widget in (self.trace, self.audience_trace):
            if widget is None:
                continue
            try:
                widget.config(state="normal")
                if clear:
                    widget.delete("1.0", "end")
                elif message:
                    widget.insert("end", message, tag)
                    widget.see("end")
                widget.config(state="disabled")
            except tk.TclError:
                pass

    def open_audience_view(self):
        if self.audience_window is not None:
            try:
                if self.audience_window.winfo_exists():
                    self.audience_window.deiconify()
                    self.audience_window.lift()
                    return
            except tk.TclError:
                pass

        window = tk.Toplevel(self.root)
        self.audience_window = window
        window.title("PPP message trace | Audience view")
        window.geometry("1180x720")
        window.minsize(760, 460)
        window.configure(bg=BG)

        header = tk.Frame(window, bg=BG, padx=22, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="PPP MESSAGE TRACE", bg=BG, fg=CYAN,
                 font=("TkDefaultFont", 11, "bold")).pack(side="left")
        tk.Label(header, text="Use the main window to step through the exchange",
                 bg=BG, fg=MUTED, font=("TkDefaultFont", 10)).pack(side="left", padx=18)
        buttons = tk.Frame(header, bg=BG)
        buttons.pack(side="right")
        tk.Button(buttons, text="A−", command=lambda: self._resize_audience_font(-2),
                  bg=PANEL_2, fg=TEXT, relief="flat", padx=10, pady=5).pack(side="left", padx=3)
        tk.Button(buttons, text="A+", command=lambda: self._resize_audience_font(2),
                  bg=PANEL_2, fg=TEXT, relief="flat", padx=10, pady=5).pack(side="left", padx=3)
        tk.Button(buttons, text="Full screen", command=self._toggle_audience_fullscreen,
                  bg=PANEL_2, fg=TEXT, relief="flat", padx=10, pady=5).pack(side="left", padx=3)

        frame = tk.Frame(window, bg=PANEL, padx=16, pady=14)
        frame.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        self.audience_trace = tk.Text(frame, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                                      relief="flat", wrap="word", padx=18, pady=16,
                                      font=("TkFixedFont", self.audience_font_size),
                                      state="disabled")
        self.audience_trace.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(frame, command=self.audience_trace.yview)
        scroll.pack(side="right", fill="y")
        self.audience_trace.configure(yscrollcommand=scroll.set)
        self._configure_trace_tags(self.audience_trace)

        current_text = self.trace.get("1.0", "end-1c")
        if current_text:
            self.audience_trace.config(state="normal")
            self.audience_trace.insert("end", current_text)
            self.audience_trace.config(state="disabled")

        window.bind("<Escape>", lambda _event: self._exit_audience_fullscreen())
        window.protocol("WM_DELETE_WINDOW", window.destroy)
        window.bind("<Destroy>", self._audience_closed, add="+")

    def _resize_audience_font(self, change):
        if self.audience_trace is not None:
            self.audience_font_size = max(12, min(36, self.audience_font_size + change))
            self.audience_trace.configure(font=("TkFixedFont", self.audience_font_size))

    def _toggle_audience_fullscreen(self):
        if self.audience_window is not None:
            self.audience_fullscreen = not self.audience_fullscreen
            self.audience_window.attributes("-fullscreen", self.audience_fullscreen)

    def _exit_audience_fullscreen(self):
        if self.audience_window is not None and self.audience_fullscreen:
            self.audience_fullscreen = False
            self.audience_window.attributes("-fullscreen", False)

    def _audience_closed(self, event):
        if event.widget is self.audience_window:
            self.audience_window = None
            self.audience_trace = None
            self.audience_fullscreen = False

    def toggle_play(self):
        if self.running:
            self._stop_auto()
        else:
            self.running = True
            self.play_button.config(text="Ⅱ  Pause")
            self._auto_tick()

    def _auto_tick(self):
        if not self.running:
            return
        self.next_step()
        if self.index + 1 < len(self.events):
            self.auto_id = self.root.after(1550, self._auto_tick)
        else:
            self._stop_auto()

    def _stop_auto(self):
        self.running = False
        if self.auto_id is not None:
            self.root.after_cancel(self.auto_id)
            self.auto_id = None
        if hasattr(self, "play_button"):
            self.play_button.config(text="▶  Auto play")


if __name__ == "__main__":
    app = tk.Tk()
    PppSimulator(app)
    app.mainloop()
