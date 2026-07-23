"""Native desktop application for AI Assistant."""

import asyncio
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Optional

from ..agents.coordinator import AgentCoordinator
from ..config.manager import ConfigManager
from ..providers.factory import build_provider_router


BACKGROUND = "#111827"
SURFACE = "#1f2937"
SURFACE_LIGHT = "#374151"
TEXT = "#f9fafb"
MUTED = "#9ca3af"
ACCENT = "#6366f1"
USER_BUBBLE = "#312e81"
ASSISTANT_BUBBLE = "#1f2937"


class AssistantBackend:
    """Keeps one coordinator and conversation alive for the GUI session."""

    def __init__(self) -> None:
        self.coordinator: Optional[AgentCoordinator] = None
        self.session_id: Optional[str] = None
        self.workspace = Path.cwd()

    async def send(self, message: str, agent: str) -> dict[str, str]:
        if self.coordinator is None:
            config = ConfigManager()
            provider_router = build_provider_router(config)
            self.coordinator = AgentCoordinator(
                config.settings, provider_router, workspace_dir=self.workspace
            )
            self.session_id = await self.coordinator.start_session()

        response = await self.coordinator.process_message(
            message, session_id=self.session_id, explicit_agent=agent
        )
        if "error" in response:
            return {"error": str(response["error"])}
        return {
            "content": str(response.get("content", "No response returned.")),
            "agent": str(response.get("agent", agent)),
        }

    def reset(self, workspace: Optional[Path] = None) -> None:
        if workspace is not None:
            self.workspace = workspace
        self.coordinator = None
        self.session_id = None


class AssistantApp(tk.Tk):
    """A compact, terminal-free chat workspace."""

    def __init__(self) -> None:
        super().__init__()
        self.title("AI Assistant")
        self.geometry("1180x760")
        self.minsize(860, 560)
        self.configure(bg=BACKGROUND)

        self.backend = AssistantBackend()
        self.results: queue.Queue[dict[str, str]] = queue.Queue()
        self.is_waiting = False
        self.workspace_var = tk.StringVar(value=str(self.backend.workspace))
        self.agent_var = tk.StringVar(value="code")
        self.status_var = tk.StringVar(value="Ready")

        self._configure_style()
        self._build_layout()
        self.after(100, self._check_results)

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BACKGROUND)
        style.configure("Side.TFrame", background=SURFACE)
        style.configure("TLabel", background=BACKGROUND, foreground=TEXT, font=("Sans", 10))
        style.configure("Muted.TLabel", background=SURFACE, foreground=MUTED)
        style.configure("Title.TLabel", background=SURFACE, foreground=TEXT, font=("Sans", 18, "bold"))
        style.configure("TButton", background=SURFACE_LIGHT, foreground=TEXT, borderwidth=0, padding=9)
        style.map("TButton", background=[("active", ACCENT)])
        style.configure("Accent.TButton", background=ACCENT, foreground=TEXT, font=("Sans", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#4f46e5")])
        style.configure("TCombobox", fieldbackground=SURFACE_LIGHT, background=SURFACE_LIGHT, foreground=TEXT)

    def _build_layout(self) -> None:
        sidebar = ttk.Frame(self, style="Side.TFrame", width=250, padding=18)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        ttk.Label(sidebar, text="AI Assistant", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(sidebar, text="Your local coding workspace", style="Muted.TLabel").pack(anchor=tk.W, pady=(3, 26))
        ttk.Button(sidebar, text="+  New chat", command=self._new_chat).pack(fill=tk.X)

        ttk.Label(sidebar, text="AGENT", style="Muted.TLabel").pack(anchor=tk.W, pady=(26, 6))
        agent_select = ttk.Combobox(
            sidebar, textvariable=self.agent_var, state="readonly",
            values=("code", "chat", "browser", "memory"),
        )
        agent_select.pack(fill=tk.X)

        ttk.Label(sidebar, text="PROJECT FOLDER", style="Muted.TLabel").pack(anchor=tk.W, pady=(24, 6))
        folder_label = tk.Label(
            sidebar, textvariable=self.workspace_var, bg=SURFACE, fg=TEXT,
            justify=tk.LEFT, anchor=tk.W, wraplength=210,
        )
        folder_label.pack(fill=tk.X)
        ttk.Button(sidebar, text="Choose folder", command=self._choose_workspace).pack(fill=tk.X, pady=(9, 0))
        ttk.Label(sidebar, textvariable=self.status_var, style="Muted.TLabel", wraplength=210).pack(side=tk.BOTTOM, anchor=tk.W)

        main = ttk.Frame(self, padding=(28, 24, 28, 24))
        main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ttk.Label(main, text="How can I help with your project?", font=("Sans", 16, "bold")).pack(anchor=tk.W)
        ttk.Label(main, text="Ask for code, debugging, explanations, or a file review.", foreground=MUTED).pack(anchor=tk.W, pady=(4, 18))

        self.transcript = tk.Text(
            main, bg=BACKGROUND, fg=TEXT, insertbackground=TEXT, relief=tk.FLAT,
            wrap=tk.WORD, state=tk.DISABLED, font=("Sans", 11), padx=6, pady=6,
        )
        self.transcript.pack(fill=tk.BOTH, expand=True)
        self.transcript.tag_configure("user", foreground="#c7d2fe", font=("Sans", 11, "bold"), spacing1=14)
        self.transcript.tag_configure("assistant", foreground=TEXT, spacing1=14)
        self.transcript.tag_configure("system", foreground=MUTED, font=("Sans", 10, "italic"), spacing1=14)
        self._append("system", "Choose a project folder, then describe what you want to build or fix.")

        composer = ttk.Frame(main)
        composer.pack(fill=tk.X, pady=(18, 0))
        self.input = tk.Text(
            composer, height=4, bg=SURFACE, fg=TEXT, insertbackground=TEXT,
            relief=tk.FLAT, wrap=tk.WORD, font=("Sans", 11), padx=12, pady=10,
        )
        self.input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.input.bind("<Control-Return>", self._send_event)
        self.send_button = ttk.Button(composer, text="Send", style="Accent.TButton", command=self._send)
        self.send_button.pack(side=tk.LEFT, padx=(12, 0), fill=tk.Y)

    def _choose_workspace(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.backend.workspace)
        if not selected:
            return
        workspace = Path(selected)
        self.workspace_var.set(str(workspace))
        self.backend.reset(workspace)
        self._append("system", f"Project changed to {workspace}. Started a new chat.")
        self.status_var.set("Ready")

    def _new_chat(self) -> None:
        self.backend.reset()
        self._append("system", "Started a new chat.")
        self.status_var.set("Ready")

    def _send_event(self, _event: tk.Event) -> str:
        self._send()
        return "break"

    def _send(self) -> None:
        message = self.input.get("1.0", tk.END).strip()
        if not message or self.is_waiting:
            return
        self.input.delete("1.0", tk.END)
        self._append("user", f"You\n{message}")
        self.is_waiting = True
        self.send_button.configure(state=tk.DISABLED)
        self.status_var.set("Working…")
        agent = self.agent_var.get()
        threading.Thread(target=self._run_request, args=(message, agent), daemon=True).start()

    def _run_request(self, message: str, agent: str) -> None:
        try:
            self.results.put(asyncio.run(self.backend.send(message, agent)))
        except Exception as error:
            self.results.put({"error": str(error)})

    def _check_results(self) -> None:
        try:
            while True:
                result = self.results.get_nowait()
                if "error" in result:
                    self._append("assistant", f"Error\n{result['error']}")
                    self.status_var.set("Request failed")
                else:
                    self._append("assistant", f"{result['agent'].title()} agent\n{result['content']}")
                    self.status_var.set("Ready")
                self.is_waiting = False
                self.send_button.configure(state=tk.NORMAL)
        except queue.Empty:
            pass
        self.after(100, self._check_results)

    def _append(self, tag: str, text: str) -> None:
        self.transcript.configure(state=tk.NORMAL)
        self.transcript.insert(tk.END, f"{text}\n", tag)
        self.transcript.configure(state=tk.DISABLED)
        self.transcript.see(tk.END)


def main() -> None:
    """Launch the desktop application."""
    app = AssistantApp()
    app.mainloop()
