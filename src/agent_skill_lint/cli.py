"""Static, read-only skill checks. No scripts or skill instructions are executed."""
from __future__ import annotations
import argparse
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

import yaml

MAX_BYTES = 256 * 1024
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
REFERENCE = re.compile(r"^ {0,3}\[[^\]\n]+\]:[ \t]*(?:<([^>\n]+)>|([^\s<>]+))")
LINK = re.compile(r"!?(?:\[[^\]\n]*\])\(\s*(?:<([^>\n]+)>|([^\s)]+))[^)\n]*\)")
KNOWN = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}

@dataclass(frozen=True)
class Finding:
    path: str
    level: str
    code: str
    message: str
    line: int = 1

class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently keeping the last."""
def unique_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise yaml.constructor.ConstructorError(None,None,"expected string mapping keys",key_node.start_mark)
        if key in result:
            raise yaml.constructor.ConstructorError(None,None,"duplicate mapping key",key_node.start_mark)
        result[key] = loader.construct_object(value_node, deep=deep)
    return result
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)

def lint_file(file: Path) -> tuple[list[Finding], str | None]:
    out = []
    def add(level, code, msg, line=1):
        out.append(Finding(str(file), level, code, msg, line))
    if file.is_symlink():
        add("error","symlink","The skill file must not be a symbolic link.")
        return out,None
    try:
        with file.open("rb") as stream:
            data=stream.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:
            add("error","size","SKILL.md exceeds the 256 KiB inspection limit.");return out,None
        lines=data.decode("utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        add("error","read","Could not read SKILL.md as UTF-8.");return out,None
    if not lines or lines[0].strip()!="---":
        add("error","frontmatter","The file must start with a YAML frontmatter delimiter.");return out,None
    end=next((i for i,line in enumerate(lines[1:],1) if line.strip()=="---"),None)
    if end is None:
        add("error","frontmatter","Opening YAML delimiter has no closing delimiter.");return out,None
    try:
        meta=yaml.load("\n".join(lines[1:end]),Loader=UniqueLoader)
    except (yaml.YAMLError, RecursionError) as exc:
        mark=getattr(exc,"problem_mark",None)
        add("error","yaml","Invalid YAML or duplicate key.",(mark.line+2) if mark else 2)
        return out,None
    if not isinstance(meta,dict):
        add("error","mapping","Frontmatter must be a mapping.");return out,None
    name=meta.get("name")
    if not isinstance(name,str) or not (1 <=len(name)<=64 and NAME.fullmatch(name)):
        add("error","name","Name must be 1–64 lowercase ASCII letters, digits, or single hyphens.")
        name=None
    elif name!=file.parent.name:
        add("error","directory","Name does not match the enclosing skill directory.")
    description=meta.get("description")
    if not isinstance(description,str) or not description.strip() or len(description)>1024:
        add("error","description","Description must be a nonempty string of at most 1024 characters.")
    for key,limit in (("compatibility",500),("license",None),("allowed-tools",None)):
        if key in meta and (not isinstance(meta[key],str) or not meta[key].strip() or (limit is not None and len(meta[key])>limit)):
            add("error","field-type",f"{key} must be a nonempty string" + (f" of at most {limit} characters." if limit else "."))
    if "metadata" in meta and (not isinstance(meta["metadata"],dict) or any(not isinstance(v,str) for v in meta["metadata"].values())):
        add("error","metadata","Metadata must map strings to strings.")
    for key in sorted(set(meta)-KNOWN):
        add("warning","unknown-key",f"Unrecognized field: {key}")
    body=lines[end+1:]
    if not any(line.strip() for line in body):
        add("warning","empty-body","No skill instructions after frontmatter.",end+2)
    if len(lines)>500:
        add("warning","long-skill","Consider moving extra detail to references; file exceeds 500 lines.")
    fenced=None
    for lineno,line in enumerate(body,end+2):
        marker=re.match(r"^\s*(```+|~~~+)",line)
        if marker:
            token=marker.group(1)
            if fenced is None: fenced=token
            elif token.startswith(fenced): fenced=None
            continue
        if fenced: continue
        definition = REFERENCE.match(line)
        for match in ([definition] if definition else LINK.finditer(line)):
            target=match.group(1) or match.group(2)
            try: url=urlsplit(target)
            except ValueError: continue
            if url.scheme or url.netloc or not url.path: continue
            rel=Path(unquote(url.path))
            if rel.is_absolute():
                add("warning","absolute-link","Prefer portable skill-relative links.",lineno);continue
            try:
                resolved=(file.parent/rel).resolve()
                if not resolved.is_relative_to(file.parent.resolve()):
                    add("warning","external-path","Relative link leaves the skill directory.",lineno)
                elif not resolved.exists():
                    add("warning","broken-link","Relative link target was not found.",lineno)
            except (OSError,ValueError,RuntimeError):
                add("warning","invalid-link","Could not resolve relative link.",lineno)
    return out,name

def lint_path(root: Path) -> tuple[list[Finding],int]:
    if root.is_file():
        files=[root] if root.name=="SKILL.md" else []
    else:
        files=sorted(p for p in root.rglob("SKILL.md") if not any(part in {".git","node_modules",".venv"} for part in p.relative_to(root).parts))
    findings=[];names={}
    for file in files:
        out,name=lint_file(file);findings.extend(out)
        if name:
            if name in names: findings.append(Finding(str(file),"error","duplicate-name","Multiple skills declare the same name."))
            names[name]=file
    if not files: findings.append(Finding(str(root),"error","no-skills","No SKILL.md files found."))
    return findings,len(files)

def main(argv=None):
    parser=argparse.ArgumentParser(description="Validate Agent Skills locally without executing them.")
    parser.add_argument("path",nargs="?",default=".")
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--strict",action="store_true",help="Fail on warnings as well as errors.")
    args=parser.parse_args(argv)
    findings,count=lint_path(Path(args.path))
    errors=sum(f.level=="error" for f in findings); warnings=len(findings)-errors
    if args.json:
        print(json.dumps({"skills":count,"errors":errors,"warnings":warnings,"findings":[asdict(f) for f in findings]},indent=2))
    else:
        for f in findings: print(f"{f.path}:{f.line}: {f.level} [{f.code}] {f.message}")
        print(f"{count} skill(s), {errors} error(s), {warnings} warning(s)")
    return int(bool(errors or (warnings and args.strict)))
