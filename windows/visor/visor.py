"""Run FMGPT without changing the developer's Git checkout."""

import argparse
from contextlib import contextmanager
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path.cwd()
CACHE = ROOT / "build" / "visor"
CHANNEL = "refs/heads/codex/visor-local"
GODOT = os.environ.get("FMGPT_GODOT") or shutil.which("godot") or shutil.which("godot4")
EXE = "play.exe" if os.name == "nt" else "play"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def run(*args, cwd=ROOT):
    subprocess.run(args, check=True, cwd=cwd)


@contextmanager
def exclusive_build():
    # An OS lock is released even when compilation is interrupted.
    with (CACHE / "lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def prepare(revision):
    # Never check out into the working tree. Keep the compiler cache separate
    # from snapshots, including the executable of any currently open viewer.
    target = CACHE / revision
    sources = CACHE / "src"
    compilation = CACHE / "cmake"
    archive = git(
        "archive",
        "--format=zip",
        revision,
        "Agilidad",
        "terceros/Jolt",
        "Enlace",
        "Cadencia/pasos.txt",
        "Captura/ritmo.txt",
        "Captura/rapida.txt",
        "Contacto/cadena.py",
        "Impulso/serie.csv",
        "Impulso/serie_run.csv",
    )
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        tracked = set(z.namelist())
        if any(
            p.is_file() and p.relative_to(sources).as_posix() not in tracked
            for p in sources.rglob("*")
        ):
            backup = Path(tempfile.mkdtemp(dir=CACHE, prefix="anterior-"))
            sources.rename(backup / "src")
            if compilation.exists():
                compilation.rename(backup / "cmake")
        for item in z.infolist():
            if item.is_dir():
                continue
            base = (
                sources
                if item.filename.startswith(("Agilidad/", "terceros/"))
                else target
            )
            dest = base / item.filename
            if not dest.resolve().is_relative_to(base.resolve()):
                raise ValueError(item.filename)
            data = z.read(item)
            if not dest.exists() or dest.read_bytes() != data:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
    flags = (
        [
            "-DCMAKE_OBJECT_PATH_MAX=190",
            "-DCMAKE_CXX_COMPILER=clang++",
            "-DCMAKE_CXX_FLAGS=-include type_traits",
            "-DCMAKE_EXE_LINKER_FLAGS=-static",
        ]
        if os.name == "nt"
        else []
    )
    run(
        "cmake",
        "-S",
        sources / "Agilidad",
        "-B",
        compilation,
        "-G",
        "Ninja",
        "-DCMAKE_BUILD_TYPE=Release",
        *flags
    )
    run("cmake", "--build", compilation, "--target", "play", "--parallel", "4")
    engine = target / "build" / "enlace" / EXE
    engine.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(compilation / EXE, engine)
    project = target / "Enlace"
    with tempfile.TemporaryDirectory(dir=CACHE) as folder:
        run(sys.executable, project / "generar.py", engine, cwd=folder)
        run(sys.executable, project / "verificar.py", cwd=folder)
        for name in ("serie_run.csv", "antes_run.csv"):
            shutil.copyfile(Path(folder) / name, project / name)
    result = subprocess.run(
        [
            GODOT,
            "--headless",
            "--path",
            project,
            "--script",
            "res://prueba.gd",
            "--",
            "--require-engine",
        ],
        timeout=120,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    print(result.stdout.decode(errors="replace"))
    if b"Visor OK" not in result.stdout or b"ERROR:" in result.stdout:
        raise RuntimeError("Falló la prueba del visor")
    return project


def local(revision):
    path = CACHE / revision
    if (
        not (path / "build" / "enlace" / EXE).is_file()
        or not (path / "Enlace" / "project.godot").is_file()
    ):
        raise RuntimeError("Ejecutá Actualizar primero.")
    return path / "Enlace"


def update():
    url = (
        git("remote", "get-url", "origin").decode().strip().lower().removesuffix(".git")
    )
    if url not in (
        "https://github.com/sebacv86/fmgpt",
        "git@github.com:sebacv86/fmgpt",
        "ssh://git@github.com/sebacv86/fmgpt",
    ):
        raise RuntimeError("Revisar origin. Se esperaba sebacv86/FMGPT en GitHub.")
    ref = "refs/remotes/origin/codex/visor-local"
    run("git", "fetch", "--no-tags", "origin", CHANNEL + ":" + ref)
    revision = git("rev-parse", "--verify", ref + "^{commit}").decode().strip()
    active = CACHE / "activo.txt"
    if active.exists():
        previous = active.read_text().strip()
        if previous == revision:
            return local(previous)
        run("git", "merge-base", "--is-ancestor", previous, revision)
    print("Preparando", revision, flush=True)
    project = prepare(revision)
    pending = CACHE / "nuevo.txt"
    pending.write_text(revision)
    pending.replace(active)
    return project


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["actualizar", "abrir"])
    parser.add_argument("--sin-abrir", action="store_true")
    args = parser.parse_args()
    if not GODOT:
        sys.exit("Falta Godot. Configurá FMGPT_GODOT con la ruta del ejecutable.")
    os.environ["FMGPT_PYTHON"] = sys.executable
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    CACHE.mkdir(parents=True, exist_ok=True)
    if args.action == "actualizar":
        with exclusive_build():
            project = update()
    else:
        if not (CACHE / "activo.txt").exists():
            sys.exit("Primero ejecutá Actualizar.cmd")
        project = local((CACHE / "activo.txt").read_text().strip())
    print("Versión activa", project.parent.name)
    if not args.sin_abrir:
        subprocess.Popen([GODOT, "--path", project])
