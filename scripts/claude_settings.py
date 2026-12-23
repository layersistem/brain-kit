#!/usr/bin/env python3
"""claude_settings - write one Claude Code setting into a settings.json and leave the rest of the file alone (1.9.3).

  claude_settings.py <settings.json> env NAME VALUE [--force]    cfg["env"][NAME] = VALUE          (a string)
  claude_settings.py <settings.json> key NAME JSON  [--force]    cfg[NAME]        = json.loads(JSON) (false, 42, "text")
  claude_settings.py <settings.json> path A.B.C JSON [--force]   cfg["A"]["B"]["C"] = json.loads(JSON); the objects on
                                                                 the way are created when absent and never replaced (1.9.5,
                                                                 permissions.defaultMode)

A key that is already present is left as it is and reported, unless --force is given: setup.sh writes the settings it
recommends this way, so a value you chose yourself stays yours. The file is created as {} when it is missing; every
other key keeps its place (indent 2, keys in their order, a final newline). One line is printed:

  written NAME=VALUE in <file>            the key was absent (or --force) and is now set
  kept NAME=<current> in <file>           present with another value, left alone
  unchanged NAME=VALUE in <file>          present with the same value

Exit 0 on each of those; 2 on a usage error; 1 when the file exists and is not JSON, or an object on the path is not
an object (nothing is written then). Standard library only. setup.sh calls it with the venv's python, but any python3
will do."""
import json
import sys


def main(argv):
    force = "--force" in argv
    argv = [a for a in argv if a != "--force"]
    if len(argv) != 4 or argv[1] not in ("env", "key", "path"):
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
        leaf = name
    elif mode == "path":
        try:
            value = json.loads(raw)
        except Exception:
            value = raw
        parts = [p for p in name.split(".") if p]
        if len(parts) < 2:
            sys.stderr.write("path takes at least two names joined with a dot (got '%s')\n" % name)
            return 2
        holder = cfg
        for p in parts[:-1]:
            holder = holder.setdefault(p, {})
            if not isinstance(holder, dict):
                sys.stderr.write("%s: \"%s\" is not an object - nothing written\n" % (path, p))
                return 1
        label = name
        leaf = parts[-1]
    else:
        try:
            value = json.loads(raw)
        except Exception:
            value = raw
        holder = cfg
        label = name
        leaf = name
    shown = value if mode == "env" else json.dumps(value)
    if leaf in holder:
        if holder[leaf] == value:
            print("unchanged %s=%s in %s" % (label, shown, path))
            return 0
        if not force:
            cur = holder[leaf]
            print("kept %s=%s in %s (already set; --force overrides)" % (label, cur if mode == "env" else json.dumps(cur), path))
            return 0
    holder[leaf] = value
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    print("written %s=%s in %s" % (label, shown, path))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
