"""Interactive Tkinter visualization for seven digital line coding schemes."""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Any

from line_coding import SCHEMES, CONVENTIONS, LEVELS, EncodedBit, clean_bits, encode_bits


BG = "#0b1220"
PANEL = "#111c2f"
PANEL_2 = "#16243a"
TEXT = "#e6edf7"
MUTED = "#9db0c9"
CYAN = "#51d6e8"
GREEN = "#54d69a"
YELLOW = "#f6c85f"
PINK = "#f28ba8"
PURPLE = "#bca7ff"
ORANGE = "#ffad70"
WAVE_COLORS = (CYAN, GREEN, YELLOW, PINK, PURPLE, ORANGE, "#91b8ff")


class LineCodingSimulator:
    """A bit-by-bit line coding demo with live signal waveforms and comparison."""

    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Digital Line Coding | Interactive Signal Simulation")
        root.geometry("1220x840")
        root.minsize(1030, 710)
        root.configure(bg=BG)

        self.bits_var = tk.StringVar(value="10110010")
        self.scheme_var = tk.StringVar(value="NRZ-L")
        self.initial_var = tk.StringVar(value="+V")
        self.speed_var = tk.StringVar(value="Normal")
        self.codes: dict[str, list[EncodedBit]] = {}
        self.bits = ""
        self.index = -1
        self.running = False
        self.after_id: str | None = None
        self.compare_all = False
        self._build_ui()
        self.reset()

    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=BG, padx=22, pady=13)
        header.pack(fill="x")
        tk.Label(header, text="PHYSICAL LAYER · DIGITAL LINE CODING", bg=BG, fg=CYAN,
                 font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        tk.Label(header, text="See bits become voltage transitions",
                 bg=BG, fg=TEXT, font=("TkDefaultFont", 22, "bold")).pack(anchor="w", pady=(3, 1))
        tk.Label(header, text="Step through the signal, inspect each bit cell, or compare all seven codes at once.",
                 bg=BG, fg=MUTED, font=("TkDefaultFont", 10)).pack(anchor="w")

        controls = tk.Frame(self.root, bg=PANEL, padx=12, pady=9)
        controls.pack(fill="x", padx=17, pady=(0, 9))
        tk.Label(controls, text="Bits", bg=PANEL, fg=MUTED).pack(side="left")
        self.bits_entry = ttk.Entry(controls, textvariable=self.bits_var, width=21)
        self.bits_entry.pack(side="left", padx=(6, 10))
        self.bits_entry.bind("<Return>", lambda _event: self.reset())
        self.bits_entry.bind("<FocusOut>", lambda _event: self.reset())
        tk.Label(controls, text="Line code", bg=PANEL, fg=MUTED).pack(side="left")
        scheme_box = ttk.Combobox(controls, textvariable=self.scheme_var, state="readonly",
                                  values=SCHEMES, width=22)
        scheme_box.pack(side="left", padx=(6, 10))
        scheme_box.bind("<<ComboboxSelected>>", lambda _event: self.reset())
        tk.Label(controls, text="Initial polarity", bg=PANEL, fg=MUTED).pack(side="left")
        initial_box = ttk.Combobox(controls, textvariable=self.initial_var, state="readonly",
                                   values=("+V", "−V"), width=6)
        initial_box.pack(side="left", padx=(6, 10))
        initial_box.bind("<<ComboboxSelected>>", lambda _event: self.reset())
        tk.Label(controls, text="Speed", bg=PANEL, fg=MUTED).pack(side="left")
        ttk.Combobox(controls, textvariable=self.speed_var, state="readonly",
                     values=("Slow", "Normal", "Fast"), width=8).pack(side="left", padx=(6, 0))

        self.step_button = tk.Button(controls, text="Next bit  ▶", command=self.next_bit,
                                     bg=CYAN, fg=BG, activebackground="#8de9f3", relief="flat",
                                     padx=11, pady=7, font=("TkDefaultFont", 9, "bold"))
        self.step_button.pack(side="right", padx=(5, 0))
        self.play_button = tk.Button(controls, text="▶  Auto encode", command=self.toggle_play,
                                     bg=PANEL_2, fg=TEXT, activebackground="#243653", relief="flat",
                                     padx=10, pady=7, font=("TkDefaultFont", 9, "bold"))
        self.play_button.pack(side="right", padx=4)
        self.compare_button = tk.Button(controls, text="Compare all 7", command=self.toggle_compare,
                                        bg=PANEL_2, fg=GREEN, relief="flat", padx=10, pady=7)
        self.compare_button.pack(side="right", padx=4)
        tk.Button(controls, text="Save trace", command=self.save_trace, bg=PANEL_2, fg=TEXT,
                  relief="flat", padx=9, pady=7).pack(side="right", padx=4)
        tk.Button(controls, text="↺ Reset", command=self.reset, bg=PANEL_2, fg=TEXT,
                  relief="flat", padx=9, pady=7).pack(side="right", padx=4)

        phases = tk.Frame(self.root, bg=BG)
        phases.pack(fill="x", padx=20, pady=(0, 9))
        self.phase_labels: list[tk.Label] = []
        for title in ("1  INPUT BITS", "2  ENCODER RULE", "3  VOLTAGE SIGNAL", "4  RECEIVER VIEW"):
            label = tk.Label(phases, text=title, bg=PANEL, fg=MUTED, padx=9, pady=8,
                             font=("TkDefaultFont", 8, "bold"))
            label.pack(side="left", fill="x", expand=True, padx=3)
            self.phase_labels.append(label)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        left = tk.Frame(body, bg=PANEL, padx=13, pady=11)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right = tk.Frame(body, bg=PANEL, padx=13, pady=11, width=350)
        right.pack(side="right", fill="both", expand=False, padx=(8, 0))
        right.pack_propagate(False)

        self.wave_title = tk.Label(left, text="ENCODED SIGNAL · NRZ-L", bg=PANEL, fg=TEXT,
                                   font=("TkDefaultFont", 11, "bold"))
        self.wave_title.pack(anchor="w")
        waveform_frame = tk.Frame(left, bg=PANEL_2)
        waveform_frame.pack(fill="both", expand=True, pady=(6, 8))
        self.wave_canvas = tk.Canvas(waveform_frame, bg=PANEL_2, highlightthickness=0,
                                     height=285, width=800)
        self.wave_canvas.pack(side="left", fill="both", expand=True)
        vbar = ttk.Scrollbar(waveform_frame, orient="vertical", command=self.wave_canvas.yview)
        vbar.pack(side="right", fill="y")
        hbar = ttk.Scrollbar(left, orient="horizontal", command=self.wave_canvas.xview)
        hbar.pack(fill="x")
        self.wave_canvas.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)
        self.wave_canvas.bind("<Configure>", lambda _event: self.draw_waveforms())
        self.current_summary = tk.Label(left, text="Ready. Press Next bit or Auto encode.", bg=PANEL_2,
                                        fg=TEXT, anchor="w", justify="left", wraplength=730,
                                        padx=10, pady=8, font=("TkDefaultFont", 10))
        self.current_summary.pack(fill="x", pady=(0, 7))
        tk.Label(left, text="BIT-BY-BIT ENCODING TRACE", bg=PANEL, fg=MUTED,
                 font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        trace_frame = tk.Frame(left, bg=PANEL_2)
        trace_frame.pack(fill="both", expand=True, pady=(4, 0))
        self.trace = tk.Text(trace_frame, bg=PANEL_2, fg=TEXT, wrap="word", relief="flat",
                             padx=9, pady=7, height=7, font=("TkFixedFont", 9), state="disabled")
        self.trace.pack(side="left", fill="both", expand=True)
        trace_scroll = ttk.Scrollbar(trace_frame, command=self.trace.yview)
        trace_scroll.pack(side="right", fill="y")
        self.trace.configure(yscrollcommand=trace_scroll.set)
        self.trace.tag_configure("bit", foreground=CYAN)
        self.trace.tag_configure("note", foreground=YELLOW)

        tk.Label(right, text="CURRENT BIT INSPECTOR", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
        self.info_scheme = self._info_row(right, "Selected mechanism", "NRZ-L")
        self.info_bit = self._info_row(right, "Bit index / value", "—")
        self.info_levels = self._info_row(right, "Signal during this bit", "—")
        self.info_transitions = self._info_row(right, "Transition / pulse", "—")
        self.info_decoded = self._info_row(right, "Receiver decision", "—")
        ttk.Separator(right).pack(fill="x", pady=9)
        tk.Label(right, text="ENCODING RULE", bg=PANEL, fg=YELLOW,
                 font=("TkDefaultFont", 9, "bold")).pack(anchor="w")
        self.rule = tk.Label(right, text="Choose a code to see its mapping rule.", bg=PANEL,
                             fg=MUTED, justify="left", anchor="nw", wraplength=310,
                             font=("TkDefaultFont", 9))
        self.rule.pack(fill="x", pady=(5, 11))
        ttk.Separator(right).pack(fill="x", pady=7)
        tk.Label(right, text="SIGNAL STATE", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        self.signal_state = tk.Label(right, text="Input: —\nCurrent bit: —\nOutput: waiting",
                                     bg=PANEL_2, fg=TEXT, justify="left", anchor="w",
                                     padx=9, pady=8, font=("TkFixedFont", 9))
        self.signal_state.pack(fill="x", pady=(4, 0))

    def _info_row(self, parent: tk.Widget, title: str, initial: str) -> tk.Label:
        tk.Label(parent, text=title, bg=PANEL, fg=MUTED,
                 font=("TkDefaultFont", 8)).pack(anchor="w", pady=(5, 0))
        label = tk.Label(parent, text=initial, bg=PANEL_2, fg=TEXT, anchor="w", padx=8,
                         pady=6, wraplength=310, justify="left", font=("TkFixedFont", 9))
        label.pack(fill="x", pady=(2, 0))
        return label

    def reset(self) -> None:
        self.stop_play()
        try:
            self.bits = clean_bits(self.bits_var.get())
            self.codes = {name: encode_bits(self.bits, name, 1 if self.initial_var.get() == "+V" else -1)
                          for name in SCHEMES}
        except ValueError as error:
            self.bits = ""
            self.codes = {}
            self.index = -1
            self.step_button.configure(state="normal")
            self.info_scheme.configure(text=self.scheme_var.get())
            self.info_bit.configure(text="—")
            self.info_levels.configure(text="—")
            self.info_transitions.configure(text="—")
            self.info_decoded.configure(text="—")
            self.current_summary.configure(text=str(error))
            self.draw_waveforms()
            return
        self.index = -1
        self.compare_all = False
        self.compare_button.configure(text="Compare all 7")
        self.step_button.configure(state="normal")
        self.wave_title.configure(text=f"ENCODED SIGNAL · {self.scheme_var.get()}")
        self.info_scheme.configure(text=self.scheme_var.get())
        self.info_bit.configure(text="—")
        self.info_levels.configure(text="—")
        self.info_transitions.configure(text="—")
        self.info_decoded.configure(text="—")
        self.rule.configure(text=CONVENTIONS[self.scheme_var.get()])
        self.current_summary.configure(text=f"Input ready: {self.bits}. Each bit occupies one time cell; the waveform shows the voltage level over time.")
        self.signal_state.configure(text=f"Input: {self.bits}\nCurrent bit: waiting\nOutput: not encoded yet")
        self._set_phase(-1)
        self._clear_trace()
        self.draw_waveforms()

    def _clear_trace(self) -> None:
        self.trace.configure(state="normal")
        self.trace.delete("1.0", "end")
        self.trace.configure(state="disabled")

    def _set_phase(self, active: int) -> None:
        for index, label in enumerate(self.phase_labels):
            label.configure(bg=CYAN if index == active else PANEL,
                            fg=BG if index == active else MUTED)

    @staticmethod
    def _level_y(level: int, center: float, amplitude: float) -> float:
        return center - level * amplitude

    def draw_waveforms(self) -> None:
        canvas = self.wave_canvas
        if not hasattr(self, "wave_canvas"):
            return
        canvas.delete("all")
        width = max(canvas.winfo_width(), 700)
        bit_width = 68
        left = 70
        top = 30
        amplitude = 25
        row_height = 105 if self.compare_all else 225
        names = list(SCHEMES) if self.compare_all else [self.scheme_var.get()]
        max_bits = len(self.bits) if self.bits else len(self.bits_var.get().replace(" ", ""))
        plot_width = max(width - left - 20, max_bits * bit_width + 30)
        total_height = top + row_height * max(1, len(names)) + 20

        for row, name in enumerate(names):
            rows = self.codes.get(name, [])
            y_top = top + row * row_height
            center = y_top + (row_height // 2) + (12 if self.compare_all else 15)
            color = WAVE_COLORS[SCHEMES.index(name)]
            if self.compare_all:
                canvas.create_text(8, y_top + 8, text=name, anchor="nw", fill=color,
                                   font=("TkDefaultFont", 9, "bold"))
                center = y_top + 57
                amplitude = 18
            else:
                canvas.create_text(8, center - amplitude, text="+V", anchor="e", fill=MUTED,
                                   font=("TkFixedFont", 8))
                canvas.create_text(8, center, text="0", anchor="e", fill=MUTED,
                                   font=("TkFixedFont", 8))
                canvas.create_text(8, center + amplitude, text="−V", anchor="e", fill=MUTED,
                                   font=("TkFixedFont", 8))

            for level in (1, 0, -1):
                yy = self._level_y(level, center, amplitude)
                canvas.create_line(left - 7, yy, plot_width, yy, fill="#263a55", dash=(2, 4))
            canvas.create_line(left, y_top + 8, left, y_top + row_height - 12,
                               fill="#415471", width=1)

            for index, encoded in enumerate(rows):
                x1 = left + index * bit_width
                xmid = x1 + bit_width / 2
                x2 = x1 + bit_width
                active = index == self.index
                visible = self.compare_all or self.index < 0 or index <= self.index
                stroke = color if visible else "#40516a"
                line_width = 3 if active else 2
                if active:
                    canvas.create_rectangle(x1 + 1, y_top + 3, x2 - 1, y_top + row_height - 7,
                                            fill="#20354d", outline="")
                    for level in (1, 0, -1):
                        yy = self._level_y(level, center, amplitude)
                        canvas.create_line(x1, yy, x2, yy, fill="#344b67", dash=(2, 4))
                canvas.create_line(x1, y_top + 8, x1, y_top + row_height - 12,
                                   fill="#344b67", dash=(2, 4))
                canvas.create_text(x1 + bit_width / 2, y_top + 8, text=encoded.bit,
                                   fill=YELLOW if active else TEXT if visible else MUTED,
                                   font=("TkFixedFont", 9, "bold"))
                y1 = self._level_y(encoded.first_half, center, amplitude)
                y2 = self._level_y(encoded.second_half, center, amplitude)
                if index > 0:
                    prior = rows[index - 1].second_half
                    prior_y = self._level_y(prior, center, amplitude)
                    if prior != encoded.first_half:
                        canvas.create_line(x1, prior_y, x1, y1, fill=stroke, width=line_width)
                canvas.create_line(x1, y1, xmid, y1, fill=stroke, width=line_width)
                if encoded.first_half != encoded.second_half:
                    canvas.create_line(xmid, y1, xmid, y2, fill=stroke, width=line_width)
                canvas.create_line(xmid, y2, x2, y2, fill=stroke, width=line_width)
                if not self.compare_all and visible:
                    canvas.create_text(x1 + bit_width / 2, y_top + row_height - 20,
                                       text=f"{index + 1}", fill=MUTED, font=("TkFixedFont", 7))
            if rows:
                end_y = self._level_y(rows[-1].second_half, center, amplitude)
                canvas.create_line(left + len(rows) * bit_width, end_y,
                                   left + len(rows) * bit_width, end_y,
                                   fill=color, width=2)
        canvas.configure(scrollregion=(0, 0, plot_width + 20, total_height))

    def next_bit(self) -> None:
        if not self.bits or self.index + 1 >= len(self.bits):
            self.stop_play()
            return
        self.index += 1
        scheme = self.scheme_var.get()
        encoded = self.codes[scheme][self.index]
        first, second = encoded.levels
        description = f"{LEVELS[first]} for first half → {LEVELS[second]} for second half"
        if first == second:
            description = f"{LEVELS[first]} for the full bit cell"
        self.info_scheme.configure(text=scheme)
        self.info_bit.configure(text=f"{self.index + 1} of {len(self.bits)}  ·  data bit {encoded.bit}")
        self.info_levels.configure(text=description)
        self.info_transitions.configure(text=encoded.note)
        self.info_decoded.configure(text=self._receiver_decision(scheme, encoded))
        self.rule.configure(text=CONVENTIONS[scheme])
        self.current_summary.configure(text=f"Bit {self.index + 1}: {encoded.bit} → {description}. {encoded.note}")
        self.signal_state.configure(text=f"Input: {self.bits}\nCurrent bit: {self.index + 1} / {len(self.bits)} = {encoded.bit}\nVoltage: {description}")
        self._set_phase(2)
        self.trace.configure(state="normal")
        self.trace.insert("end", f"[{self.index + 1:02}] {scheme:24} bit {encoded.bit}  →  {description}\n", "bit")
        self.trace.insert("end", f"     {encoded.note}\n")
        self.trace.see("end")
        self.trace.configure(state="disabled")
        self.draw_waveforms()
        if self.index == len(self.bits) - 1:
            self.step_button.configure(state="disabled")
            self.play_button.configure(text="✓  Complete")
            self.signal_state.configure(text=f"Input: {self.bits}\nBits encoded: {len(self.bits)} / {len(self.bits)}\nOutput: complete")
            if self.running:
                self.stop_play(complete=True)
        elif self.running:
            self.after_id = self.root.after(self._delay(), self.next_bit)

    def toggle_play(self) -> None:
        if self.running:
            self.stop_play()
            return
        if not self.bits:
            return
        if self.index >= len(self.bits) - 1:
            self.reset()
        self.running = True
        self.play_button.configure(text="Ⅱ  Pause")
        self.next_bit()

    @staticmethod
    def _receiver_decision(scheme: str, encoded: EncodedBit) -> str:
        """Describe the ideal receiver cue that recovers this input bit."""
        first, second = encoded.levels
        if scheme == "NRZ-L":
            return f"Sample {LEVELS[first]}: decode {encoded.bit}."
        if scheme == "NRZ-I":
            return "Boundary transition means 1." if encoded.bit == "1" else "No boundary transition means 0."
        if scheme == "Polar RZ":
            return f"First-half pulse {LEVELS[first]} identifies {encoded.bit}; return to zero ends the pulse."
        if scheme == "Manchester":
            return f"Mid-bit edge {LEVELS[first]} → {LEVELS[second]} identifies {encoded.bit}."
        if scheme == "Differential Manchester":
            return "Start transition means 0." if encoded.bit == "0" else "No start transition means 1."
        if scheme == "AMI":
            return "Nonzero alternating mark means 1." if encoded.bit == "1" else "Zero level means 0."
        return "Nonzero alternating pulse means 0." if encoded.bit == "0" else "Zero level means 1."

    def stop_play(self, complete: bool = False) -> None:
        self.running = False
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None
        if hasattr(self, "play_button"):
            self.play_button.configure(text="✓  Complete" if complete else "▶  Auto encode")

    def toggle_compare(self) -> None:
        self.compare_all = not self.compare_all
        self.compare_button.configure(text="Selected code" if self.compare_all else "Compare all 7")
        self.wave_title.configure(text="ALL SEVEN LINE CODES · SAME INPUT" if self.compare_all
                                  else f"ENCODED SIGNAL · {self.scheme_var.get()}")
        self.draw_waveforms()

    def _delay(self) -> int:
        return {"Slow": 1100, "Normal": 550, "Fast": 180}.get(self.speed_var.get(), 550)

    def save_trace(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="line_coding_trace.txt",
                                            filetypes=(("Text files", "*.txt"), ("All files", "*.*")))
        if not path:
            return
        with open(path, "w", encoding="utf-8") as output:
            output.write(f"Digital line coding trace\nInput bits: {self.bits}\nSelected code: {self.scheme_var.get()}\n\n")
            for name in SCHEMES:
                output.write(f"{name}: {CONVENTIONS[name]}\n")
                if name in self.codes:
                    for index, encoded in enumerate(self.codes[name], 1):
                        output.write(f"  bit {index}={encoded.bit}: {LEVELS[encoded.first_half]} | {LEVELS[encoded.second_half]} — {encoded.note}\n")
                output.write("\n")
        messagebox.showinfo("Trace saved", f"Saved line coding trace to:\n{path}")


def main() -> None:
    root = tk.Tk()
    LineCodingSimulator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
