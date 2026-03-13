import os
import subprocess

SKILL_DIR = r"C:/Users/MSI/.claude/skills/notebooklm"
_ERROR_SENTINELS = ("Could not find query input", "Access Request")


class NotebookLMError(Exception):
    pass


def ask(question: str, notebook_id: str) -> str:
    """
    Shell-call the notebooklm skill and return the answer text.
    Raises NotebookLMError if the call fails or returns an error sentinel.
    """
    env = {**os.environ, "PYTHONUTF8": "1"}
    proc = subprocess.run(
        ["python", "scripts/run.py", "ask_question.py",
         "--question", question,
         "--notebook-id", notebook_id],
        cwd=SKILL_DIR,
        capture_output=True,
        text=True,
        env=env,
        timeout=90,
    )
    if proc.returncode != 0:
        raise NotebookLMError(proc.stdout or proc.stderr)
    for sentinel in _ERROR_SENTINELS:
        if sentinel in proc.stdout:
            raise NotebookLMError(proc.stdout)
    return proc.stdout
