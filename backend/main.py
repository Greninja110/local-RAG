import asyncio
import os
import subprocess
import shutil
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import config
from routers import documents, chat, services, settings
from services import qdrant_service

config.load_settings()


def _docker_exe() -> str:
    """Find the docker executable. PyInstaller bundles strip PATH so we search manually."""
    # shutil.which checks PATH first — works in dev
    found = shutil.which("docker")
    if found:
        return found
    # Common Docker Desktop install paths on Windows
    candidates = [
        r"C:\Program Files\Docker\Docker\resources\bin\docker.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Docker\wsl\distro\usr\bin\docker"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return "docker"  # fall back and hope for the best


def _run(cmd: str) -> tuple[int, str, str]:
    # Expand PATH to include Docker's directory in case it is missing from env
    env = os.environ.copy()
    env["PATH"] = (
        r"C:\Program Files\Docker\Docker\resources\bin;"
        r"C:\Program Files\Docker\resources\bin;"
        + env.get("PATH", "")
    )
    r = subprocess.run(cmd, capture_output=True, text=True, shell=True, env=env)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


async def _ensure_docker() -> bool:
    """Return True if Docker daemon is reachable. Try to start Docker Desktop if not."""
    code, _, _ = _run("docker info")
    if code == 0:
        return True

    print("[docker] daemon not reachable — attempting to start Docker Desktop...")
    docker_desktop = r"C:\Program Files\Docker\Docker\Docker Desktop.exe"
    if os.path.isfile(docker_desktop):
        subprocess.Popen([docker_desktop], close_fds=True)
    else:
        print("[docker] Docker Desktop not found at default path")
        return False

    for i in range(60):
        await asyncio.sleep(2)
        code, _, _ = _run("docker info")
        if code == 0:
            print(f"[docker] daemon ready after {(i+1)*2}s")
            return True

    print("[docker] daemon did not start within 120 seconds — is Docker Desktop installed?")
    return False


async def _start_qdrant() -> bool:
    """Start the Qdrant container. Returns True when healthy."""
    if not await _ensure_docker():
        return False

    # 1. Try to start an existing (stopped) container
    code, _, err = _run("docker start qdrant")
    if code == 0:
        print("[qdrant] started existing stopped container")
    else:
        # Container might be in a broken state — force remove then recreate
        _run("docker rm -f qdrant")
        code, _, err = _run(
            "docker run -d --name qdrant "
            "-p 6333:6333 -p 6334:6334 "
            "qdrant/qdrant"
        )
        if code != 0:
            print(f"[qdrant] docker run failed: {err}")
            return False
        print("[qdrant] created and started new container")

    # 2. Poll until healthy (up to 60 s)
    s = config.get_settings()
    for i in range(60):
        await asyncio.sleep(1)
        if await qdrant_service.health_check(s.qdrant_url):
            print(f"[qdrant] ready after {i+1}s")
            return True

    print("[qdrant] did not become ready within 60 s")
    return False


async def _qdrant_watchdog():
    """Restart Qdrant automatically if it goes offline."""
    await asyncio.sleep(15)
    while True:
        await asyncio.sleep(15)
        s = config.get_settings()
        if not await qdrant_service.health_check(s.qdrant_url):
            print("[qdrant] watchdog: offline — restarting")
            qdrant_service.reset_client()
            await _start_qdrant()


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = config.get_settings()
    if await qdrant_service.health_check(s.qdrant_url):
        print("[qdrant] already running")
    else:
        await _start_qdrant()

    watchdog = asyncio.create_task(_qdrant_watchdog())
    yield
    watchdog.cancel()


app = FastAPI(title="Local RAG API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(services.router)
app.include_router(settings.router)

@app.get("/health")
async def health():
    return {"status": "ok"}
