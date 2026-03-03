#!/usr/bin/env python3
"""
Kodlaar CLI — Terminal AI Asistani
Kullanim: kodlaar
"""

import os
import sys
import io
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

CONFIG_DIR = Path.home() / ".kodlaar"
CONFIG_ENV = CONFIG_DIR / ".env"
load_dotenv(CONFIG_ENV)
load_dotenv(override=False)

# ── Bagimlilik kontrolu ───────────────────────────────────────────────────────
try:
    from groq import Groq, APIStatusError, APIConnectionError, RateLimitError
except ImportError:
    print("Eksik paket: pip install groq")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.live import Live
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.markup import escape
    from rich.rule import Rule
    from rich import box
except ImportError:
    print("Eksik paket: pip install rich")
    sys.exit(1)

try:
    from prompt_toolkit import PromptSession
    from prompt_toolkit.history import FileHistory
    from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
    from prompt_toolkit.formatted_text import HTML
    from prompt_toolkit.styles import Style
except ImportError:
    print("Eksik paket: pip install prompt_toolkit")
    sys.exit(1)

try:
    import pyfiglet
except ImportError:
    print("Eksik paket: pip install pyfiglet")
    sys.exit(1)

# ── API Key kurulumu ──────────────────────────────────────────────────────────

def _setup_api_key() -> str:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if key:
        return key

    print()
    print("  Kodlaar CLI — Ilk Kurulum")
    print("  ─────────────────────────────────────────")
    print("  Groq API key gerekli.")
    print("  Ucretsiz almak icin: https://console.groq.com")
    print()
    print("  API Key: ", end="", flush=True)
    try:
        key = input().strip()
    except (KeyboardInterrupt, EOFError):
        print("\n  Iptal edildi.")
        sys.exit(0)

    if not key:
        print("  Hata: API key bos olamaz.")
        sys.exit(1)

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_ENV.write_text(f"GROQ_API_KEY={key}\n", encoding="utf-8")
    os.environ["GROQ_API_KEY"] = key
    print(f"  Kaydedildi -> {CONFIG_ENV}")
    print()
    return key

API_KEY = _setup_api_key()

# ── Sabitler ──────────────────────────────────────────────────────────────────

MODEL            = "meta-llama/llama-4-maverick-17b-128e-instruct"
MODEL_SHORT      = "Llama 4 Maverick"
VERSION          = "1.0.0"
HISTORY_FILE     = Path.home() / ".kodlaar_history"
CWD              = Path.cwd()
LIME             = "#39ff14"
DARK             = "#1a1a1a"
MAX_TOOL_ITERS   = 10
MAX_HISTORY_LEN  = 40

# ── Konsol ────────────────────────────────────────────────────────────────────

_utf8_out = (
    io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    if hasattr(sys.stdout, "buffer") else sys.stdout
)
console = Console(file=_utf8_out, force_terminal=True, legacy_windows=False)

# ── Banner ────────────────────────────────────────────────────────────────────

def _banner() -> None:
    console.clear()

    # Logo
    logo = Text(pyfiglet.figlet_format("KODLAAR", font="doom"), style=f"bold {LIME}")
    console.print(logo, justify="center")

    # Versiyon + model satiri
    top = Text(justify="center")
    top.append(f" v{VERSION} ", style=f"bold {LIME}")
    top.append("  |  ",         style="dim")
    top.append(MODEL_SHORT,     style="bold white")
    top.append("  |  ",         style="dim")
    top.append("kodlaar.com",   style=f"dim {LIME}")
    console.print(top, justify="center")
    console.print()

    # Calisma dizini + zaman
    now  = datetime.now().strftime("%d %b %Y  %H:%M")
    meta = Text()
    meta.append("  dir  ", style=f"bold black on {LIME}")
    meta.append(f"  {CWD}", style="bold white")
    meta.append("   ", style="")
    meta.append(now,  style="dim")
    console.print(meta)
    console.print()

    # Kisayol cubugu
    shortcuts = [
        ("/clear", "yeni oturum"),
        ("/model", "model degistir"),
        ("/help",  "yardim"),
        ("exit",   "cikis"),
    ]
    bar = Text()
    for i, (k, v) in enumerate(shortcuts):
        if i:
            bar.append("   ", style="")
        bar.append(f" {k} ", style=f"bold black on {LIME}")
        bar.append(f" {v}", style="dim white")
    console.print(bar)
    console.print(Rule(style=f"dim {LIME}"))
    console.print()

# ── Araclar ───────────────────────────────────────────────────────────────────

def read_file(path: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.exists():
            return f"ERROR: file not found -> {path}"
        if p.stat().st_size > 1_000_000:
            return "ERROR: file too large (>1MB)"
        return p.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"ERROR: {e}"


def write_file(path: str, content: str) -> str:
    try:
        p = Path(path).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"OK: written -> {path} ({len(content)} chars)"
    except Exception as e:
        return f"ERROR: {e}"


def list_files(directory: str = ".") -> str:
    try:
        p = Path(directory).expanduser()
        if not p.is_dir():
            return f"ERROR: directory not found -> {directory}"
        items = []
        for item in sorted(p.iterdir()):
            if item.name.startswith("."):
                continue
            tag  = "DIR " if item.is_dir() else "FILE"
            size = "" if item.is_dir() else f"  {item.stat().st_size:,} B"
            items.append(f"{tag}  {item.name}{size}")
        return "\n".join(items) if items else "(empty)"
    except Exception as e:
        return f"ERROR: {e}"


def run_command(command: str, timeout: int = 30) -> str:
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True,
            text=True, timeout=timeout, cwd=str(CWD),
            encoding="utf-8", errors="replace",
        )
        parts = []
        if result.stdout.strip():
            parts.append(result.stdout.strip())
        if result.stderr.strip():
            parts.append(f"stderr: {result.stderr.strip()}")
        parts.append(f"exit_code: {result.returncode}")
        return "\n".join(parts)
    except subprocess.TimeoutExpired:
        return f"ERROR: timeout ({timeout}s)"
    except Exception as e:
        return f"ERROR: {e}"


def get_file_info(path: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.exists():
            return f"ERROR: not found -> {path}"
        s = p.stat()
        return json.dumps({
            "path":     str(p.resolve()),
            "type":     "directory" if p.is_dir() else "file",
            "size":     s.st_size,
            "modified": datetime.fromtimestamp(s.st_mtime).isoformat(),
            "ext":      p.suffix,
        }, indent=2)
    except Exception as e:
        return f"ERROR: {e}"


TOOL_MAP = {
    "read_file":     read_file,
    "write_file":    write_file,
    "list_files":    list_files,
    "run_command":   run_command,
    "get_file_info": get_file_info,
}

TOOLS = [
    {"type": "function", "function": {
        "name": "read_file",
        "description": "Read the contents of a file.",
        "parameters": {"type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"]},
    }},
    {"type": "function", "function": {
        "name": "write_file",
        "description": "Write or create a file with given content.",
        "parameters": {"type": "object",
            "properties": {
                "path":    {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path", "content"]},
    }},
    {"type": "function", "function": {
        "name": "list_files",
        "description": "List files and folders in a directory.",
        "parameters": {"type": "object",
            "properties": {"directory": {"type": "string"}},
            "required": []},
    }},
    {"type": "function", "function": {
        "name": "run_command",
        "description": "Run a shell/terminal command and return output.",
        "parameters": {"type": "object",
            "properties": {
                "command": {"type": "string"},
                "timeout": {"type": "integer"},
            },
            "required": ["command"]},
    }},
    {"type": "function", "function": {
        "name": "get_file_info",
        "description": "Get metadata about a file or directory.",
        "parameters": {"type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"]},
    }},
]

TOOL_ICONS = {
    "read_file":     ("read",  "cyan"),
    "write_file":    ("write", "yellow"),
    "list_files":    ("ls",    "blue"),
    "run_command":   ("run",   "magenta"),
    "get_file_info": ("info",  "white"),
}

# ── Sistem Prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = (
    "You are Kodlaar CLI, a powerful terminal AI assistant running on the user's computer.\n"
    "Complete tasks step by step using the available tools.\n\n"
    "Rules:\n"
    "- Always respond in Turkish.\n"
    "- Use tools for all file and command operations.\n"
    "- Write working code on the first try.\n"
    "- If something fails, diagnose and fix it.\n"
    f"- Working directory: {CWD}\n"
    f"- Date/time: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
    f"- OS: {sys.platform}\n"
)

# ── CLI Sinifi ────────────────────────────────────────────────────────────────

class KodlaarCLI:
    def __init__(self) -> None:
        self.client   = Groq(api_key=API_KEY)
        self.history: list = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.turn     = 0

        try:
            self.session: PromptSession | None = PromptSession(
                history=FileHistory(str(HISTORY_FILE)),
                auto_suggest=AutoSuggestFromHistory(),
                style=Style.from_dict({"prompt": f"bold ansigreen"}),
            )
        except Exception:
            self.session = None

    # ── Yardimci ─────────────────────────────────────────────────────────────

    def _trim(self) -> None:
        if len(self.history) > MAX_HISTORY_LEN + 1:
            self.history = [self.history[0]] + self.history[-MAX_HISTORY_LEN:]

    def reset(self) -> None:
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.turn    = 0

    def _prompt_str(self) -> str:
        dirname = CWD.name or str(CWD)
        return f"kodlaar {dirname} > "

    # ── Streaming tur ────────────────────────────────────────────────────────

    def _stream_turn(self) -> tuple[str, list]:
        """Bir API turunu stream eder. (tam_metin, arac_listesi) doner."""
        SPIN = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]
        full_text      = ""
        tool_calls_raw: list[dict] = []
        frame          = 0

        stream = self.client.chat.completions.create(
            model=MODEL,
            messages=self.history,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=4096,
            stream=True,
        )

        with Live(console=console, refresh_per_second=20) as live:
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta

                # Metin akisi
                if delta.content:
                    full_text += delta.content
                    live.update(Panel(
                        Markdown(full_text + " ▌"),
                        border_style=LIME,
                        box=box.HEAVY_HEAD,
                        padding=(1, 3),
                    ))

                # Arac cagrisi birikim
                elif getattr(delta, "tool_calls", None):
                    for tc in delta.tool_calls:
                        idx = tc.index
                        while len(tool_calls_raw) <= idx:
                            tool_calls_raw.append({"id": "", "name": "", "arguments": ""})
                        if tc.id:
                            tool_calls_raw[idx]["id"] += tc.id
                        if tc.function:
                            if tc.function.name:
                                tool_calls_raw[idx]["name"] += tc.function.name
                            if tc.function.arguments:
                                tool_calls_raw[idx]["arguments"] += tc.function.arguments
                    frame = (frame + 1) % len(SPIN)
                    names = ", ".join(t["name"] for t in tool_calls_raw if t["name"])
                    live.update(Text(
                        f"\n  {SPIN[frame]}  {names or 'dusunuyor'}...\n",
                        style=f"italic dim {LIME}",
                    ))

                # Sadece spinner (ilk tokenlar gelmeden once)
                else:
                    frame = (frame + 1) % len(SPIN)
                    live.update(Text(
                        f"\n  {SPIN[frame]}  dusunuyor...\n",
                        style=f"italic dim {LIME}",
                    ))

            # Son guncelleme — imlecsiz temiz panel
            if full_text:
                live.update(Panel(
                    Markdown(full_text),
                    border_style=LIME,
                    box=box.HEAVY_HEAD,
                    padding=(1, 3),
                ))

        return full_text, tool_calls_raw

    # ── Mesaj gonder ─────────────────────────────────────────────────────────

    def send(self, user_input: str) -> None:
        self.turn += 1
        self.history.append({"role": "user", "content": user_input})
        self._trim()
        console.print()

        t_start = time.perf_counter()

        for _ in range(MAX_TOOL_ITERS):
            try:
                full_text, tool_calls_raw = self._stream_turn()
            except RateLimitError:
                console.print(f"  [bold red]x[/bold red]  Rate limit. Lutfen bekle ve tekrar dene.")
                return
            except APIConnectionError:
                console.print(f"  [bold red]x[/bold red]  Baglanti hatasi. Internet baglantini kontrol et.")
                return
            except APIStatusError as e:
                console.print(f"  [bold red]x[/bold red]  API hatasi [{e.status_code}]: {escape(e.message)}")
                return

            # Arac cagrisi var mi?
            if tool_calls_raw:
                self.history.append({
                    "role":       "assistant",
                    "content":    None,
                    "tool_calls": [
                        {"id": t["id"], "type": "function",
                         "function": {"name": t["name"], "arguments": t["arguments"]}}
                        for t in tool_calls_raw
                    ],
                })

                count = len(tool_calls_raw)
                console.print(f"  [dim]Running {count} tool{'s' if count > 1 else ''}...[/dim]")

                for i, tc in enumerate(tool_calls_raw):
                    prefix      = "  └─" if i == count - 1 else "  ├─"
                    icon, color = TOOL_ICONS.get(tc["name"], ("tool", "white"))
                    try:
                        args = json.loads(tc["arguments"])
                    except json.JSONDecodeError:
                        args = {}
                    arg_str = str(next(iter(args.values()), ""))[:60]
                    console.print(
                        Text(f"{prefix} ") +
                        Text(f" {icon} ", style=f"bold black on {color}") +
                        Text(f"  {arg_str}", style="dim")
                    )
                    fn     = TOOL_MAP.get(tc["name"])
                    result = fn(**args) if fn else f"ERROR: unknown tool -> {tc['name']}"
                    self.history.append({
                        "role":         "tool",
                        "tool_call_id": tc["id"],
                        "content":      result,
                    })

                console.print()
                continue

            # Metin yaniti
            if full_text:
                self.history.append({"role": "assistant", "content": full_text})
                elapsed = time.perf_counter() - t_start
                footer  = Text()
                footer.append(f"  {MODEL_SHORT}", style="dim")
                footer.append(f"   {elapsed:.1f}s", style=f"dim {LIME}")
                footer.append(f"   turn {self.turn}", style="dim")
                console.print(footer)
                console.print()
            break

        else:
            console.print(f"  [yellow]Uyari: Maksimum iterasyon ({MAX_TOOL_ITERS}) asildi.[/yellow]")

    # ── Komutlar ─────────────────────────────────────────────────────────────

    def _cmd_help(self) -> None:
        table = Table(box=box.SIMPLE, show_header=True, header_style=f"bold {LIME}")
        table.add_column("Komut",    style=f"bold {LIME}", width=14)
        table.add_column("Aciklama", style="white")
        table.add_row("/clear",   "Konusma gecmisini sifirlar")
        table.add_row("/model",   "Aktif modeli gosterir")
        table.add_row("/history", "Kac mesaj oldugunu gosterir")
        table.add_row("/help",    "Bu yardim ekranini gosterir")
        table.add_row("exit",     "Programdan cikar")
        console.print()
        console.print(table)
        console.print()

    def _cmd_model(self) -> None:
        console.print(f"\n  Model  :  [bold white]{MODEL}[/bold white]")
        console.print(f"  Kisaca :  [bold {LIME}]{MODEL_SHORT}[/bold {LIME}]\n")

    def _cmd_history(self) -> None:
        n = max(0, len(self.history) - 1)
        console.print(f"\n  Gecmiste [bold {LIME}]{n}[/bold {LIME}] mesaj var.\n")

    # ── Ana dongu ─────────────────────────────────────────────────────────────

    def run(self) -> None:
        _banner()

        while True:
            try:
                raw = (
                    self.session.prompt(self._prompt_str())
                    if self.session
                    else input(self._prompt_str())
                )
                user_input = raw.strip()
            except (KeyboardInterrupt, EOFError):
                console.print(f"\n[{LIME}]Gorusuruz![/{LIME}]\n")
                break

            if not user_input:
                continue

            match user_input.lower():
                case "exit" | "quit" | "q":
                    console.print(f"\n[{LIME}]Gorusuruz![/{LIME}]\n")
                    break
                case "/clear":
                    self.reset()
                    _banner()
                case "/help":
                    self._cmd_help()
                case "/model":
                    self._cmd_model()
                case "/history":
                    self._cmd_history()
                case _ if user_input.startswith("/"):
                    console.print(f"\n  [dim]Bilinmeyen komut:[/dim] {escape(user_input)}  [dim](/ help)[/dim]\n")
                case _:
                    try:
                        self.send(user_input)
                    except Exception as e:
                        console.print(f"\n  [bold red]x[/bold red]  {escape(str(e))}\n")


# ── Giris Noktasi ─────────────────────────────────────────────────────────────

def main() -> None:
    KodlaarCLI().run()

if __name__ == "__main__":
    main()
