"""Runs INSIDE the locked container. Reads one job per line, tests each program in its own process.

A job:    {"key", "gifts", "setup", "program", "entry", "checks": [[kind, code], ...], "luck"}
A result: {"key", "loads", "error", "marks", "why"}   marks has one letter per check:
          P = passed, W = wrong answer, C = crashed, S = too slow, M = out of memory or too deep, - = not reached
"""
import json
import os
import resource
import signal
import subprocess
import sys
import types
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

SECONDS_PER_CHECK = 3      # processor time, so a busy laptop does not make a good program "too slow"
WAIT_PER_CHECK = 12        # clock time, for a program that only sleeps
SECONDS_PER_PROGRAM = 90   # clock time for all checks together
MEMORY = 2 * 1024**3


class TooSlow(BaseException):  # BaseException, so a bare "except Exception" in the program cannot swallow it
    pass


def ring(*_):
    raise TooSlow()


def timed(code, names, seconds):
    signal.setitimer(signal.ITIMER_PROF, seconds)
    signal.setitimer(signal.ITIMER_REAL, max(WAIT_PER_CHECK, seconds))
    try:
        exec(code, names)
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.setitimer(signal.ITIMER_REAL, 0)


def load_program(job, main_name):
    """The program lives in its own module, so nothing it defines can touch the names that the tests use."""
    home = types.ModuleType("program")
    sys.modules["program"] = home  # dataclasses look up a program by its module name
    timed(job["gifts"], home.__dict__, SECONDS_PER_CHECK * 3)
    home.__dict__.pop(main_name, None)  # so that a missing function counts as missing
    timed(job["program"], home.__dict__, SECONDS_PER_CHECK)
    return home.__dict__


def honest(function):
    """Refuse an answer that brings its own idea of "equal": such an object would pass every test."""
    def call(*a, **k):
        answer = function(*a, **k)
        for x in [answer, *(answer if isinstance(answer, (list, tuple)) else [])]:
            if type(x).__module__ == "program" and "__eq__" in vars(type(x)):
                raise AssertionError("the answer decides itself what it equals")
        return answer
    return call


def test_one(job, out):
    """Load the program, then run its checks one by one. Writes a line after every step."""
    say = lambda **what: (out.write(json.dumps(what) + "\n"), out.flush())
    entry, main_name = job["entry"], job["entry"].split("(")[0]
    tests = {"__name__": "tests", "deepcopy": deepcopy}
    timed(job["gifts"] + "\n" + job["setup"], tests, SECONDS_PER_CHECK * 3)
    try:
        names = load_program(job, main_name)
        if main_name not in names:
            return say(loads=False, error=f"no {main_name} in the program")
    except BaseException as e:
        return say(loads=False, error=f"{type(e).__name__}: {e}"[:200])
    say(loads=True)
    # The tests get only the finished function. "Solution().method" is evaluated again for every check,
    # so nothing leaks from one test to the next.
    tests["candidate"] = honest(lambda *a, **k: eval(entry, names)(*a, **k))
    if entry == main_name:
        tests[main_name] = tests["candidate"]
    slow = 0
    for kind, code in job["checks"]:
        mark, why = "P", ""
        try:
            timed(code, tests, SECONDS_PER_CHECK)
        except AssertionError:
            mark = "W"
        except TooSlow:
            mark, slow = "S", slow + 1
        except (MemoryError, RecursionError) as e:
            mark, why = "M", type(e).__name__
        except BaseException as e:
            mark, why = "C", type(e).__name__
        say(mark=mark, why=why)
        if (kind == "visible" and mark != "P") or slow == 3:
            break  # the verdict is known: do not waste minutes on the other tests
    say(done=True)


def run_job(line):
    """Start a fresh Python for one program and collect what it managed to say."""
    job = json.loads(line)
    # "luck" fixes the order of sets of words, which Python otherwise shuffles in every new process
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONHASHSEED": str(job.get("luck", 0)), "OPENBLAS_NUM_THREADS": "1"}
    p = subprocess.Popen([sys.executable, "-s", "-P", __file__, "--one"], text=True, env=env, start_new_session=True,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    cut = False
    try:
        said, _ = p.communicate(line, timeout=SECONDS_PER_PROGRAM)
    except subprocess.TimeoutExpired:
        cut = True
    try:
        os.killpg(p.pid, signal.SIGKILL)  # also stops anything the program itself started
    except ProcessLookupError:
        pass
    if cut:
        said, _ = p.communicate()
    result = {"key": job["key"], "loads": False, "error": "died", "marks": "", "why": []}
    for row in said.splitlines():
        try:
            what = json.loads(row)
        except ValueError:
            continue
        if "mark" in what:
            result["marks"] += what["mark"]
            result["why"] += [what["why"]] if what["why"] else []
        elif "done" in what:
            result["marks"] += "-" * (len(job["checks"]) - len(result["marks"]))  # - = not needed any more
        elif "loads" in what:
            result.update(loads=what["loads"], error=what.get("error", ""))
    missing = len(job["checks"]) - len(result["marks"]) if result["loads"] else 0
    if missing > 0:  # the process was stopped or killed: that is a limit, not a wrong answer
        result["marks"] += ("S" if cut else "M" if p.returncode < 0 else "C") + "-" * (missing - 1)
        result["why"].append("time" if cut else f"process ended with code {p.returncode}")
    return json.dumps(result)


if __name__ == "__main__":
    if "--one" in sys.argv:
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
        signal.signal(signal.SIGALRM, ring)
        signal.signal(signal.SIGPROF, ring)
        real_out, sys.stdout = sys.stdout, open("/dev/null", "w")  # the program's own prints go nowhere
        test_one(json.loads(sys.stdin.read()), real_out)
    else:
        with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
            for result in pool.map(run_job, sys.stdin):
                print(result, flush=True)
