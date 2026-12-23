# names.py: reads a names file (what the words of a text point to) and turns the vars a blueprint reads into values.
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
import common  # noqa: E402

KINDS = ({"source"}, {"base", "model"}, {"folder"}, {"copy"})


def slug(word):
    """"today's READMEs" -> "today_s_readmes"."""
    return re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")


def load(*, path):
    """-> {var name: (word, spec)} from the names file at path."""
    try:
        data = common.read_json(path=path)["names"]
        items = data.items()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        raise common.BadUse(f"names file {path} cannot be read: {type(e).__name__}: {e}")
    out = {}
    for word, spec in items:
        name = slug(word)
        if not name or name in out:
            raise common.BadUse(f"names file {path}: {word!r} gives no name of its own")
        if not isinstance(spec, dict) or set(spec) not in KINDS:
            raise common.BadUse(f"names file {path}: {word!r} must have source, base+model, folder or copy")
        out[name] = (word, spec)
    return out


def check_known(*, names, wanted):
    missing = sorted(set(wanted) - set(names))
    if missing:
        raise common.Refused(f"missing from the names file: {', '.join(missing)}")


def values(*, names, wanted, work, env, fake, make_src):
    """-> ({var: value}, {target path of a model source: model}). Makes the folders the values point to.
    make_src(name, base, llm) writes a source folder once and returns its path."""
    check_known(names=names, wanted=wanted)
    out, models = {}, {}
    for name in sorted(wanted):
        _, spec = names[name]
        if "source" in spec:
            out[name] = spec["source"].replace("$AOS_HOME", env.home)
        elif "base" in spec:
            model = "fake" if fake else spec["model"]
            line = f"{env.home}/bin/aos req {env.llm} llm call --model {model}"
            out[name] = make_src(name=f"{name}-{model}", base=spec["base"].replace("$AOS_HOME", env.home), llm=line)
            models[out[name]] = model
        elif "folder" in spec and os.path.isabs(spec["folder"]):      # the caller's own folder, used as it is
            out[name] = os.path.normpath(spec["folder"])
            if not os.path.isdir(out[name]):
                raise common.Refused(f"missing folder: {out[name]}")
        elif "folder" in spec:
            out[name] = _inside(work=work, path=spec["folder"])
            os.makedirs(out[name], exist_ok=True)
        else:
            out[name] = _copy(files=spec["copy"], folder=_inside(work=work, path=name))
    return out, models


def describe(*, spec, home):
    """What a word is, for the translator."""
    if "folder" in spec:
        return "a folder"
    if "copy" in spec:
        return "a folder with the files " + ", ".join(os.path.basename(os.path.dirname(f)) + ".md" for f in spec["copy"])
    folder = spec.get("source", spec.get("base")).replace("$AOS_HOME", home)
    if not os.path.isdir(os.path.join(folder, "agent")):
        meta = os.path.join(folder, "meta.json")
        kernel = os.path.isfile(meta) and "kernel" in common.read_text(path=meta)
        return "a kernel source folder" if kernel else "a source folder"
    system = os.path.join(folder, "agent", "system.md")
    first = common.read_text(path=system).strip().splitlines()[:1] if os.path.isfile(system) else []
    if not first:
        llm = os.path.join(folder, "agent", "llm")
        no_model = os.path.isfile(llm) and "human-llm" in common.read_text(path=llm)
        first = ["no model" if no_model else f"model {spec.get('model', 'of the source')}"]
    # the first sentence only: the line of $AOS_HOME/src/human is a long paragraph about how to mail a person
    return f"an agent source folder: {first[0].split('. ')[0].rstrip('.')}"


def _inside(*, work, path):
    full = os.path.normpath(os.path.join(work, path))
    if full != work and not full.startswith(work + os.sep):
        raise common.BadUse(f"folder {path!r} leaves the work folder")
    return full


def _copy(*, files, folder):
    """Copy each repo file to <folder>/<its parent folder>.md -> folder."""
    os.makedirs(folder, exist_ok=True)
    for f in files:
        source = os.path.realpath(os.path.join(common.REPO, f))
        if not source.startswith(common.REPO + os.sep) or not os.path.isfile(source):
            raise common.Refused(f"missing repo file to copy: {f}")
        shutil.copyfile(source, os.path.join(folder, os.path.basename(os.path.dirname(source)) + ".md"))
    return folder
