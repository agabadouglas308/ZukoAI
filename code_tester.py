import base64
import re
import logging
from groq import Groq
from config import GROQ_API_KEY
from sandbox_manager import run_in_sandbox

logger = logging.getLogger(__name__)
groq_client = Groq(api_key=GROQ_API_KEY)


def _strip_fences(s: str) -> str:
    if not s:
        return ""
    s = s.strip()
    if s.startswith("```"):
        first_newline = s.find("\n")
        if first_newline != -1:
            s = s[first_newline + 1:]
        if s.rstrip().endswith("```"):
            s = s.rstrip()[:-3]
    return s.strip()


def _looks_like_code(text: str) -> bool:
    if not text or not text.strip():
        return False
    patterns = [
        r"^\s*def\s+\w+",
        r"^\s*class\s+\w+",
        r"^\s*import\s+",
        r"^\s*from\s+\w+\s+import",
        r"^\s*\w+\s*=",
        r"^\s*print\s*\(",
        r"^\s*return\s+",
        r"^\s*if\s+",
    ]
    for line in text.strip().splitlines():
        for p in patterns:
            if re.match(p, line):
                return True
    return False


def _extract_defs(code: str) -> list:
    """Return list of top-level function and class names."""
    names = []
    for line in code.splitlines():
        m = re.match(r"^\s*def\s+(\w+)\s*\(", line)
        if m:
            names.append(("def", m.group(1)))
            continue
        m = re.match(r"^\s*class\s+(\w+)\b", line)
        if m:
            names.append(("class", m.group(1)))
    return names


def generate_tests(code: str, prompt: str, language: str = "Python", failure_hint: str = "") -> str:
    """
    Produce ONLY the test class body. No imports. The solution code will be
    prepended by the runner, so every function in the solution is in scope.
    """
    if not code or not code.strip():
        return ""
    if language.lower() != "python":
        return ""

    defs = _extract_defs(code)
    if not defs:
        return ""

    def_lines = "\n".join([f"{kind} {name}" for kind, name in defs])

    hint_block = ""
    if failure_hint:
        hint_block = (
            f"\nYour previous tests failed. Here is the failure output. "
            f"Do NOT make the same mistake:\n```\n{failure_hint[:1200]}\n```\n"
        )

    sys = (
        "You write Python unit tests as a SINGLE class. "
        "You NEVER write import statements. "
        "The code under test will already be defined in the same file above your test class. "
        "You just call the function names directly."
    )

    user = f"""Write unit tests for the Python code below.

The code under test defines these top-level names:
{def_lines}

Your tests must call these names directly. Do NOT write any import statement. Do NOT redefine the functions.

The code under test is:

Original intent: {prompt}
{hint_block}
Rules:
- Output ONLY a class called TestGenerated that subclasses unittest.TestCase.
- Do NOT include any import line. unittest is already imported by the runner.
- Do NOT include an `if __name__ == "__main__"` block.
- Write 3 to 5 test methods.
- Call the function names listed above exactly as written.
- Cover a happy path, an edge case, and an error case where applicable.
- Only output the class. No markdown fences. No explanations."""

    try:
        r = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=1000,
            messages=[
                {"role": "system", "content": sys},
                {"role": "user", "content": user},
            ],
        )
        raw = _strip_fences(r.choices[0].message.content)
        # Aggressively strip any import lines the LLM added anyway
        cleaned_lines = []
        for line in raw.splitlines():
            stripped = line.strip()
            if stripped.startswith("import ") or stripped.startswith("from "):
                continue
            if stripped.startswith("if __name__"):
                continue
            if stripped.startswith('unittest.main('):
                continue
            cleaned_lines.append(line)
        cleaned = "\n".join(cleaned_lines).strip()
        return cleaned
    except Exception as e:
        logger.error(f"generate_tests failed: {e}")
        return ""


def _build_combined_file(code: str, tests: str) -> str:
    """Prepend solution code, then unittest import, then the test class."""
    header = "# --- solution ---\n" + code.strip() + "\n\n# --- tests ---\nimport unittest\n\n"
    return header + tests.strip() + "\n\nif __name__ == '__main__':\n    unittest.main(verbosity=2)\n"


def run_tests_in_sandbox(code: str, tests: str, timeout: int = 60):
    combined = _build_combined_file(code, tests)
    combined_b64 = base64.b64encode(combined.encode()).decode()

    shell = (
        "mkdir -p /work && "
        f"echo \"{combined_b64}\" | base64 -d > /work/test_combined.py && "
        "cd /work && python test_combined.py"
    )

    result = run_in_sandbox(shell, timeout=timeout)
    passed = result.get("exit_code") == 0
    return {
        "passed": passed,
        "output": result.get("output", ""),
        "exit_code": result.get("exit_code", -1),
    }


def fix_code(code: str, tests: str, failure_output: str, prompt: str):
    """Return (new_code, test_issue_flag)."""
    user = f"""Your Python code failed its tests.

Code:

Tests (which call into the code in the same file):

Test failure output:

Decide:
- If the CODE is buggy, output ONLY the corrected code. No fences, no explanations.
- If the TESTS are wrong, output exactly this on the first line and nothing else:
  # TEST_ISSUE: <one sentence reason>"""

    try:
        r = groq_client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=1200,
            messages=[{"role": "user", "content": user}],
        )
        fixed = _strip_fences(r.choices[0].message.content)

        if fixed.startswith("# TEST_ISSUE"):
            logger.info(f"fix_code: AI flagged test issue: {fixed[:120]}")
            return code, True

        if not _looks_like_code(fixed):
            logger.warning(f"fix_code: output not usable as code, keeping original.")
            return code, False

        return fixed, False
    except Exception as e:
        logger.error(f"fix_code failed: {e}")
        return code, False


def generate_verified_code(prompt: str, language: str = "Python", max_attempts: int = 3):
    from code_generator import generate_code

    logger.info(f"generate_verified_code start: prompt='{prompt[:60]}' language={language}")

    original_code = generate_code(prompt, language)
    if not original_code or not original_code.strip():
        return {"status": "error", "message": "Initial code generation failed.",
                "code": "", "language": language, "verified": False,
                "tests": "", "test_output": "", "attempts": 0}

    if language.lower() != "python":
        return {"status": "ok", "code": original_code, "language": language,
                "verified": False, "tests": "", "test_output": "", "attempts": 0,
                "message": "Auto test generation is currently supported only for Python."}

    code = original_code
    last_tests = ""
    last_output = ""
    failure_hint = ""

    for attempt in range(1, max_attempts + 1):
        tests = generate_tests(code, prompt, language, failure_hint=failure_hint)
        last_tests = tests

        if not tests:
            return {"status": "ok", "code": code, "language": language,
                    "verified": False, "tests": "", "test_output": "",
                    "attempts": attempt,
                    "message": "Could not generate tests. Original code returned."}

        run_result = run_tests_in_sandbox(code, tests)
        last_output = run_result["output"]
        logger.info(f"test attempt {attempt}: passed={run_result['passed']} exit={run_result['exit_code']}")

        if run_result["passed"]:
            try:
                import reflection_engine
                reflection_engine.reflect_async(
                    feature="test_generator_v2",
                    input_text=f"prompt: {prompt[:500]}",
                    output_text=f"PASS on attempt {attempt}. Tests written:\n{tests[:1200]}",
                )
            except Exception:
                pass
            return {"status": "ok", "code": code, "language": language,
                    "verified": True, "tests": tests, "test_output": last_output,
                    "attempts": attempt,
                    "message": f"Verified after {attempt} attempt(s)."}

        if attempt < max_attempts:
            new_code, test_issue = fix_code(code, tests, last_output, prompt)
            if test_issue:
                failure_hint = last_output
                logger.info(f"attempt {attempt}: test issue detected, regenerating tests.")
            else:
                if new_code != code:
                    code = new_code
                    failure_hint = ""
                    logger.info(f"attempt {attempt}: code updated.")
                else:
                    failure_hint = last_output
                    logger.info(f"attempt {attempt}: no code change, regenerating tests.")

    try:
        import reflection_engine
        reflection_engine.reflect_async(
            feature="test_generator_v2",
            input_text=f"prompt: {prompt[:500]}",
            output_text=f"FAILED after {max_attempts} attempts.\nlast output:\n{last_output[:800]}",
        )
    except Exception:
        pass

    return {"status": "ok", "code": code, "language": language,
            "verified": False, "tests": last_tests, "test_output": last_output,
            "attempts": max_attempts,
            "message": f"Could not pass tests after {max_attempts} attempts. Latest version returned."}
