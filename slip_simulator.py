"""Visual, interactive SLIP protocol simulation using only Python's Tkinter."""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Any

from slip_sim import ip_packet
from slip_sim.slip import Decoder, END, ESC, ESC_END, ESC_ESC, encode, serial_bits


BG = "#0b1220"
PANEL = "#111c2f"
PANEL_2 = "#16243a"
TEXT = "#e6edf7"
MUTED = "#9db0c9"
CYAN = "#51d6e8"
GREEN = "#54d69a"
YELLOW = "#f6c85f"
PINK = "#f28ba8"


class SlipSimulator:
    """A step-driven visual walkthrough of an IP datagram carried over SLIP."""

    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("SLIP | Interactive Serial Line Protocol Simulation")
        root.geometry("1180x800")
        root.minsize(990, 690)
        root.configure(bg=BG)

        self.message = tk.StringVar(value="Hello over a serial link")
        self.reserved = tk.BooleanVar(value=True)
        self.speed = tk.StringVar(value="Normal")
        self.events: list[dict[str, Any]] = []
        self.index = -1
        self.running = False
        self.auto_id: str | None = None
        self.animation_ids: list[str] = []
        self.animating = False
        self.current_ip = b""
        self.current_slip = b""
        self.received_ip = b""
        self.detail_window: tk.Toplevel | None = None
        self.detail_text: tk.Text | None = None
        self.detail_summary: tk.Label | None = None
        self.detail_canvas: tk.Canvas | None = None
        self.detail_font_size = 12
        self._build_ui()
        self.reset()
        self.root.after(350, self.open_detail_window)

    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=BG, padx=22, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="SERIAL LINE INTERNET PROTOCOL", bg=BG, fg=CYAN,
                 font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        tk.Label(header, text="Watch an IP datagram cross a SLIP serial link",
                 bg=BG, fg=TEXT, font=("TkDefaultFont", 22, "bold")).pack(anchor="w", pady=(3, 2))
        tk.Label(header, text="Enter a message, step through framing and byte transmission, then inspect what Host B receives.",
                 bg=BG, fg=MUTED, font=("TkDefaultFont", 11)).pack(anchor="w")

        controls = tk.Frame(self.root, bg=PANEL, padx=14, pady=10)
        controls.pack(fill="x", padx=18, pady=(0, 10))
        tk.Label(controls, text="Application message", bg=PANEL, fg=MUTED).pack(side="left")
        self.message_entry = ttk.Entry(controls, textvariable=self.message, width=30)
        self.message_entry.pack(side="left", padx=(8, 12))
        self.message_entry.bind("<FocusOut>", lambda _event: self.reset())
        self.message_entry.bind("<Return>", lambda _event: self.reset())
        tk.Checkbutton(controls, text="Append C0/DB to demonstrate escaping", variable=self.reserved,
                       command=self.reset, bg=PANEL, fg=TEXT, selectcolor=PANEL_2,
                       activebackground=PANEL, activeforeground=TEXT).pack(side="left", padx=(0, 10))
        tk.Label(controls, text="Speed", bg=PANEL, fg=MUTED).pack(side="left", padx=(2, 5))
        speed_box = ttk.Combobox(controls, textvariable=self.speed, state="readonly",
                                 values=("Slow", "Normal", "Fast"), width=8)
        speed_box.pack(side="left")
        speed_box.bind("<<ComboboxSelected>>", lambda _event: None)

        self.step_button = tk.Button(controls, text="Next step  ▶", command=self.next_step,
                                     bg=CYAN, fg=BG, activebackground="#8de9f3", relief="flat",
                                     padx=13, pady=7, font=("TkDefaultFont", 10, "bold"))
        self.step_button.pack(side="right", padx=(7, 0))
        self.play_button = tk.Button(controls, text="▶  Auto play", command=self.toggle_play,
                                     bg=PANEL_2, fg=TEXT, activebackground="#243653", relief="flat",
                                     padx=12, pady=7, font=("TkDefaultFont", 10, "bold"))
        self.play_button.pack(side="right", padx=5)
        tk.Button(controls, text="Save trace", command=self.save_trace, bg=PANEL_2, fg=TEXT,
                  activebackground="#243653", relief="flat", padx=11, pady=7,
                  font=("TkDefaultFont", 9, "bold")).pack(side="right", padx=5)
        tk.Button(controls, text="Details window ↗", command=self.open_detail_window, bg=PANEL_2, fg=CYAN,
                  activebackground="#243653", relief="flat", padx=11, pady=7,
                  font=("TkDefaultFont", 9, "bold")).pack(side="right", padx=5)
        tk.Button(controls, text="↺ Reset", command=self.reset, bg=PANEL_2, fg=TEXT,
                  activebackground="#243653", relief="flat", padx=11, pady=7,
                  font=("TkDefaultFont", 9, "bold")).pack(side="right", padx=5)

        self.phase_labels: list[tk.Label] = []
        phases = tk.Frame(self.root, bg=BG)
        phases.pack(fill="x", padx=20, pady=(0, 10))
        for title in ("1  APPLICATION / UDP", "2  IPv4 DATAGRAM", "3  SLIP FRAMING", "4  SERIAL / RECEIVE"):
            label = tk.Label(phases, text=title, bg=PANEL, fg=MUTED, padx=10, pady=8,
                             font=("TkDefaultFont", 9, "bold"))
            label.pack(side="left", fill="x", expand=True, padx=3)
            self.phase_labels.append(label)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=(0, 18))
        left = tk.Frame(body, bg=PANEL, padx=14, pady=12)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right = tk.Frame(body, bg=PANEL, padx=14, pady=12, width=355)
        right.pack(side="right", fill="both", expand=False, padx=(8, 0))
        right.pack_propagate(False)

        tk.Label(left, text="THE SERIAL LINK", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        self.canvas = tk.Canvas(left, bg=PANEL, highlightthickness=0, height=230)
        self.canvas.pack(fill="x", pady=(5, 7))
        self.canvas.bind("<Configure>", lambda _event: self._draw_link())
        self.current_summary = tk.Label(left, text="Ready. Set a message and select Next step or Auto play.",
                                        bg=PANEL_2, fg=TEXT, padx=11, pady=10, justify="left",
                                        anchor="w", wraplength=690, font=("TkDefaultFont", 10))
        self.current_summary.pack(fill="x", pady=(0, 8))

        trace_header = tk.Frame(left, bg=PANEL)
        trace_header.pack(fill="x")
        tk.Label(trace_header, text="LIVE PROTOCOL TRACE", bg=PANEL, fg=MUTED,
                 font=("TkDefaultFont", 9, "bold")).pack(side="left")
        trace_frame = tk.Frame(left, bg=PANEL_2)
        trace_frame.pack(fill="both", expand=True, pady=(5, 0))
        self.trace = tk.Text(trace_frame, bg=PANEL_2, fg=TEXT, insertbackground=TEXT,
                             relief="flat", wrap="word", padx=10, pady=8,
                             font=("TkFixedFont", 9), state="disabled")
        self.trace.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(trace_frame, command=self.trace.yview)
        scrollbar.pack(side="right", fill="y")
        self.trace.configure(yscrollcommand=scrollbar.set)
        for tag, color in (("SLIP", CYAN), ("IP", GREEN), ("NOTE", YELLOW), ("RX", PINK)):
            self.trace.tag_configure(tag, foreground=color)

        tk.Label(right, text="PACKET INSPECTOR", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        self.inspector = self._inspector_row(right, "Current protocol / phase", "—")
        self.inspector_bytes = self._inspector_row(right, "Current bytes", "—")
        self.inspector_action = self._inspector_row(right, "SLIP decoder action", "—")
        self.inspector_bits = self._inspector_row(right, "Serial character", "—")
        ttk.Separator(right).pack(fill="x", pady=9)
        tk.Label(right, text="WHAT TO NOTICE", bg=PANEL, fg=YELLOW,
                 font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.explain = tk.Label(right,
                                text="SLIP carries IP datagrams over a serial stream. END delimits frames; ESC quotes END and ESC bytes inside the datagram.",
                                bg=PANEL, fg=MUTED, justify="left", anchor="nw",
                                wraplength=310, font=("TkDefaultFont", 10))
        self.explain.pack(fill="x", pady=(6, 10))
        ttk.Separator(right).pack(fill="x", pady=7)
        tk.Label(right, text="LINK / RECEIVER STATE", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.state = tk.Label(right, text="Link: ready\nSLIP frame: not sent\nIPv4: not checked\nApplication: waiting",
                              bg=PANEL_2, fg=TEXT, justify="left", anchor="w", padx=10, pady=9,
                              font=("TkFixedFont", 9))
        self.state.pack(fill="x", pady=(5, 0))
        self._draw_link()

    def _inspector_row(self, parent: tk.Widget, title: str, initial: str) -> tk.Label:
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", pady=3)
        tk.Label(row, text=title, bg=PANEL, fg=MUTED,
                 font=("TkDefaultFont", 8)).pack(anchor="w")
        value = tk.Label(row, text=initial, bg=PANEL_2, fg=TEXT, anchor="w",
                         padx=8, pady=6, wraplength=310, justify="left",
                         font=("TkFixedFont", 8))
        value.pack(fill="x", pady=(2, 0))
        return value

    def _draw_link(self, active: str | None = None, direction: str | None = None,
                   token_x: float | None = None, token_text: str = "IP") -> None:
        if not hasattr(self, "canvas"):
            return
        canvas = self.canvas
        canvas.delete("all")
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 570)
        center_y = 95
        left_x, right_x = 78, width - 78
        canvas.create_line(left_x + 61, center_y, right_x - 61, center_y,
                           fill="#415471", width=6)
        for x, name, subtitle in ((left_x, "HOST A", "Sender / UDP app"),
                                  (right_x, "HOST B", "SLIP receiver")):
            color = CYAN if name == active else "#415471"
            canvas.create_rectangle(x - 58, center_y - 35, x + 58, center_y + 35,
                                   fill=PANEL_2, outline=color, width=2)
            canvas.create_text(x, center_y - 6, text=name, fill=TEXT,
                               font=("TkDefaultFont", 10, "bold"))
            canvas.create_text(x, center_y + 14, text=subtitle, fill=MUTED,
                               font=("TkDefaultFont", 8))
        canvas.create_text(width / 2, center_y + 53, text="ASYNC SERIAL LINK  •  8 data bits  •  no Ethernet / MAC header",
                           fill=MUTED, font=("TkDefaultFont", 9))
        canvas.create_text(width / 2, center_y + 83, text="SLIP framing:  C0 = END     DB DC = escaped C0     DB DD = escaped DB",
                           fill=CYAN, font=("TkDefaultFont", 9, "bold"))
        if direction:
            x1, x2 = (left_x + 60, right_x - 60) if direction == "A→B" else (right_x - 60, left_x + 60)
            canvas.create_line(x1, center_y - 49, x2, center_y - 49, fill=YELLOW,
                               width=2, arrow=tk.LAST, arrowshape=(10, 12, 5))
        if token_x is not None:
            canvas.create_oval(token_x - 17, center_y - 16, token_x + 17, center_y + 16,
                               fill=YELLOW, outline=BG, width=2)
            canvas.create_text(token_x, center_y, text=token_text, fill=BG,
                               font=("TkDefaultFont", 8, "bold"))

    def _build_events(self) -> list[dict[str, Any]]:
        text = self.message.get() or "Hello over a serial link"
        app = text.encode("utf-8") + (bytes((END, ESC)) if self.reserved.get() else b"")
        src, dst = "10.0.0.1", "10.0.0.2"
        udp = ip_packet.build_udp(src, dst, 41000, 9000, app)
        datagram = ip_packet.build_ipv4(src, dst, udp)
        fields = ip_packet.parse_ipv4(datagram)
        slip = encode(datagram)
        self.current_ip, self.current_slip = datagram, slip
        self.received_ip = b""
        events: list[dict[str, Any]] = [
            {"phase": 0, "direction": None, "host": "HOST A", "protocol": "Application", "code": "User message",
             "bytes": app.hex(" "), "action": "Application bytes are ready", "bits": "—",
             "summary": f"Host A's application message is UTF-8 encoded into {len(app)} bytes.",
             "notice": "SLIP does not carry application messages directly. The application data is placed inside UDP, then IPv4, and only then framed by SLIP.",
             "state": "Link: configured\nIPv4 datagram: being built\nSLIP frame: not sent\nApplication: ready"},
            {"phase": 0, "direction": "A→B", "host": "HOST A", "protocol": "UDP", "code": "UDP datagram",
             "bytes": udp[:8].hex(" "), "action": f"UDP length {len(udp)}; checksum computed", "bits": "—",
             "summary": f"UDP wraps the message with ports 41000 → 9000 and a checksum ({len(udp)} bytes total).",
             "notice": "The UDP checksum uses a pseudo-header with the source/destination IPs as well as the UDP bytes. SLIP itself does not provide reliable delivery.",
             "state": "Link: configured\nUDP: built\nIPv4 datagram: being built\nApplication: queued"},
            {"phase": 1, "direction": "A→B", "host": "HOST A", "protocol": "IPv4", "code": "IPv4 datagram",
             "bytes": datagram[:20].hex(" "), "action": f"IPv4 header checksum {'valid' if fields['checksum valid'] else 'INVALID'}",
             "bits": "—", "summary": f"IPv4 adds a 20-byte header: {src} → {dst}; total datagram size {len(datagram)} bytes.",
             "notice": "This complete IPv4 packet is the unit SLIP transports. The IP header includes its own checksum, addresses, protocol number 17 (UDP), and TTL.",
             "state": "Link: configured\nUDP: built\nIPv4: built; checksum valid\nSLIP: not framed"},
            {"phase": 2, "direction": "A→B", "host": "HOST A", "protocol": "SLIP", "code": "Frame encoding",
             "bytes": slip.hex(" "), "action": f"Added END markers; escaped {sum(1 for a, b in zip(slip, slip[1:]) if a == ESC and b in (ESC_END, ESC_ESC))} reserved octet(s)",
             "bits": "—", "summary": f"SLIP makes {len(datagram)} IP bytes into a {len(slip)} byte serial frame.",
             "notice": "SLIP uses C0 as END. A data C0 becomes DB DC; a data DB becomes DB DD. There is no type field, MAC address, negotiation, or SLIP checksum.",
             "state": "Link: ready\nIPv4 datagram: built\nSLIP: framed with END/ESC\nReceiver: waiting"},
        ]

        decoder = Decoder()
        chunk_size = 6
        received = None
        for offset in range(0, len(slip), chunk_size):
            group = slip[offset:offset + chunk_size]
            for byte in group:
                complete = decoder.feed(byte)
                if complete is not None:
                    received = complete
            bits = f"{group[0]:02X}: start 0 | data LSB-first {serial_bits(group[0])[2:-2]} | stop 1"
            events.append({"phase": 3, "direction": "A→B", "host": "HOST B", "protocol": "Serial bytes / SLIP",
                           "code": f"Octets {offset}–{offset + len(group) - 1}", "bytes": group.hex(" "),
                           "action": f"Receiver buffer: {len(decoder.buffer)} decoded IP bytes", "bits": bits,
                           "summary": f"Serial line delivers octets {offset} through {offset + len(group) - 1} of {len(slip)}. Host B's SLIP decoder processes each byte.",
                           "notice": "END starts or closes an SLIP frame. ESC changes the meaning of the following byte. Ordinary octets are appended to the receiver's frame buffer.",
                           "state": f"Link: transmitting\nSLIP: decoder active\nReceived: {len(decoder.buffer)} IP bytes\nIPv4: waiting for END"})
        self.received_ip = received or b""
        if received:
            decoded_fields = ip_packet.parse_ipv4(received)
            udp_fields = ip_packet.parse_udp(decoded_fields["payload"], decoded_fields["source IP"], decoded_fields["destination IP"])
            payload = udp_fields["payload"]
            visible_payload = payload[:-2] if self.reserved.get() else payload
            app_text = visible_payload.decode("utf-8", errors="replace")
            events.extend([
                {"phase": 3, "direction": None, "host": "HOST B", "protocol": "SLIP receive", "code": "END delimiter",
                 "bytes": received.hex(" "), "action": "Unescaped frame returned to IPv4", "bits": "—",
                 "summary": f"Host B reconstructed {len(received)} IP datagram bytes. SLIP removed END and restored escaped data octets.",
                 "notice": f"Byte-for-byte comparison with the sent IPv4 datagram: {'MATCH' if received == datagram else 'MISMATCH'}. SLIP framing is removed before IP sees the packet.",
                 "state": "Link: frame received\nSLIP: decoded\nIPv4: checking header\nApplication: waiting"},
                {"phase": 3, "direction": "B→APP", "host": "HOST B", "protocol": "IPv4 / UDP", "code": "Header validation",
                 "bytes": received[:28].hex(" "), "action": f"IP checksum {'valid' if decoded_fields['checksum valid'] else 'INVALID'}; UDP checksum {'valid' if udp_fields['checksum valid'] else 'INVALID'}",
                 "bits": "—", "summary": f"Host B verifies IPv4 destination {decoded_fields['destination IP']} and the UDP checksum, then passes data to port {udp_fields['destination port']}.",
                 "notice": "SLIP has no checksum of its own. IPv4 checks its header; UDP checks its segment. The application receives only the UDP payload.",
                 "state": f"Link: frame received\nSLIP: complete\nIPv4 checksum: {'valid' if decoded_fields['checksum valid'] else 'INVALID'}\nUDP checksum: {'valid' if udp_fields['checksum valid'] else 'INVALID'}\nUDP port: {udp_fields['destination port']}"},
                {"phase": 3, "direction": None, "host": "HOST B", "protocol": "Application delivery", "code": "Message received",
                 "bytes": payload.hex(" "), "action": "UDP payload delivered", "bits": "—",
                 "summary": f"Host B application received: {app_text!r}",
                 "notice": "The receiver recovered the original application message after SLIP unframing, IPv4 processing, and UDP delivery.",
                 "state": "Link: frame received\nSLIP: decoded\nIPv4: valid\nUDP: valid\nApplication: message delivered"},
            ])
        return events

    def reset(self) -> None:
        self.stop_play()
        self.index = -1
        self.events = self._build_events()
        self.step_button.configure(state="normal")
        self.play_button.configure(text="▶  Auto play")
        self._clear_trace()
        self.current_summary.configure(text="Ready. Select Next step to follow the same message from Host A through SLIP to Host B.")
        self.inspector.configure(text="—")
        self.inspector_bytes.configure(text="—")
        self.inspector_action.configure(text="—")
        self.inspector_bits.configure(text="—")
        self.explain.configure(text="SLIP carries IPv4 datagrams over a serial stream. END delimits frames; ESC quotes END and ESC bytes inside the datagram.")
        self.state.configure(text="Link: ready\nSLIP frame: not sent\nIPv4: not checked\nApplication: waiting")
        self._draw_link()
        self._set_phase(-1)
        self._refresh_detail(None)

    def _clear_trace(self) -> None:
        self.trace.configure(state="normal")
        self.trace.delete("1.0", "end")
        self.trace.configure(state="disabled")

    def _set_phase(self, phase: int) -> None:
        for index, label in enumerate(self.phase_labels):
            active = index == phase
            label.configure(bg=CYAN if active else PANEL, fg=BG if active else MUTED)

    def next_step(self) -> None:
        if self.animating:
            return
        if self.index + 1 >= len(self.events):
            self.stop_play()
            return
        self.index += 1
        event = self.events[self.index]
        self._apply_event(event)
        if event["direction"] in ("A→B", "B→A"):
            self._animate_packet(event)
        elif self.running:
            self.auto_id = self.root.after(self._delay(), self.next_step)
        if self.index == len(self.events) - 1:
            self.step_button.configure(state="disabled")
            self.play_button.configure(text="✓  Complete")

    def _apply_event(self, event: dict[str, Any]) -> None:
        self._set_phase(event["phase"])
        self.current_summary.configure(text=event["summary"])
        self.inspector.configure(text=f"{event['protocol']}  |  {event['code']}")
        self.inspector_bytes.configure(text=event["bytes"][:220] + (" …" if len(event["bytes"]) > 220 else ""))
        self.inspector_action.configure(text=event["action"])
        self.inspector_bits.configure(text=event["bits"])
        self.explain.configure(text=event["notice"])
        self.state.configure(text=event["state"])
        direction = event["direction"] if event["direction"] in ("A→B", "B→A") else None
        active = "HOST A" if direction == "A→B" else "HOST B" if event["host"] == "HOST B" else None
        self._draw_link(active=active, direction=direction)
        self.trace.configure(state="normal")
        tag = "SLIP" if "SLIP" in event["protocol"] or "Serial" in event["protocol"] else "IP" if event["protocol"] in ("IPv4", "UDP", "IPv4 / UDP") else "RX" if event["host"] == "HOST B" else "NOTE"
        self.trace.insert("end", f"[{self.index + 1:02}] {event['host']}  {event['protocol']}  {event['code']}\n", tag)
        self.trace.insert("end", f"     {event['summary']}\n\n")
        self.trace.see("end")
        self.trace.configure(state="disabled")
        self._refresh_detail(event)

    def open_detail_window(self) -> None:
        """Open a live, enlarged inspector so packet fields remain readable while stepping."""
        if self.detail_window is not None and self.detail_window.winfo_exists():
            self.detail_window.deiconify()
            self.detail_window.lift()
            return
        window = tk.Toplevel(self.root)
        self.detail_window = window
        window.title("SLIP | Large Packet Detail View")
        window.geometry("1080x760")
        window.minsize(760, 560)
        window.configure(bg=BG)
        window.protocol("WM_DELETE_WINDOW", self._close_detail_window)

        header = tk.Frame(window, bg=BG, padx=18, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="LIVE PACKET DETAIL", bg=BG, fg=CYAN,
                 font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.detail_summary = tk.Label(header, text="Ready to simulate.", bg=BG, fg=TEXT,
                                       font=("TkDefaultFont", 17, "bold"), anchor="w", justify="left",
                                       wraplength=1000)
        self.detail_summary.pack(fill="x", pady=(4, 0))
        toolbar = tk.Frame(window, bg=PANEL, padx=10, pady=7)
        toolbar.pack(fill="x", padx=14, pady=(0, 9))
        tk.Label(toolbar, text="Readable packet fields and complete hex bytes update with every step.",
                 bg=PANEL, fg=MUTED).pack(side="left")
        tk.Button(toolbar, text="A−", command=lambda: self._scale_detail(-1), bg=PANEL_2, fg=TEXT,
                  relief="flat", padx=10, pady=4).pack(side="right", padx=3)
        tk.Button(toolbar, text="A+", command=lambda: self._scale_detail(1), bg=PANEL_2, fg=TEXT,
                  relief="flat", padx=10, pady=4).pack(side="right", padx=3)

        self.detail_canvas = tk.Canvas(window, bg=PANEL, height=190, highlightthickness=0)
        self.detail_canvas.pack(fill="x", padx=14, pady=(0, 10))
        lower = tk.Frame(window, bg=BG)
        lower.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self.detail_text = tk.Text(lower, bg=PANEL_2, fg=TEXT, insertbackground=TEXT,
                                   relief="flat", wrap="word", padx=15, pady=12,
                                   font=("TkFixedFont", self.detail_font_size), state="disabled")
        self.detail_text.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(lower, command=self.detail_text.yview)
        scroll.pack(side="right", fill="y")
        self.detail_text.configure(yscrollcommand=scroll.set)
        self.detail_text.tag_configure("heading", foreground=CYAN, font=("TkDefaultFont", 12, "bold"))
        self.detail_text.tag_configure("notice", foreground=YELLOW)
        self.detail_text.tag_configure("hex", foreground=GREEN, font=("TkFixedFont", self.detail_font_size))
        self._refresh_detail(self.events[self.index] if 0 <= self.index < len(self.events) else None)

    def _close_detail_window(self) -> None:
        if self.detail_window is not None:
            self.detail_window.destroy()
        self.detail_window = None
        self.detail_text = None
        self.detail_summary = None
        self.detail_canvas = None

    def _scale_detail(self, amount: int) -> None:
        self.detail_font_size = max(9, min(22, self.detail_font_size + amount))
        if self.detail_text is not None:
            self.detail_text.configure(font=("TkFixedFont", self.detail_font_size))
            self.detail_text.tag_configure("hex", font=("TkFixedFont", self.detail_font_size))
        self._refresh_detail(self.events[self.index] if 0 <= self.index < len(self.events) else None)

    def _refresh_detail(self, event: dict[str, Any] | None) -> None:
        """Refresh the pop-out preview with current protocol state and full decodes."""
        if self.detail_window is None or not self.detail_window.winfo_exists():
            return
        if self.detail_summary is not None:
            self.detail_summary.configure(text=event["summary"] if event else "Ready — advance the main simulation to inspect each protocol step.")
        if self.detail_canvas is not None:
            direction = event["direction"] if event and event["direction"] in ("A→B", "B→A") else None
            active = event["host"] if event else None
            self._draw_detail_link(active, direction)
        if self.detail_text is None:
            return
        content: list[tuple[str, str]] = []
        if event:
            content.extend([
                ("heading", f"CURRENT STEP  {self.index + 1} / {len(self.events)}\n"),
                ("body", f"Protocol: {event['protocol']}     Event: {event['code']}     Device: {event['host']}\n\n"),
                ("heading", "WHAT IS HAPPENING\n"),
                ("body", event["summary"] + "\n\n"),
                ("notice", "WHY IT MATTERS\n" + event["notice"] + "\n\n"),
                ("heading", "CURRENT EVENT BYTES (HEX)\n"),
                ("hex", self._wrap_hex(event["bytes"]) + "\n\n"),
                ("heading", "SLIP / SERIAL ACTION\n"),
                ("body", event["action"] + "\n"),
            ])
            if event["bits"] != "—":
                content.append(("hex", "Serial character: " + event["bits"] + "\n"))
        else:
            content.append(("body", "No step selected yet. Use Next step or Auto play in the main window.\n\n"))

        if self.current_ip:
            content.extend([
                ("heading", "\nFULL IPv4 DATAGRAM\n"),
                ("hex", ip_packet.hex_dump(self.current_ip) + "\n\n"),
                ("heading", "DECODED IPv4 HEADER\n"),
            ])
            try:
                fields = ip_packet.parse_ipv4(self.current_ip)
                for name, value in fields.items():
                    if name != "payload":
                        content.append(("body", f"{name:28} {value}\n"))
                udp = ip_packet.parse_udp(fields["payload"], fields["source IP"], fields["destination IP"])
                content.append(("heading", "\nDECODED UDP HEADER\n"))
                for name, value in udp.items():
                    if name != "payload":
                        content.append(("body", f"{name:28} {value}\n"))
            except ValueError as error:
                content.append(("notice", f"Could not decode current datagram: {error}\n"))
        if self.current_slip:
            content.extend([
                ("heading", "\nCOMPLETE SLIP SERIAL STREAM\n"),
                ("hex", ip_packet.hex_dump(self.current_slip) + "\n\n"),
                ("body", f"END=C0  ESC=DB  ESC_END=DC  ESC_ESC=DD\nStream bytes: {len(self.current_slip)} | IP bytes: {len(self.current_ip)}\n"),
            ])
        if self.received_ip:
            content.extend([
                ("heading", "\nRECEIVER'S RECONSTRUCTED IPv4 DATAGRAM\n"),
                ("hex", ip_packet.hex_dump(self.received_ip) + "\n"),
                ("body", f"Exact byte match with sender: {self.received_ip == self.current_ip}\n"),
            ])
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")
        for tag, text in content:
            self.detail_text.insert("end", text, tag)
        self.detail_text.configure(state="disabled")
        self.detail_text.see("1.0")

    @staticmethod
    def _wrap_hex(value: str, width: int = 72) -> str:
        parts = value.split()
        return "\n".join(" ".join(parts[index:index + width]) for index in range(0, len(parts), width)) or "(empty)"

    def _draw_detail_link(self, active: str | None, direction: str | None) -> None:
        canvas = self.detail_canvas
        if canvas is None:
            return
        canvas.delete("all")
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 760)
        y = 65
        lx, rx = 110, width - 110
        canvas.create_line(lx + 75, y, rx - 75, y, fill="#415471", width=7)
        for x, name, subtitle in ((lx, "HOST A", "UDP application / sender"),
                                  (rx, "HOST B", "SLIP / IP receiver")):
            canvas.create_rectangle(x - 70, y - 32, x + 70, y + 32, fill=PANEL_2,
                                    outline=CYAN if active == name else "#415471", width=2)
            canvas.create_text(x, y - 7, text=name, fill=TEXT, font=("TkDefaultFont", 11, "bold"))
            canvas.create_text(x, y + 13, text=subtitle, fill=MUTED, font=("TkDefaultFont", 9))
        canvas.create_text(width / 2, y + 53, text="SLIP: C0 = END     DB DC = escaped C0     DB DD = escaped DB",
                           fill=CYAN, font=("TkDefaultFont", 10, "bold"))
        if direction:
            x1, x2 = (lx + 73, rx - 73) if direction == "A→B" else (rx - 73, lx + 73)
            canvas.create_line(x1, y - 45, x2, y - 45, fill=YELLOW, width=3,
                               arrow=tk.LAST, arrowshape=(12, 14, 6))

    def _animate_packet(self, event: dict[str, Any]) -> None:
        self.animating = True
        self.root.update_idletasks()
        width = max(self.canvas.winfo_width(), 570)
        left, right = 78, width - 78
        start, end = (left + 70, right - 70) if event["direction"] == "A→B" else (right - 70, left + 70)
        token = self.canvas.create_oval(start - 15, 79, start + 15, 109, fill=YELLOW, outline=BG, width=2)
        label = self.canvas.create_text(start, 94, text="IP", fill=BG, font=("TkDefaultFont", 8, "bold"))
        speed_ms = {"Slow": 28, "Normal": 16, "Fast": 7}.get(self.speed.get(), 16)
        steps = 28

        def tick(step: int) -> None:
            if not self.root.winfo_exists():
                return
            fraction = step / steps
            x = start + (end - start) * fraction
            self.canvas.coords(token, x - 15, 79, x + 15, 109)
            self.canvas.coords(label, x, 94)
            if step < steps:
                self.animation_ids.append(self.root.after(speed_ms, tick, step + 1))
            else:
                self.canvas.delete(token)
                self.canvas.delete(label)
                self.animating = False
                if self.running and self.index < len(self.events) - 1:
                    self.auto_id = self.root.after(self._delay(), self.next_step)

        self.animation_ids.append(self.root.after(1, tick, 1))

    def _delay(self) -> int:
        return {"Slow": 900, "Normal": 450, "Fast": 120}.get(self.speed.get(), 450)

    def toggle_play(self) -> None:
        if self.running:
            self.stop_play()
            return
        if self.index >= len(self.events) - 1:
            self.reset()
        self.running = True
        self.play_button.configure(text="Ⅱ  Pause")
        self.next_step()

    def stop_play(self) -> None:
        self.running = False
        if self.auto_id is not None:
            try:
                self.root.after_cancel(self.auto_id)
            except tk.TclError:
                pass
            self.auto_id = None
        for after_id in self.animation_ids:
            try:
                self.root.after_cancel(after_id)
            except tk.TclError:
                pass
        self.animation_ids.clear()
        self.animating = False
        if hasattr(self, "play_button"):
            self.play_button.configure(text="▶  Auto play")

    def save_trace(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="slip_trace.txt",
                                            filetypes=(("Text files", "*.txt"), ("All files", "*.*")))
        if not path:
            return
        with open(path, "w", encoding="utf-8") as output:
            output.write("SLIP visual simulation trace\n")
            output.write(f"Application input: {self.message.get()}\n")
            output.write(f"IPv4 datagram: {self.current_ip.hex(' ')}\n")
            output.write(f"SLIP serial bytes: {self.current_slip.hex(' ')}\n")
            output.write(f"Received datagram: {self.received_ip.hex(' ')}\n")
            output.write("\nSteps shown:\n")
            for event in self.events[:self.index + 1]:
                output.write(f"{event['host']} | {event['protocol']} | {event['code']}\n")
                output.write(f"{event['summary']}\nBytes: {event['bytes']}\n\n")
        messagebox.showinfo("Trace saved", f"Saved simulation trace to:\n{path}")


def main() -> None:
    root = tk.Tk()
    SlipSimulator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
