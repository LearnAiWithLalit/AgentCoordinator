"""Native desktop application for AI Assistant."""

import asyncio
import json
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from ..agents.coordinator import AgentCoordinator
from ..config.manager import ConfigManager
from ..config.settings import load_config, save_user_config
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

    async def send(self, message: str, agent: str, combo_id: str = "") -> dict[str, str]:
        if self.coordinator is None:
            config = ConfigManager()
            provider_router = build_provider_router(config)
            self.coordinator = AgentCoordinator(
                config.settings, provider_router, workspace_dir=self.workspace
            )
            self.session_id = await self.coordinator.start_session()

        if combo_id:
            for provider in self.coordinator.provider_router.providers:
                if provider.name == "omniroute":
                    provider.default_model = combo_id
                    provider.model_list = [combo_id]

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
        self.combo_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self.model_status_var = tk.StringVar()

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
        ttk.Button(sidebar, text="Settings", command=self._open_settings).pack(fill=tk.X, pady=(9, 0))
        ttk.Button(sidebar, text="Gateway connection", command=self._open_gateway_settings).pack(fill=tk.X, pady=(9, 0))
        ttk.Button(sidebar, text="My Combos", command=self._open_combos).pack(fill=tk.X, pady=(9, 0))
        ttk.Button(sidebar, text="Agent assignments", command=self._open_agent_assignments).pack(fill=tk.X, pady=(9, 0))

        ttk.Label(sidebar, text="AGENT", style="Muted.TLabel").pack(anchor=tk.W, pady=(26, 6))
        agent_select = ttk.Combobox(
            sidebar, textvariable=self.agent_var, state="readonly",
            values=("code", "chat", "browser", "memory"),
        )
        agent_select.pack(fill=tk.X)
        ttk.Label(sidebar, text="ACTIVE COMBO", style="Muted.TLabel").pack(anchor=tk.W, pady=(18, 6))
        self.combo_select = ttk.Combobox(sidebar, textvariable=self.combo_var, state="readonly")
        self.combo_select.pack(fill=tk.X)

        ttk.Label(sidebar, text="PROJECT FOLDER", style="Muted.TLabel").pack(anchor=tk.W, pady=(24, 6))
        folder_label = tk.Label(
            sidebar, textvariable=self.workspace_var, bg=SURFACE, fg=TEXT,
            justify=tk.LEFT, anchor=tk.W, wraplength=210,
        )
        folder_label.pack(fill=tk.X)
        ttk.Button(sidebar, text="Choose folder", command=self._choose_workspace).pack(fill=tk.X, pady=(9, 0))
        ttk.Label(sidebar, text="ACTIVE CONFIGURATION", style="Muted.TLabel").pack(anchor=tk.W, pady=(24, 6))
        ttk.Label(sidebar, textvariable=self.model_status_var, style="Muted.TLabel", wraplength=210).pack(anchor=tk.W)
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
        self._refresh_configuration_status()
        self._refresh_combos()
        self.agent_var.trace_add("write", lambda *_args: self._select_agent_combo())

    def _refresh_combos(self) -> None:
        combos = load_config().omniroute.combos
        values = [f"{item.get('name', item.get('id', 'Combo'))} — {item.get('id', '')}" for item in combos if item.get("id")]
        self.combo_select["values"] = values
        if values and self.combo_var.get() not in values:
            self.combo_var.set(values[0])
        self._select_agent_combo()

    def _select_agent_combo(self) -> None:
        combo_id = load_config().omniroute.agent_combos.get(self.agent_var.get())
        if not combo_id:
            return
        for value in self.combo_select["values"]:
            if value.endswith(f" — {combo_id}"):
                self.combo_var.set(value)
                return

    def _selected_combo_id(self) -> str:
        return self.combo_var.get().rsplit(" — ", 1)[-1] if " — " in self.combo_var.get() else ""

    def _refresh_configuration_status(self) -> None:
        """Show the configured routing mode and first eligible provider."""
        settings = load_config()
        providers = [settings.ollama, settings.anthropic, settings.openai]
        if settings.failover.mode == "local_only":
            providers = [settings.ollama]
        elif settings.failover.mode == "cloud_only":
            providers = [settings.anthropic, settings.openai]

        selected = next(
            (
                provider
                for provider in providers
                if provider.enabled
                and (provider.name == "ollama" or (provider.api_key and not provider.api_key.startswith("${")))
            ),
            None,
        )
        if selected is None:
            summary = "No configured provider\nOpen Settings to add an API key or enable Ollama."
        else:
            summary = (
                f"Mode: {settings.failover.mode}\n"
                f"Preferred: {selected.name.title()}\n"
                f"Model: {selected.default_model}"
            )
        self.model_status_var.set(summary)

    def _open_settings(self) -> None:
        """Open settings for supported providers and model routing."""
        settings_window = tk.Toplevel(self)
        settings_window.title("AI Assistant Settings")
        settings_window.transient(self)
        settings_window.grab_set()
        settings_window.configure(bg=BACKGROUND)
        settings_window.resizable(False, False)

        frame = ttk.Frame(settings_window, padding=24)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text="Providers and Models", font=("Sans", 16, "bold")).grid(
            row=0, column=0, columnspan=2, sticky=tk.W
        )
        ttk.Label(
            frame,
            text="Keys are saved only on this computer in ~/.ai-assistant/config.yaml.",
            style="Muted.TLabel",
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(4, 20))

        provider_var = tk.StringVar(value="ollama")
        mode_var = tk.StringVar(value=load_config().failover.mode)
        enabled_var = tk.BooleanVar()
        model_var = tk.StringVar()
        key_var = tk.StringVar()
        endpoint_var = tk.StringVar()

        ttk.Label(frame, text="Routing mode").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Combobox(
            frame,
            textvariable=mode_var,
            state="readonly",
            values=("auto", "local_only", "cloud_only", "hybrid_balanced", "hybrid_cost_optimized"),
            width=30,
        ).grid(row=2, column=1, sticky=tk.EW, pady=5)
        ttk.Label(frame, text="Provider").grid(row=3, column=0, sticky=tk.W, pady=5)
        provider_select = ttk.Combobox(
            frame, textvariable=provider_var, state="readonly", values=("ollama", "anthropic", "openai"), width=30
        )
        provider_select.grid(row=3, column=1, sticky=tk.EW, pady=5)
        ttk.Checkbutton(frame, text="Enable this provider", variable=enabled_var).grid(
            row=4, column=1, sticky=tk.W, pady=5
        )
        ttk.Label(frame, text="Model").grid(row=5, column=0, sticky=tk.W, pady=5)
        ttk.Entry(frame, textvariable=model_var, width=33).grid(row=5, column=1, sticky=tk.EW, pady=5)
        endpoint_label = ttk.Label(frame, text="Ollama endpoint")
        endpoint_entry = ttk.Entry(frame, textvariable=endpoint_var, width=33)
        key_label = ttk.Label(frame, text="API key")
        key_entry = ttk.Entry(frame, textvariable=key_var, show="•", width=33)

        def load_provider(*_args: object) -> None:
            current = load_config()
            provider = getattr(current, provider_var.get())
            enabled_var.set(provider.enabled)
            model_var.set(provider.default_model or "")
            endpoint_var.set(provider.endpoint or "")
            key_var.set("" if not provider.api_key or provider.api_key.startswith("${") else provider.api_key)
            is_ollama = provider.name == "ollama"
            if is_ollama:
                key_label.grid_remove()
                key_entry.grid_remove()
                endpoint_label.grid(row=6, column=0, sticky=tk.W, pady=5)
                endpoint_entry.grid(row=6, column=1, sticky=tk.EW, pady=5)
            else:
                endpoint_label.grid_remove()
                endpoint_entry.grid_remove()
                key_label.grid(row=6, column=0, sticky=tk.W, pady=5)
                key_entry.grid(row=6, column=1, sticky=tk.EW, pady=5)

        def save_settings() -> None:
            provider_name = provider_var.get()
            provider_values: dict[str, object] = {
                "enabled": enabled_var.get(),
                "default_model": model_var.get().strip(),
            }
            if provider_name == "ollama":
                provider_values["endpoint"] = endpoint_var.get().strip()
            elif key_var.get().strip():
                provider_values["api_key"] = key_var.get().strip()

            save_user_config(
                {"failover": {"mode": mode_var.get()}, provider_name: provider_values}
            )
            self.backend.reset()
            self._refresh_configuration_status()
            self.status_var.set("Settings saved. New requests use the updated configuration.")
            settings_window.destroy()
            messagebox.showinfo("Settings saved", "Your provider and model settings are ready to use.")

        provider_select.bind("<<ComboboxSelected>>", load_provider)
        ttk.Button(frame, text="Cancel", command=settings_window.destroy).grid(row=7, column=0, pady=(22, 0), sticky=tk.W)
        ttk.Button(frame, text="Save settings", style="Accent.TButton", command=save_settings).grid(
            row=7, column=1, pady=(22, 0), sticky=tk.E
        )
        frame.columnconfigure(1, weight=1)
        load_provider()

    def _open_gateway_settings(self) -> None:
        """Configure, test, and discover models from an OmniRoute gateway."""
        window = tk.Toplevel(self)
        window.title("OmniRoute Gateway Connection")
        window.transient(self)
        window.grab_set()
        window.configure(bg=BACKGROUND)
        frame = ttk.Frame(window, padding=24)
        frame.pack(fill=tk.BOTH, expand=True)
        gateway = load_config().omniroute
        url_var = tk.StringVar(value=gateway.endpoint)
        key_var = tk.StringVar(value="" if not gateway.api_key or gateway.api_key.startswith("${") else gateway.api_key)
        scheme_var = tk.StringVar(value=gateway.auth_scheme)
        discover_var = tk.BooleanVar(value=gateway.model_discovery)
        enabled_var = tk.BooleanVar(value=gateway.enabled)
        status_var = tk.StringVar(value="Enter your gateway details, then test the connection.")
        ttk.Label(frame, text="Gateway credentials", font=("Sans", 16, "bold")).grid(row=0, column=0, columnspan=2, sticky=tk.W)
        fields = (("Gateway base URL", url_var, False), ("Gateway API key", key_var, True))
        for row, (label, variable, secret) in enumerate(fields, start=1):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky=tk.W, pady=6)
            ttk.Entry(frame, textvariable=variable, show="•" if secret else "", width=48).grid(row=row, column=1, sticky=tk.EW, pady=6)
        ttk.Label(frame, text="Gateway auth scheme").grid(row=3, column=0, sticky=tk.W, pady=6)
        ttk.Combobox(frame, textvariable=scheme_var, state="readonly", values=("x-api-key", "bearer"), width=45).grid(row=3, column=1, sticky=tk.EW, pady=6)
        ttk.Label(frame, text="Custom inference headers (JSON)").grid(row=4, column=0, sticky=tk.NW, pady=6)
        headers = tk.Text(frame, height=4, width=48, bg=SURFACE, fg=TEXT, insertbackground=TEXT)
        headers.insert("1.0", json.dumps(gateway.custom_headers, indent=2))
        headers.grid(row=4, column=1, sticky=tk.EW, pady=6)
        ttk.Checkbutton(frame, text="Enable OmniRoute gateway", variable=enabled_var).grid(row=5, column=1, sticky=tk.W)
        ttk.Checkbutton(frame, text="Discover models from /models", variable=discover_var).grid(row=6, column=1, sticky=tk.W)
        ttk.Label(frame, text="Model list (one ID per line; first is default)").grid(row=7, column=0, sticky=tk.NW, pady=6)
        models = tk.Text(frame, height=7, width=48, bg=SURFACE, fg=TEXT, insertbackground=TEXT)
        models.insert("1.0", "\n".join(gateway.model_list))
        models.grid(row=7, column=1, sticky=tk.EW, pady=6)

        def values() -> dict[str, object]:
            try:
                custom_headers = json.loads(headers.get("1.0", tk.END).strip() or "{}")
                if not isinstance(custom_headers, dict):
                    raise ValueError("Headers must be a JSON object")
            except (json.JSONDecodeError, ValueError) as error:
                raise ValueError(f"Custom headers are invalid: {error}") from error
            model_list = [item.strip() for item in models.get("1.0", tk.END).splitlines() if item.strip()]
            return {"enabled": enabled_var.get(), "endpoint": url_var.get().strip(), "api_key": key_var.get().strip(), "auth_scheme": scheme_var.get(), "custom_headers": custom_headers, "model_discovery": discover_var.get(), "model_list": model_list, "default_model": model_list[0] if model_list else "auto/claude"}

        def save() -> None:
            try:
                save_user_config({"omniroute": values()})
            except ValueError as error:
                messagebox.showerror("Invalid gateway settings", str(error))
                return
            self.backend.reset(); self._refresh_configuration_status(); window.destroy()

        def test() -> None:
            try:
                config = values()
            except ValueError as error:
                messagebox.showerror("Invalid gateway settings", str(error)); return
            async def discover() -> list[str]:
                from ..providers.omniroute import OmnirouteProvider
                provider = OmnirouteProvider(config)
                return [model.id for model in await provider.get_available_models(True)]
            def worker() -> None:
                try:
                    found = asyncio.run(discover())
                    self.after(0, lambda: status_var.set(f"Connected. Gateway advertises {len(found)} models. Add only your combos in My Combos."))
                except Exception as error:
                    self.after(0, lambda: status_var.set(f"Connection failed: {error}"))
            threading.Thread(target=worker, daemon=True).start()
            status_var.set("Testing gateway and discovering models…")

        ttk.Label(frame, textvariable=status_var, style="Muted.TLabel", wraplength=480).grid(row=8, column=0, columnspan=2, sticky=tk.W, pady=(12, 0))
        ttk.Button(frame, text="Test & discover models", command=test).grid(row=9, column=0, pady=(18, 0), sticky=tk.W)
        ttk.Button(frame, text="Save gateway", style="Accent.TButton", command=save).grid(row=9, column=1, pady=(18, 0), sticky=tk.E)
        frame.columnconfigure(1, weight=1)

    def _choose_workspace(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.backend.workspace)
        if not selected:
            return
        workspace = Path(selected)
        self.workspace_var.set(str(workspace))
        self.backend.reset(workspace)
        self._append("system", f"Project changed to {workspace}. Started a new chat.")
        self.status_var.set("Ready")

    def _open_combos(self) -> None:
        """Let the user expose only their own OmniRoute combo aliases."""
        window = tk.Toplevel(self)
        window.title("My OmniRoute Combos")
        window.transient(self)
        window.grab_set()
        window.configure(bg=BACKGROUND)
        frame = ttk.Frame(window, padding=24)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text="My Combos", font=("Sans", 16, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="Add only aliases you created in OmniRoute. Raw models remain hidden.", style="Muted.TLabel").pack(anchor=tk.W, pady=(4, 14))
        combo_list = tk.Listbox(frame, height=8, bg=SURFACE, fg=TEXT, selectbackground=ACCENT, relief=tk.FLAT)
        combo_list.pack(fill=tk.BOTH, expand=True)
        saved = list(load_config().omniroute.combos)
        def redraw() -> None:
            combo_list.delete(0, tk.END)
            for combo in saved:
                combo_list.insert(tk.END, f"{combo['name']} — {combo['id']}")
        redraw()
        form = ttk.Frame(frame); form.pack(fill=tk.X, pady=(12, 0))
        name_var, id_var = tk.StringVar(), tk.StringVar()
        ttk.Entry(form, textvariable=name_var, width=20).pack(side=tk.LEFT)
        ttk.Entry(form, textvariable=id_var, width=34).pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)
        def add() -> None:
            name, combo_id = name_var.get().strip(), id_var.get().strip()
            if not name or not combo_id:
                messagebox.showerror("Combo required", "Enter a display name and OmniRoute combo ID."); return
            saved.append({"name": name, "id": combo_id}); name_var.set(""); id_var.set(""); redraw()
        def remove() -> None:
            selected = combo_list.curselection()
            if selected:
                saved.pop(selected[0]); redraw()
        ttk.Button(frame, text="Add combo", command=add).pack(anchor=tk.W, pady=(8, 0))
        actions = ttk.Frame(frame); actions.pack(fill=tk.X, pady=(16, 0))
        ttk.Button(actions, text="Remove selected", command=remove).pack(side=tk.LEFT)
        def save() -> None:
            ids = [combo["id"] for combo in saved] or ["auto/claude"]
            save_user_config({"omniroute": {"combos": saved, "model_list": ids, "default_model": ids[0]}})
            self.backend.reset(); self._refresh_combos(); self._refresh_configuration_status(); window.destroy()
        ttk.Button(actions, text="Save combos", style="Accent.TButton", command=save).pack(side=tk.RIGHT)

    def _open_agent_assignments(self) -> None:
        """Assign a saved OmniRoute combo to each built-in agent."""
        combos = load_config().omniroute.combos
        if not combos:
            messagebox.showinfo("Add combos first", "Open My Combos and save at least one combo before assigning agents.")
            return
        window = tk.Toplevel(self)
        window.title("Agent Combo Assignments")
        window.transient(self)
        window.grab_set()
        window.configure(bg=BACKGROUND)
        frame = ttk.Frame(window, padding=24)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text="Agent Assignments", font=("Sans", 16, "bold")).grid(row=0, column=0, columnspan=2, sticky=tk.W)
        ttk.Label(frame, text="Each agent automatically uses its selected OmniRoute combo.", style="Muted.TLabel").grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(4, 16))
        values = [f"{combo['name']} — {combo['id']}" for combo in combos]
        assignments = load_config().omniroute.agent_combos
        variables: dict[str, tk.StringVar] = {}
        for row, agent in enumerate(("code", "chat", "browser", "memory"), start=2):
            ttk.Label(frame, text=f"{agent.title()} agent").grid(row=row, column=0, sticky=tk.W, pady=6)
            selected = next((value for value in values if value.endswith(f" — {assignments.get(agent, '')}")), values[0])
            variable = tk.StringVar(value=selected); variables[agent] = variable
            ttk.Combobox(frame, textvariable=variable, values=values, state="readonly", width=35).grid(row=row, column=1, sticky=tk.EW, pady=6)
        def save() -> None:
            mapping = {agent: variable.get().rsplit(" — ", 1)[-1] for agent, variable in variables.items()}
            save_user_config({"omniroute": {"agent_combos": mapping}})
            self._select_agent_combo(); self.backend.reset(); window.destroy()
        ttk.Button(frame, text="Save assignments", style="Accent.TButton", command=save).grid(row=6, column=1, sticky=tk.E, pady=(16, 0))
        frame.columnconfigure(1, weight=1)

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
        threading.Thread(target=self._run_request, args=(message, agent, self._selected_combo_id()), daemon=True).start()

    def _run_request(self, message: str, agent: str, combo_id: str) -> None:
        try:
            self.results.put(asyncio.run(self.backend.send(message, agent, combo_id)))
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
