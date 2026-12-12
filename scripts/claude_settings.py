#!/usr/bin/env python3
"""claude_settings - write one Claude Code setting into a settings.json and leave the rest of the file alone (1.9.3).

  claude_settings.py <settings.json> env NAME VALUE [--force]    cfg["env"][NAME] = VALUE          (a string)
  claude_settings.py <settings.json> key NAME JSON  [--force]    cfg[NAME]        = json.loads(JSON) (false, 42, "text")

A key that is already present is left as it is and reported, unless --force is given: setup.sh writes the two
settings it recommends this way, so a value you chose yourself stays yours. The file is created as {} when it is
missing; every other key keeps its place (indent 2, keys in their order, a final newline). One line is printed:

  written NAME=VALUE in <file>            the key was absent (or --force) and is now set
  kept NAME=<current> in <file>           present with another value, left alone
  unchanged NAME=VALUE in <file>          present with the same value

Exit 0 on each of those; 2 on a usage error; 1 when the file exists and is not JSON (nothing is written then).
Standard library only. setup.sh calls it with the venv's python, but any python3 will do."""
import json
import sys


def main(argv):
    force = "--force" in argv
    argv = [a for a in argv if a != "--force"]
    if len(argv) != 4 or argv[1] not in ("env", "key"):
        sys.stderr.write(__doc__.split("\n\n")[1] + "\n")
        return 2
    path, mode, name, raw = argv
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        cfg = json.loads(text) if text.strip() else {}
    except FileNotFoundError:
        cfg = {}
    except Exception as e:
        sys.stderr.write("%s is not JSON (%s) - nothing written\n" % (path, e))
        return 1
    if not isinstance(cfg, dict):
        sys.stderr.write("%s does not hold a JSON object - nothing written\n" % path)
        return 1
    if mode == "env":
        value = raw
        holder = cfg.setdefault("env", {})
        if not isinstance(holder, dict):
            sys.stderr.write("%s: \"env\" is not an object - nothing written\n" % path)
            return 1
        label = "env %s" % name
    else:
        try:
            value = json.loads(raw)
        except Exception:
            value = raw
        holder = cfg
        label = name
    shown = json.dumps(value) if mode == "key" else value
    if name in holder:
        if holder[name] == value:
            print("unchanged %s=%s in %s" % (label, shown, path))
            return 0
        if not force:
            cur = holder[name]
            print("kept %s=%s in %s (already set; --force overrides)" % (label, json.dumps(cur) if mode == "key" else cur, path))
            return 0
    holder[name] = value
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    print("written %s=%s in %s" % (label, shown, path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
