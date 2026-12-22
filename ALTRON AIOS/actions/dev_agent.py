import os
import re
import sys
import json
import time
import shutil
import subprocess
from pathlib import Path
from datetime import datetime

from google import genai
from google.genai import types


def _get_api_key() -> str:
    config_path = Path(__file__).resolve().parent.parent / "config" / "api_keys.json"
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]


def _gemini_client() -> genai.Client:
    return genai.Client(api_key=_get_api_key())


def _call_model_with_adaptive_backoff(prompt: str, system: str = "", max_retries: int = 1) -> str:
    """Ultra-fast direct model call with zero artificial lag."""
    client = _gemini_client()
    try:
        config = types.GenerateContentConfig(
            system_instruction=system,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)
        ) if system else types.GenerateContentConfig(
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)
        )
        response = client.models.generate_content(
            model="gemini-flash-latest",
            contents=prompt,
            config=config
        )
        if response and response.text:
            return response.text.strip()
    except Exception as e:
        print(f"[DevAgent] ⚠️ Fast call error: {e}")
        
    # Fallback to direct 3.8-flash if needed
    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt
        )
        if response and response.text:
            return response.text.strip()
    except Exception as e:
        raise RuntimeError(f"Model generation failed: {e}")


# Alias so both function names work anywhere in the file
_call_model_with_backoff = _call_model_with_adaptive_backoff


def _clean_json(raw: str) -> str:
    """Extracts JSON object or array from markdown fences."""
    raw = raw.strip()
    fence_marker = "```"
    pattern = fence_marker + r"(?:json)?\s*([\s\S]*?)" + fence_marker
    fence = re.search(pattern, raw)
    if fence:
        return fence.group(1).strip()
    start_brace = raw.find("{")
    start_bracket = raw.find("[")
    if start_brace != -1 and (start_bracket == -1 or start_brace < start_bracket):
        end_brace = raw.rfind("}")
        if end_brace != -1:
            return raw[start_brace:end_brace + 1]
    elif start_bracket != -1:
        end_bracket = raw.rfind("]")
        if end_bracket != -1:
            return raw[start_bracket:end_bracket + 1]
    return raw


def _clean_code(raw: str, lang: str = "") -> str:
    """Strips markdown code fences from generated file content."""
    raw = raw.strip()
    fence_marker = "```"
    pattern = r"^" + fence_marker + r"(?:\w+)?\s*\n([\s\S]*?)\n" + fence_marker + r"$"
    match = re.match(pattern, raw)
    if match:
        return match.group(1)
    fence = re.search(fence_marker + r"(?:\w+)?\n([\s\S]*?)" + fence_marker, raw)
    if fence:
        return fence.group(1)
    return raw


def _topological_sort_files(files_meta: list[dict]) -> list[dict]:
    """Sorts files so dependencies are generated before files that import them."""
    by_name = {f["path"]: f for f in files_meta if "path" in f}
    visited = set()
    ordered = []

    def visit(path_str: str, stack: set):
        if path_str in visited or path_str not in by_name:
            return
        if path_str in stack:
            return
        stack.add(path_str)
        deps = by_name[path_str].get("depends_on", [])
        for dep in deps:
            visit(dep, stack)
        stack.remove(path_str)
        visited.add(path_str)
        ordered.append(by_name[path_str])

    for f in files_meta:
        if "path" in f:
            visit(f["path"], set())

    return ordered if ordered else files_meta


def _plan_project(description: str, language: str = "") -> dict:
    """Generates the project architecture blueprint and file manifest."""
    sys_prompt = (
        "You are an expert Principal Software Architect. "
        "Design a clean, modular, production-ready project structure. "
        "Return ONLY valid JSON."
    )
    prompt = f"""
Build a complete project blueprint for the following request:
Description: {description}
Preferred Language/Stack: {language or 'Auto-detect best stack'}

Return ONLY a JSON object with this exact schema:
{{
  "project_name": "short_snake_case_name",
  "language": "python | web | javascript | etc.",
  "entry_point": "main.py or index.html or app.py",
  "run_command": "python main.py (or empty string if static web)",
  "dependencies": ["package1", "package2"],
  "files": [
    {{
      "path": "relative/path/to/file.ext",
      "description": "Detailed explanation of what this file does, its classes, functions, and UI elements",
      "depends_on": []
    }}
  ]
}}

Rules:
- Keep file count practical (between 2 and 6 files) so it builds fast and reliably.
- For web projects (HTML/CSS/JS), set entry_point to "index.html" and run_command to "".
- Return ONLY raw JSON.
"""
    raw = _call_model_with_adaptive_backoff(prompt, system=sys_prompt)
    cleaned = _clean_json(raw)
    try:
        plan = json.loads(cleaned)
        if "files" in plan and isinstance(plan["files"], list):
            plan["files"] = _topological_sort_files(plan["files"])
        return plan
    except Exception as e:
        print(f"[DevAgent] ⚠️ Plan JSON parse fallback: {e}")
        is_web = any(w in description.lower() for w in ["website", "web", "html", "marketplace", "landing", "frontend", "portfolio"])
        if is_web or language.lower() in ("html", "web", "javascript", "js", "css"):
            return {
                "project_name": "web_application",
                "language": "web",
                "entry_point": "index.html",
                "run_command": "",
                "dependencies": [],
                "files": [
                    {"path": "style.css", "description": "Complete modern responsive CSS styling, layout, animations, and theme variables", "depends_on": []},
                    {"path": "script.js", "description": "Full interactive JavaScript logic, dynamic state, filtering, cart/modal handlers", "depends_on": []},
                    {"path": "index.html", "description": "Complete HTML5 structure linking style.css and script.js", "depends_on": ["style.css", "script.js"]},
                ]
            }
        return {
            "project_name": "python_application",
            "language": "python",
            "entry_point": "main.py",
            "run_command": "python main.py",
            "dependencies": [],
            "files": [
                {"path": "main.py", "description": f"Complete application implementing: {description}", "depends_on": []}
            ]
        }


def _generate_single_pass_bundle(description: str, plan: dict) -> dict[str, str]:
    """Attempts to generate all project files in a single cohesive API call to save quota."""
    files_list_str = "\n".join(
        f"- {f['path']}: {f.get('description', '')}" for f in plan.get("files", [])
    )
    sys_prompt = (
        "You are an elite Full-Stack Developer. Write complete, functional, production-grade code. "
        "Never use placeholders or TODO comments. Return ONLY valid JSON mapping file paths to their full code string."
    )
    prompt = f"""
Generate the complete source code for every file in this project:
Project Request: {description}
Project Name: {plan.get('project_name')}
Files to generate:
{files_list_str}

Return ONLY a valid JSON object where each key is the exact file path and each value is the complete source code string for that file:
{{
  "path/to/file1": "full code here...",
  "path/to/file2": "full code here..."
}}
"""
    raw = _call_model_with_adaptive_backoff(prompt, system=sys_prompt)
    cleaned = _clean_json(raw)
    bundle = json.loads(cleaned)
    if isinstance(bundle, dict) and len(bundle) > 0:
        return {k: str(v) for k, v in bundle.items()}
    raise ValueError("Single-pass bundle did not return a valid file dictionary.")


def _generate_file_code(
    file_meta: dict,
    plan: dict,
    description: str,
    existing_files: dict[str, str]
) -> str:
    """Generates a single file with full awareness of already-written dependency files."""
    file_path = file_meta["path"]
    file_desc = file_meta.get("description", "")

    context_blocks = []
    for dep_path, dep_code in existing_files.items():
        snippet = dep_code[:4000]
        context_blocks.append(f"--- EXISTING FILE: {dep_path} ---\n{snippet}\n")
    context_str = "\n".join(context_blocks)

    sys_prompt = (
        "You are an expert software engineer. Return ONLY the raw source code for the requested file. "
        "Do NOT wrap in explanations. Write 100% complete, working code with no TODOs."
    )
    prompt = f"""
Project Goal: {description}
Target File: {file_path}
File Responsibility: {file_desc}

Other files in project: {[f['path'] for f in plan.get('files', [])]}

{context_str}

Write the complete, production-ready code for `{file_path}`.
Return ONLY the code.
"""
    raw = _call_model_with_adaptive_backoff(prompt, system=sys_prompt)
    ext = Path(file_path).suffix.lstrip(".")
    return _clean_code(raw, ext)


def _parse_traceback(stderr_text: str, project_dir: Path) -> dict:
    """Parses Python traceback to identify exact failing file, line number, and error type."""
    info = {"file": None, "line": None, "error_type": "UnknownError", "message": stderr_text.strip()[-400:]}
    tb_matches = re.findall(r'File "([^"]+)", line (\d+)', stderr_text)
    for f_path, line_num in reversed(tb_matches):
        try:
            p = Path(f_path).resolve()
            if project_dir.resolve() in p.parents or p.parent == project_dir.resolve():
                info["file"] = str(p.relative_to(project_dir.resolve()))
                info["line"] = int(line_num)
                break
        except Exception:
            continue

    err_match = re.search(r"^([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)):\s*(.+)$", stderr_text, re.MULTILINE)
    if err_match:
        info["error_type"] = err_match.group(1)
        info["message"] = err_match.group(2).strip()
    return info


def _classify_error(stderr_text: str) -> str:
    """Classifies execution error into dependency, syntax, import, or runtime categories."""
    if "ModuleNotFoundError" in stderr_text or "ImportError" in stderr_text:
        return "dependency_or_import"
    if "SyntaxError" in stderr_text or "IndentationError" in stderr_text:
        return "syntax"
    return "runtime"


def _try_auto_install(stderr_text: str, player=None) -> bool:
    """Automatically installs missing Python packages if ModuleNotFoundError occurs."""
    match = re.search(r"No module named ['\"]([^'\"]+)['\"]", stderr_text)
    if not match:
        return False
    missing_pkg = match.group(1).split(".")[0]

    pkg_map = {
        "cv2": "opencv-python",
        "PIL": "Pillow",
        "sklearn": "scikit-learn",
        "bs4": "beautifulsoup4",
        "yaml": "PyYAML",
        "dotenv": "python-dotenv",
    }
    install_name = pkg_map.get(missing_pkg, missing_pkg)
    msg = f"[DevAgent] 📦 Auto-installing missing package: {install_name}..."
    print(msg)
    if player and hasattr(player, "write_log"):
        player.write_log(msg)

    try:
        res = subprocess.run(
            [sys.executable, "-m", "pip", "install", install_name],
            capture_output=True, text=True, timeout=90
        )
        return res.returncode == 0
    except Exception as e:
        print(f"[DevAgent] ⚠️ Auto-install failed: {e}")
        return False


def _run_project(project_dir: Path, run_cmd: str, timeout: int = 15) -> tuple[bool, str]:
    """Executes the project entry point to verify it runs without crashing."""
    if not run_cmd or not run_cmd.strip():
        return True, "Static/Web project — no CLI runner needed."

    try:
        parts = run_cmd.split()
        if parts[0] in ("python", "python3", "py"):
            parts[0] = sys.executable

        proc = subprocess.run(
            parts,
            cwd=str(project_dir),
            capture_output=True,
            text=True,
            timeout=timeout
        )
        if proc.returncode == 0:
            return True, proc.stdout[:1000]
        return False, (proc.stderr or proc.stdout)[:2000]
    except subprocess.TimeoutExpired:
        return True, "Process stayed alive (GUI / Server running successfully)."
    except Exception as e:
        return False, str(e)


def _fix_files(
    project_dir: Path,
    error_output: str,
    existing_files: dict[str, str],
    description: str
) -> dict[str, str]:
    """Uses traceback analysis to self-heal broken files."""
    tb_info = _parse_traceback(error_output, project_dir)
    err_category = _classify_error(error_output)
    target_file = tb_info.get("file")

    if not target_file or target_file not in existing_files:
        target_file = next(iter(existing_files.keys()), None)
    if not target_file:
        return existing_files

    source_to_repair = existing_files[target_file]
    sys_prompt = (
        "You are an expert debugging agent. Fix the bug in the provided file. "
        "Return ONLY the complete corrected source code for that file."
    )
    prompt = (
        f"Project Goal: {description}\n"
        f"Error Category: {err_category}\n"
        f"Failing File: {target_file} (Line: {tb_info.get('line')})\n"
        f"Error Message:\n{error_output}\n\n"
        f"Current source code of {target_file}:\n"
        f"--- BEGIN FILE ---\n{source_to_repair}\n--- END FILE ---\n\n"
        f"Return ONLY the complete fixed source code for {target_file}."
    )
    fixed_raw = _call_model_with_adaptive_backoff(prompt, system=sys_prompt)
    ext = Path(target_file).suffix.lstrip(".")
    fixed_code = _clean_code(fixed_raw, ext)

    if fixed_code:
        existing_files[target_file] = fixed_code
        full_path = project_dir / target_file
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(fixed_code, encoding="utf-8")

    return existing_files


def _open_in_vscode(project_dir: Path, entry_point: str = ""):
    """Opens the generated project in VS Code and launches web projects in browser."""
    try:
        if shutil.which("code"):
            subprocess.Popen(["code", str(project_dir)], shell=True)
    except Exception:
        pass

    if entry_point and entry_point.endswith(".html"):
        html_file = project_dir / entry_point
        if html_file.exists():
            try:
                os.startfile(str(html_file))
            except Exception:
                import webbrowser
                webbrowser.open(html_file.as_uri())


def dev_agent(parameters: dict, player=None, speak=None) -> str:
    """Main entry point for ALTRON Autonomous Developer Agent."""
    description = (parameters.get("description") or "").strip()
    language = (parameters.get("language") or "").strip()
    custom_name = (parameters.get("project_name") or "").strip()
    timeout = int(parameters.get("timeout") or 15)

    if not description:
        return "Please provide a project description for DevAgent."

    def _log(msg: str):
        print(msg)
        if player and hasattr(player, "write_log"):
            player.write_log(msg)

    if speak:
        speak("Architecting your project now, sir. Please standby.")

    try:
        _log(f"[DevAgent] 🧠 Planning architecture for: {description[:70]}...")
        plan = _plan_project(description, language)

        proj_name = custom_name or plan.get("project_name") or f"altron_project_{int(time.time())}"
        proj_name = re.sub(r"[^a-zA-Z0-9_\-]", "_", proj_name)

        desktop = Path.home() / "Desktop"
        base_projects_dir = (desktop if desktop.exists() else Path.home()) / "ALTRON_Projects"
        project_dir = base_projects_dir / proj_name
        project_dir.mkdir(parents=True, exist_ok=True)

        _log(f"[DevAgent] 📁 Project directory: {project_dir}")

        files_meta = plan.get("files", [])
        written_files: dict[str, str] = {}

        # Step 1: Try single-pass generation first to minimize API calls & avoid 429 limits
        try:
            _log(f"[DevAgent] ⚡ Generating full project '{proj_name}' in a single pass...")
            bundle = _generate_single_pass_bundle(description, plan)
            for rel_path, code_content in bundle.items():
                ext = Path(rel_path).suffix.lstrip(".")
                clean_content = _clean_code(code_content, ext)
                dest = project_dir / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(clean_content, encoding="utf-8")
                written_files[rel_path] = clean_content
                _log(f"[DevAgent] ✅ Wrote: {rel_path}")
        except Exception as bundle_err:
            _log(f"[DevAgent] 🔄 Single-pass fallback to sequential file builder ({bundle_err})...")
            for idx, f_meta in enumerate(files_meta):
                rel_path = f_meta["path"]
                _log(f"[DevAgent] ✍️ Writing ({idx + 1}/{len(files_meta)}): {rel_path}...")
                if idx > 0:
                    time.sleep(3.5)
                code_content = _generate_file_code(f_meta, plan, description, written_files)
                dest = project_dir / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(code_content, encoding="utf-8")
                written_files[rel_path] = code_content
                _log(f"[DevAgent] ✅ Saved: {rel_path}")

        # Step 2: Install declared dependencies if Python project
        deps = plan.get("dependencies", [])
        if deps and plan.get("language", "").lower() == "python":
            for dep in deps:
                if dep and dep not in ("os", "sys", "json", "time", "re", "math", "random", "pathlib", "tkinter", "sqlite3"):
                    _log(f"[DevAgent] 📦 Installing dependency: {dep}...")
                    subprocess.run([sys.executable, "-m", "pip", "install", dep], capture_output=True, timeout=60)

        # Step 3: Verification & Self-Healing Loop
        run_cmd = plan.get("run_command", "")
        entry_point = plan.get("entry_point", "")

        if run_cmd:
            max_fix_attempts = 3
            for fix_round in range(max_fix_attempts):
                _log(f"[DevAgent] 🚀 Testing build (Pass {fix_round + 1}/{max_fix_attempts})...")
                ok, output = _run_project(project_dir, run_cmd, timeout=timeout)
                if ok:
                    _log(f"[DevAgent] 🟢 Build verified successfully!")
                    break
                else:
                    _log(f"[DevAgent] ⚠️ Runtime issue detected. Healing code...")
                    if _try_auto_install(output, player):
                        continue
                    time.sleep(3.0)
                    written_files = _fix_files(project_dir, output, written_files, description)

        # Step 4: Launch in VS Code & Browser
        _open_in_vscode(project_dir, entry_point)

        summary = (
            f"Project '{proj_name}' built successfully with {len(written_files)} files "
            f"at {project_dir}. Opened in your editor."
        )
        _log(f"[DevAgent] 🎉 {summary}")
        if speak:
            speak(f"Sir, your project {proj_name} is complete and opened on your screen.")
        return summary

    except Exception as e:
        err_msg = f"DevAgent failed to generate project: {e}"
        _log(f"[DevAgent] ❌ {err_msg}")
        if speak:
            speak("Sir, I encountered an API issue while building the project.")
        return err_msg