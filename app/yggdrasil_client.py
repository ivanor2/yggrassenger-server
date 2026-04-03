
import asyncio
import subprocess
import json
import logging
import os
import sys
from typing import Optional, Dict, List, Any
from .config import settings

logger = logging.getLogger(__name__)


class YggdrasilManager:
    def __init__(self):
        self.enabled = settings.YGGDRASIL_ENABLED
        self.yggdrasil_ip: Optional[str] = None
        self.public_key: Optional[str] = None

        if sys.platform == "win32":
            possible_paths = [
                settings.YGGDRASILCTL_PATH if hasattr(settings, 'YGGDRASILCTL_PATH') else None,
                os.environ.get("YGGDRASILCTL_PATH"),
                "C:\\Program Files\\Yggdrasil\\yggdrasilctl.exe",
                "C:\\Program Files (x86)\\Yggdrasil\\yggdrasilctl.exe",
            ]

            for path in possible_paths:
                if path and os.path.isfile(path):
                    self.yggdrasilctl_path = path
                    logger.info(f"Found yggdrasilctl at: {path}")
                    break
            else:
                self.yggdrasilctl_path = "yggdrasilctl"
                logger.warning("yggdrasilctl not found in default locations")
        else:
            self.yggdrasilctl_path = "yggdrasilctl"

    def _run_yggctl(self, *args: str, timeout: int = 10) -> Optional[str]:
        """Запуск yggdrasilctl"""
        try:
            logger.debug(f"Running: {self.yggdrasilctl_path} {' '.join(args)}")

            result = subprocess.run(
                [self.yggdrasilctl_path] + list(args),
                capture_output=True,
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            )

            # Декодируем байты вручную с обработкой ошибок
            try:
                stdout = result.stdout.decode('utf-8', errors='replace')
            except Exception:
                stdout = result.stdout.decode('cp1251', errors='replace')

            stderr = result.stderr.decode('utf-8', errors='replace') if result.stderr else ""

            logger.debug(f"Return code: {result.returncode}")
            logger.debug(f"STDOUT: {stdout[:500] if stdout else 'EMPTY'}")
            if stderr:
                logger.debug(f"STDERR: {stderr[:200]}")

            if result.returncode == 0 and stdout.strip():
                return stdout.strip()
            else:
                logger.warning(f"yggdrasilctl failed: {stderr}")
                return None

        except FileNotFoundError:
            logger.error(f"yggdrasilctl not found at: {self.yggdrasilctl_path}")
            return None
        except subprocess.TimeoutExpired:
            logger.error("yggdrasilctl timeout")
            return None
        except Exception as e:
            logger.error(f"Error running yggdrasilctl: {e}", exc_info=True)
            return None

    def _parse_yggdrasil_output(self, output: str) -> Optional[Dict[str, Any]]:
        """Парсинг вывода yggdrasilctl"""
        if not output:
            return None

        logger.debug(f"Parsing output: {repr(output[:300])}")

        if output.strip().startswith("{"):
            try:
                data = json.loads(output.strip())
                logger.debug(f"Parsed as JSON: {data}")
                return data
            except json.JSONDecodeError as e:
                logger.debug(f"Not valid JSON: {e}")

        data = {}
        lines = output.strip().split("\n")
        logger.debug(f"Lines count: {len(lines)}")

        for i, line in enumerate(lines):
            line = line.replace('│', '').strip()

            if not line:
                continue

            colon_pos = line.find(":")
            if colon_pos == -1:
                logger.debug(f"Line {i}: No colon found: {repr(line)}")
                continue

            key = line[:colon_pos].strip()
            value = line[colon_pos + 1:].strip()

            logger.debug(f"Line {i}: key={repr(key)}, value={repr(value)}")

            if key and value:
                key_lower = key.lower()
                if key_lower == "ipv6 address":
                    data["IP"] = value
                    data["ip"] = value
                elif key_lower == "public key":
                    data["PublicKey"] = value
                    data["public_key"] = value
                elif key_lower == "build name":
                    data["BuildName"] = value
                elif key_lower == "build version":
                    data["BuildVersion"] = value
                else:
                    data[key] = value

        logger.debug(f"Parsed data: {data}")
        return data if data else None

    async def initialize(self) -> Optional[Dict[str, Any]]:
        if not self.enabled:
            logger.info("Yggdrasil disabled")
            return None

        try:
            logger.info("Initializing Yggdrasil...")
            await self._wait_for_yggdrasil()

            self_info = await self._get_self()
            if self_info:
                logger.info(f"📋 Parsed self_info: {self_info}")

                self.yggdrasil_ip = (
                        self_info.get("IP") or
                        self_info.get("ip") or
                        self_info.get("IPv6 address") or
                        self_info.get("ipv6_address")
                )

                self.public_key = (
                        self_info.get("PublicKey") or
                        self_info.get("public_key") or
                        self_info.get("Public key") or
                        self_info.get("public_key")
                )

                logger.info(f"🔍 Extracted IP: {repr(self.yggdrasil_ip)}")
                logger.info(f"🔍 Extracted PublicKey: {repr(self.public_key[:16] if self.public_key else None)}...")

                if self.yggdrasil_ip:
                    logger.info(f"Yggdrasil IP: {self.yggdrasil_ip}")
                    return {"ip": self.yggdrasil_ip, "public_key": self.public_key}
                else:
                    logger.error("❌ Could not extract IPv6 address from yggdrasilctl output")
                    logger.error(f"   Available keys: {list(self_info.keys())}")

            return None
        except Exception as e:
            logger.error(f"Yggdrasil initialization failed: {e}", exc_info=True)
            return None

    async def _wait_for_yggdrasil(self, timeout: int = 60, interval: int = 2):
        logger.info(f"Waiting for Yggdrasil (timeout: {timeout}s)...")

        for i in range(timeout // interval):
            output = self._run_yggctl("getself", timeout=5)
            if output:
                logger.info("Yggdrasil is running")
                return
            await asyncio.sleep(interval)

        raise TimeoutError("Yggdrasil failed to start within timeout")

    async def _get_self(self) -> Optional[Dict[str, Any]]:
        output = self._run_yggctl("getself")

        if not output:
            logger.warning("yggdrasilctl getself returned empty output")
            return None

        result = self._parse_yggdrasil_output(output)

        if result:
            return result

        logger.warning("Could not parse yggdrasilctl output")
        return None

    async def get_status(self) -> Optional[Dict[str, Any]]:
        if not self.enabled:
            return None

        self_info = await self._get_self()
        if not self_info:
            return None

        return {
            "ip": self_info.get("IP") or self_info.get("ip"),
            "public_key": self_info.get("PublicKey") or self_info.get("public_key"),
            "enabled": True
        }

    async def get_peers(self) -> List[Dict[str, Any]]:
        if not self.enabled:
            return []

        output = self._run_yggctl("getpeers")
        if not output:
            return []

        try:
            peers = []
            lines = output.strip().split("\n")

            for line in lines[1:]:
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 4:
                        peers.append({
                            "key": parts[0][:16] + "...",
                            "ip": parts[1] if len(parts) > 1 else "",
                            "port": parts[2] if len(parts) > 2 else "",
                            "state": parts[3] if len(parts) > 3 else ""
                        })
            return peers
        except Exception as e:
            logger.error(f"Error parsing peers: {e}")
            return []

    async def cleanup(self):
        logger.info("Yggdrasil manager cleanup complete")


ygg_manager = YggdrasilManager()