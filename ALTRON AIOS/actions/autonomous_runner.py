import subprocess
import json
from pathlib import Path
from google import genai

def _get_api_key() -> str:
    config_path = Path(__file__).resolve().parent.parent / "config" / "api_keys.json"
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]

def run_autonomous_task(task_description: str, target_file: str = "generated_script.py", max_retries: int = 3):
    client = genai.Client(api_key=_get_api_key())
    
    print(f"\n[Autonomous Agent] Starting Task: {task_description}")
    
    prompt = (
        f"You are an expert Python developer. Write a complete, functional Python script to accomplish this task: "
        f"'{task_description}'.\n"
        f"Return ONLY raw, executable Python code inside a standard markdown code block. No extra text."
    )
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    code_content = response.text.strip()
    
    if "```python" in code_content:
        code_content = code_content.split("```python")[1].split("```")[0].strip()
    elif "```" in code_content:
        code_content = code_content.split("```")[1].split("```")[0].strip()
        
    script_path = Path(target_file)
    script_path.write_text(code_content, encoding="utf-8")
    print(f"[Autonomous Agent] Initial code written to {script_path.name}. Executing...")

    for attempt in range(1, max_retries + 1):
        result = subprocess.run(
            ["python", str(script_path)],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print(f"[Autonomous Agent] Success! Script ran cleanly on attempt {attempt}.")
            if result.stdout:
                print(f"Output:\n{result.stdout}")
            return True
        else:
            print(f"[Autonomous Agent] Error detected on attempt {attempt} (Exit code {result.returncode}).")
            error_output = result.stderr or result.stdout
            print(f"Traceback:\n{error_output[:500]}...")
            
            if attempt == max_retries:
                print("[Autonomous Agent] Max retries reached. Could not fix code automatically.")
                return False
                
            print("[Autonomous Agent] Sending error back to model for self-correction...")
            fix_prompt = (
                f"The following Python script failed with an error. Fix the code so it runs successfully.\n\n"
                f"--- BROKEN CODE ---\n{code_content}\n\n"
                f"--- ERROR TRACEBACK ---\n{error_output}\n\n"
                f"Return ONLY the corrected, complete Python code in a markdown block."
            )
            
            fix_response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=fix_prompt,
            )
            code_content = fix_response.text.strip()
            
            if "```python" in code_content:
                code_content = code_content.split("```python")[1].split("```")[0].strip()
            elif "```" in code_content:
                code_content = code_content.split("```")[1].split("```")[0].strip()
                
            script_path.write_text(code_content, encoding="utf-8")
            print(f"[Autonomous Agent] Patched code saved. Re-running...")

    return False