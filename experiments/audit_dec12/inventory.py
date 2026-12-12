"""Run with paths of clean worktrees. Only tracked Python files are examined."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def inventory(root):
    def command(*args):
        return subprocess.check_output(args,cwd=root,text=True)
    paths = command('git','ls-files','*.py').splitlines()
    files = {}
    for path in paths:
        source = (root/path).read_bytes()
        tree = ast.parse(source,filename=path)
        compile(tree,path,'exec')
        files[path] = dict(sha256=hashlib.sha256(source).hexdigest(),lines=len(source.splitlines()),
                           functions=sum(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) for n in ast.walk(tree)))
    lint = subprocess.run(['ruff','check','--no-cache','--select','F,B,PLE,DTZ','--output-format','json',*paths],
                          cwd=root,capture_output=True,text=True)
    if lint.returncode not in (0,1):
        raise RuntimeError(lint.stderr)
    warnings = [[str(Path(d['filename']).relative_to(root)),d['location']['row'],d['code']]
                for d in json.loads(lint.stdout)]
    return dict(files=files,findings=warnings)


if __name__=='__main__':
    print(json.dumps({name:inventory(Path(root).resolve()) for name,root in
                      (arg.split('=',1) for arg in sys.argv[1:])},indent=2))
