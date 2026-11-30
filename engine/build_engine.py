import os
import sys
import subprocess
import traceback
import datetime
import time
import threading
from dataclasses import dataclass
from typing import List, Callable, Optional
from .installer_scanner import find_installers_in_applications
from .platform_info import USE_RECOVERY, PLATFORM_NAME, real_home as platform_real_home


LOG_PATH = os.path.expanduser("~/UniMac.log")


def write_log(message: str):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{timestamp}] {message}"
    print(formatted)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(formatted + "\n")
    except Exception:
        pass


@dataclass
class BuildResult:
    success: bool
    error: Optional[str] = None


class BuildCancelled(RuntimeError):
    pass


class BuildEngine:
    """
    UniMac Build Engine (Single-Process, No Daemon)
    ------------------------------------------------
    Assumes the entire app is already running as root (sudo or AppleScript).
    """

    def __init__(
        self,
        installers: Optional[List] = None,
        drive: Optional[dict] = None,
        on_progress: Optional[Callable[[str, int], None]] = None,
        on_complete: Optional[Callable[[], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        on_log: Optional[Callable[[str], None]] = None,
        on_engine_event: Optional[Callable[[dict], None]] = None,
    ):
        self.installers = installers or []
        self.device = drive.get("device") if drive else None

        self.on_progress = on_progress or (lambda msg, pct: None)
        self.on_complete = on_complete or (lambda: None)
        self.on_error = on_error or (lambda msg: None)
        self.on_log = on_log or (lambda msg: None)
        self.on_installer_done = lambda name: None
        self.on_engine_event = on_engine_event
        self.drive = drive or {}
        self.cancel_event = threading.Event()

    def cancel(self):
        """Ask the build to stop. Recovery writer stops at the next chunk; macOS between steps."""
        self.cancel_event.set()

    def _check_cancel(self):
        if self.cancel_event.is_set():
            raise BuildCancelled("Cancelled by user")

    def get_installers(self):
        return find_installers_in_applications()

    def write_log(self, msg: str):
        write_log(msg)

    # ---------------------------------------------------------
    # Public entry point (USB multi‑installer build)
    # ---------------------------------------------------------
    def run(self) -> BuildResult:
        if USE_RECOVERY:
            return self._run_recovery()
        write_log("=== UniMac Build Started ===")
        write_log(f"Installers: {[i.name for i in self.installers]}")

        try:
            # Root is needed for diskutil + createinstallmedia
            euid = os.geteuid()
            write_log(f"[DEBUG] Effective UID: {euid}")
            if euid != 0:
                raise RuntimeError(
                    "UniMac needs administrator rights on macOS. "
                    "Start it from UniMac.command or with: sudo python3 main.py")

            # Preflight: ensure installers selected
            if not self.installers:
                raise Exception("No installers selected")

            # Preflight: ensure disk is large enough (dynamic sizing)
            self._check_disk_size()
            self._check_cancel()

            self._progress("Preparing target disk…", 2)

            # 1. Erase disk → GPT + HFS+
            self._progress("Erasing disk and creating base layout…", 5)
            self._erase_disk()
            self._check_cancel()

            # 2. Create partitions
            self._progress("Creating installer partitions…", 10)
            self._create_partitions()

            # 3. Run CIM on each partition; each installer owns an equal slice of 15–95 %
            total = len(self.installers)
            for index, installer in enumerate(self.installers):
                self._check_cancel()
                self._cim_base = 15 + int(index * 80 / total)
                self._cim_span = 80 / total
                self._progress(f"Building {installer.name} installer…", self._cim_base)
                self._run_cim(installer)
                self._progress(f"{installer.name} done", 15 + int((index + 1) * 80 / total))

            self._progress("Finalizing build…", 95)

            self._progress("Build complete.", 100)
            write_log("=== UniMac Build Complete ===")
            self.on_complete()
            return BuildResult(success=True)

        except Exception as e:
            write_log("ENGINE ERROR: " + str(e))
            write_log(traceback.format_exc())
            msg = str(e)
            self.on_error(msg)
            return BuildResult(success=False, error=msg)

    # ---------------------------------------------------------
    # Linux / Windows build: privileged raw writer (pkexec / UAC)
    # ---------------------------------------------------------
    def _run_recovery(self) -> BuildResult:
        from .elevate import run_writer

        write_log(f"=== UniMac {PLATFORM_NAME} Build Started ===")
        write_log(f"Installers: {[i.name for i in self.installers]} -> {self.device}")
        try:
            if not self.installers:
                raise Exception("No installers selected")
            if not self.device:
                raise Exception("No target drive selected")

            self._progress("Waiting for administrator permission…", 1)
            error = None
            items = [(i.name.replace("Install macOS ", ""), i.path) for i in self.installers]
            lines = run_writer(self.device, items, cancel_event=self.cancel_event,
                               expect_size=self.drive.get("size_bytes"))
            while True:
                try:
                    line = next(lines)
                except StopIteration as stop:
                    code = stop.value
                    break
                tag, _, rest = line.partition(" ")
                if tag == "@P":
                    pct, _, msg = rest.partition(" ")
                    self._progress(msg, int(pct))
                elif tag == "@D":
                    full = next((i.name for i in self.installers
                                 if i.name.replace("Install macOS ", "") == rest), rest)
                    self.on_installer_done(full)
                elif tag == "@E":
                    error = rest
                    self.on_log("[ERROR] " + rest)
                elif line.strip():
                    self.on_log(rest if tag == "@L" else line)
                write_log(line)

            if code != 0:
                raise RuntimeError(error or f"Writer exited with code {code}")

            write_log(f"=== UniMac {PLATFORM_NAME} Build Complete ===")
            self.on_complete()
            return BuildResult(success=True)
        except Exception as e:
            write_log("ENGINE ERROR: " + str(e))
            write_log(traceback.format_exc())
            self.on_error(str(e))
            return BuildResult(success=False, error=str(e))

    def _convert_recovery(self, installer_path: str, output_dir: str) -> str:
        """Linux / Windows: unpack the recovery DMG into a raw disk image (.img) for VMs / dd."""
        from .udif import UDIFImage

        name = os.path.basename(os.path.dirname(installer_path)).replace(" ", "_")
        dest = os.path.join(output_dir, f"macOS_{name}_Recovery.img")
        self._event("SPARSEIMAGE_CREATED")
        self._event("CIM_STARTED")
        UDIFImage(installer_path).extract_disk(dest)
        self._event("CIM_FINISHED")
        self._event("ISO_CONVERT_STARTED")
        self._event("ISO_CONVERT_FINISHED")
        return dest

    # ---------------------------------------------------------
    # Preflight checks
    # ---------------------------------------------------------
    def _partition_size_for(self, name: str) -> int:
        """Return required partition size in GB."""
        table = {
            "Sierra": 16,
            "High Sierra": 16,
            "Mojave": 20,
            "Catalina": 20,
            "Big Sur": 25,
            "Monterey": 25,
            "Ventura": 30,
            "Sonoma": 30,
            "Sequoia": 30,
            "Tahoe": 30,
        }
        return table.get(name, 16)

    def _check_disk_size(self):
        info = subprocess.check_output(["diskutil", "info", self.device], text=True)
        size_bytes = None

        for line in info.splitlines():
            if "Disk Size" in line and "Bytes" in line:
                part = line.split("(")[1].split(" ")[0]
                size_bytes = int(part)
                break

        if size_bytes is None:
            raise RuntimeError("Could not determine disk size.")

        picked = self.drive.get("size_bytes")
        if picked and int(picked) != size_bytes:
            raise RuntimeError(
                f"{self.device} is now {size_bytes / 1e9:.1f} GB, but you picked a "
                f"{int(picked) / 1e9:.1f} GB drive. The drive was swapped; nothing was erased.")

        required_gb = sum(self._partition_size_for(i.name) for i in self.installers)
        required_bytes = required_gb * (1024**3)

        if size_bytes < required_bytes:
            raise RuntimeError(
                f"Target disk too small. Requires at least {required_gb:.0f} GB."
            )

    # ---------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------
    def _progress(self, message: str, percent: int):
        try:
            if percent is None:
                return

            if not hasattr(self, "_last_percent"):
                self._last_percent = 0

            if percent < self._last_percent:
                return

            self._last_percent = percent
            self.on_progress(message, percent)
        except Exception:
            pass

    def _run(self, cmd: List[str]) -> str:
        self.on_log("[CMD] " + " ".join(cmd))
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        output_lines = []
        for line in proc.stdout:
            if line.strip():
                line_stripped = line.strip()
                output_lines.append(line_stripped)
                self.on_log(line_stripped)
                write_log(line_stripped)
        proc.wait()
        output = "\n".join(output_lines)
        if proc.returncode != 0:
            raise RuntimeError(
                f"Command failed: {' '.join(cmd)}\nExit code: {proc.returncode}\nOutput:\n{output}"
            )
        return output

    def _event(self, name: str):
        if hasattr(self, "on_engine_event") and self.on_engine_event:
            try:
                self.on_engine_event({"event": name})
            except Exception:
                pass

    # ---------------------------------------------------------
    # Step 1: Erase disk
    # ---------------------------------------------------------
    def _erase_disk(self):
        out = self._run(
            [
                "diskutil",
                "eraseDisk",
                "JHFS+",
                "UniMac",
                "GPT",
                self.device,
            ]
        )
        if out.strip():
            write_log(out)

    # ---------------------------------------------------------
    # Step 2: Create partitions (GPT + eraseVolume)
    # ---------------------------------------------------------
    def _create_partitions(self):
        """
        Create HFS+ partitions using safe GPT workflow.
        Assumes process is already running as root.
        """
        # 0. Normalize device path
        if not self.device.startswith("/dev/"):
            self.device = f"/dev/{self.device}"

        # 1. Remove default HFS+ partition (disk2s2 from eraseDisk)
        self._run(["diskutil", "eraseVolume", "Free", "unused", f"{self.device}s2"])

        # 2. Partition disk using Apple's partitioner (replaces all GPT logic)
        args = ["diskutil", "partitionDisk", self.device, "GPT"]
        for installer in self.installers:
            size_gb = self._partition_size_for(installer.name)
            args += ["JHFS+", installer.name, f"{size_gb}g"]
        self._run(args)

        # 3. Format slices (macOS will auto‑mount them)
        for index, installer in enumerate(self.installers, start=2):
            slice_id = f"{self.device}s{index}"
            self._run(
                [
                    "diskutil",
                    "eraseVolume",
                    "HFS+",
                    installer.name,
                    slice_id,
                ]
            )

    # ---------------------------------------------------------
    # Step 3: Run CIM (USB build path)
    # ---------------------------------------------------------
    def _run_cim(self, installer):
        cim_path = os.path.join(
            installer.path,
            "Contents",
            "Resources",
            "createinstallmedia",
        )

        safe_name = installer.name
        volume_path = f"/Volumes/{safe_name}"

        self.on_log("Preparing createinstallmedia…")

        if installer.name == "Sierra":
            cmd = [
                cim_path,
                "--volume",
                volume_path,
                "--applicationpath",
                installer.path,
                "--nointeraction",
            ]
        else:
            cmd = [
                cim_path,
                "--volume",
                volume_path,
                "--nointeraction",
            ]

        self._stream_cim(cmd, installer.name)
        self.on_installer_done(installer.name)

    def _stream_cim(self, cmd, name):
        """Run createinstallmedia, map its 'Copying to disk: 40%' output into our slice, honour cancel."""
        import re

        self.on_log("[CMD] " + " ".join(cmd))
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
        base = getattr(self, "_cim_base", 15)
        span = getattr(self, "_cim_span", 80)
        phase_weight = {"erasing": (0.0, 0.05), "copying": (0.05, 0.9), "making": (0.95, 0.05)}
        phase = "copying"
        buf = ""
        while True:
            if self.cancel_event.is_set():
                proc.terminate()
                proc.wait()
                raise BuildCancelled("Cancelled by user")
            ch = proc.stdout.read(1)
            if not ch:
                break
            if ch not in ".\n\r":
                buf += ch
                continue
            text = buf.strip()
            buf = ""
            if not text:
                continue
            low = text.lower()
            for key in phase_weight:
                if low.startswith(key):
                    phase = key
            m = re.search(r"(\d+)%", text)
            if m:
                start, weight = phase_weight[phase]
                pct = base + span * (start + weight * int(m.group(1)) / 100)
                self._progress(f"{name}: {text}", int(pct))
            else:
                self.on_log(text)
        proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(f"createinstallmedia failed for {name} (code {proc.returncode})")

    # ---------------------------------------------------------
    # ISO conversion path (Option C events)
    # ---------------------------------------------------------
    # ---------------------------------------------------------
    # ISO conversion path (Option C events)
    # ---------------------------------------------------------
    def convert_installer_to_iso(self, installer_path: str, output_dir: str) -> str:
        from pathlib import Path

        # -----------------------------------------------------
        # FIX: Normalize output directory to REAL user path
        # -----------------------------------------------------
        output_dir = str(Path(output_dir).resolve())

        if USE_RECOVERY:
            return self._convert_recovery(installer_path, output_dir)

        # If macOS rewrote the path to /var/root, fix it
        real_home = platform_real_home()
        if output_dir.startswith("/var/root"):
            output_dir = output_dir.replace("/var/root", real_home, 1)

        # -----------------------------------------------------
        # BASIC NAMES
        # -----------------------------------------------------
        name = os.path.basename(installer_path).replace(".app", "")
        safe = name.replace(" ", "_")

        temp_sparse = f"/tmp/{safe}.sparseimage"
        iso_cdr = os.path.join(output_dir, f"{safe}.iso.cdr")
        iso_final = os.path.join(output_dir, f"{safe}.iso")

        createinstallmedia = os.path.join(
            installer_path,
            "Contents",
            "Resources",
            "createinstallmedia",
        )

        # -----------------------------------------------------
        # MOUNTPOINTS
        # -----------------------------------------------------
        build_mount = "/Volumes/install_build"
        base_mount = "/Volumes/OS X Base System"
        app_mount = "/Volumes/install_app"
        install_mount = f"/Volumes/Install {name}"

        # -----------------------------------------------------
        # UNIVERSAL DETACH
        # -----------------------------------------------------
        def detach_all():
            for mp in [install_mount, app_mount, base_mount, build_mount]:
                if os.path.isdir(mp):
                    try:
                        self._run(["hdiutil", "detach", "-force", mp])
                    except Exception:
                        pass

        # -----------------------------------------------------
        # PREP CLEANUP
        # -----------------------------------------------------
        detach_all()
        if os.path.exists(temp_sparse):
            try:
                os.remove(temp_sparse)
            except Exception:
                pass

        # -----------------------------------------------------
        # KILL AUTO-MOUNT PROCESSES
        # -----------------------------------------------------
        for proc in ["Finder", "DiskImageMounter", "mds", "mdworker", "asr"]:
            try:
                self._run(["killall", proc])
            except Exception:
                pass

        # -----------------------------------------------------
        # CREATE SPARSEIMAGE
        # -----------------------------------------------------
        self._run(
            [
                "hdiutil",
                "create",
                "-o",
                temp_sparse,
                "-size",
                "16g",
                "-layout",
                "SPUD",
                "-fs",
                "HFS+J",
            ]
        )
        self._event("SPARSEIMAGE_CREATED")

        # -----------------------------------------------------
        # MOUNT SPARSEIMAGE
        # -----------------------------------------------------
        self._run(
            [
                "hdiutil",
                "attach",
                temp_sparse,
                "-noverify",
                "-nobrowse",
                "-mountpoint",
                build_mount,
            ]
        )

        # -----------------------------------------------------
        # RUN CREATEINSTALLMEDIA
        # -----------------------------------------------------
        is_sierra = ("Sierra" in name) or ("10.12" in name)
        self._event("CIM_STARTED")

        if is_sierra:
            self._run(
                [
                    createinstallmedia,
                    "--volume",
                    build_mount,
                    "--applicationpath",
                    installer_path,
                    "--nointeraction",
                ]
            )
        else:
            self._run(
                [
                    createinstallmedia,
                    "--volume",
                    build_mount,
                    "--nointeraction",
                ]
            )

        self._event("CIM_FINISHED")

        # -----------------------------------------------------
        # DETACH EVERYTHING
        # -----------------------------------------------------
        detach_all()

        # Mojave double-pass detach
        for _ in range(2):
            info = self._run(["hdiutil", "info"])
            for line in info.splitlines():
                if build_mount in line or name in line:
                    disk = line.split()[0]
                    try:
                        self._run(["hdiutil", "detach", "-force", disk])
                    except Exception:
                        pass

        # -----------------------------------------------------
        # CONVERT TO ISO
        # -----------------------------------------------------
        self._event("ISO_CONVERT_STARTED")
        self._run(
            [
                "hdiutil",
                "convert",
                temp_sparse,
                "-format",
                "UDZO",
                "-o",
                iso_cdr,
                "-quiet",
            ]
        )
        self._event("ISO_CONVERT_FINISHED")

        # -----------------------------------------------------
        # NORMALIZE OUTPUT
        # -----------------------------------------------------
        base = iso_cdr[:-4]
        candidates = [
            iso_cdr,
            base,
            base + ".iso",
            base + ".dmg",
            base + ".cdr.dmg",
        ]

        actual = None
        for c in candidates:
            if os.path.exists(c):
                actual = c
                break

        if actual is None:
            raise RuntimeError("ISO conversion failed: no output file produced")

        # -----------------------------------------------------
        # FINAL RENAME
        # -----------------------------------------------------
        final_iso = base if base.endswith(".iso") else base + ".iso"
        self._run(["mv", actual, final_iso])

        print(f"[ISO] Done: {final_iso}")
        sys.stdout.flush()

        return final_iso