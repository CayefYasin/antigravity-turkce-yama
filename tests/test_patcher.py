"""Standart kütüphane tabanlı otomatik test paketi (sıfır dış bağımlılık)."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import struct
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import patcher  # noqa: E402


def build_test_asar(
    asar_path: str,
    files: dict[str, bytes],
    unpacked_files: dict[str, int] | None = None,
) -> None:
    """Test amaçlı geçerli bir Electron ASAR arşivi oluşturur."""
    header: dict[str, object] = {"files": {}}
    body_parts: list[bytes] = []
    offset = 0

    def ensure_parent(rel_path: str) -> tuple[dict[str, object], str]:
        parts = rel_path.split("/")
        node = header
        for part in parts[:-1]:
            children = node.setdefault("files", {})  # type: ignore[attr-defined]
            node = children.setdefault(part, {"files": {}})
        return node.setdefault("files", {}), parts[-1]  # type: ignore[attr-defined]

    for rel_path, data in files.items():
        parent, name = ensure_parent(rel_path)
        parent[name] = {
            "size": len(data),
            "offset": str(offset),
            "integrity": patcher.compute_asar_integrity(data),
        }
        body_parts.append(data)
        offset += len(data)

    for rel_path, size in (unpacked_files or {}).items():
        parent, name = ensure_parent(rel_path)
        parent[name] = {"size": size, "unpacked": True}

    json_bytes = json.dumps(
        header, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    pad = (4 - (len(json_bytes) % 4)) % 4
    p2 = 4 + len(json_bytes) + pad
    header_size = 4 + p2
    pickle_hdr = struct.pack("<IIII", 4, header_size, p2, len(json_bytes))

    os.makedirs(os.path.dirname(asar_path), exist_ok=True)
    with open(asar_path, "wb") as f:
        f.write(pickle_hdr)
        f.write(json_bytes)
        if pad:
            f.write(b"\x00" * pad)
        for chunk in body_parts:
            f.write(chunk)


def make_synthetic_desktop_files(version: str = "2.43.0") -> dict[str, bytes]:
    """patch_desktop_js_files tarafından beklenen tüm çapa parçalarını içeren sahte Desktop dosyaları."""
    return {
        "package.json": json.dumps({"name": "antigravity", "version": version}).encode(
            "utf-8"
        ),
        "dist/main.js": (
            "(0, customScheme_1.registerCustomSchemeHandlers)();\n"
            "const trayItems = [\n"
            "    { label: 'No agents running', enabled: false },\n"
            "    { label: `Open ${electron_1.app.getName()}`, click: () => {} },\n"
            "    { label: 'Quit', click: () => {} },\n"
            "];\n"
        ).encode("utf-8"),
        "dist/preload.js": b"// synthetic preload script\n",
        "dist/updater.js": (
            'MenuUpdateStep["CheckForUpdates"] = "Check for Updates";\n'
            'MenuUpdateStep["CheckingForUpdates"] = "Checking for Updates...";\n'
            'MenuUpdateStep["DownloadingUpdate"] = "Downloading Update...";\n'
            'MenuUpdateStep["RestartToUpdate"] = "Restart to Update";\n'
            "const dlg = { title: 'Check for Updates', message: 'No updates available', };\n"
        ).encode("utf-8"),
        "dist/tray.js": (
            "function formatRunningAgentsLabel(count) {\n"
            "    return ((count > 0 ? `${count}` : 'No') +\n"
            "        ' agent' +\n"
            "        (count === 1 ? '' : 's') +\n"
            "        ' running');\n"
            "}\n"
        ).encode("utf-8"),
        "dist/computer/desktopTrayController.js": (
            "const aItem = { label: sanitizeTrayLabel(a.actor.label) || 'Agent', };\n"
            "const fallback = { label: 'Agent', };\n"
            "items.push({ label: 'Review in Hub', click: () => a.review(r) });\n"
            "const stopItem = { label: r.status === 'needs_confirmation' ? 'Deny && Stop' : 'Stop', };\n"
            "const stopAll = { label: 'Stop all desktop agents', };\n"
        ).encode("utf-8"),
        "dist/menu.js": (
            "const m1 = { label: item.label || 'Toggle Developer Tools', };\n"
            "const m2 = { label: item.label || 'Actual Size', };\n"
            "const m3 = { label: item.label || 'Zoom In', };\n"
            "const m4 = { label: 'Zoom In', };\n"
            "const m5 = { label: item.label || 'Zoom Out', };\n"
            "const m6 = { label: 'New Window', };\n"
            "const m7 = { label: 'Docs', };\n"
            "function buildWslConnect(submenu) { return { label: 'Connect to WSL', submenu }; }\n"
            "function buildWslReopen() { return { label: 'Reopen Locally', click: () => relaunchWithWslDistro('') }; }\n"
            "function addItemToSubmenu(appMenu, submenuLabel) {\n"
            "    const submenuItem = appMenu.items.find((item) => item.label === submenuLabel);\n"
            "    return submenuItem;\n"
            "}\n"
            "function setupMenu(menu) {\n"
            "    // Re-apply the menu so the change takes effect.\n"
            "    electron_1.Menu.setApplicationMenu(menu);\n"
            "}\n"
            "function applyWslMenu(menu) {\n"
            "    electron_1.Menu.setApplicationMenu(menu);\n"
            "}\n"
            "/** Relaunches the app */\n"
        ).encode("utf-8"),
        "dist/untouched.txt": b"keep-me-intact",
    }


class TestTranslationCatalogs(unittest.TestCase):
    def test_tr_overrides_valid_and_placeholders_match(self) -> None:
        data = patcher.load_json(os.path.join(REPO_ROOT, "tr_overrides.json"))
        self.assertIsInstance(data, dict)
        self.assertEqual(len(data), 740)
        self.assertIn("7715728223986736515", data)
        self.assertIn("8412867873092953600", data)

        placeholder_re = re.compile(r"\$[A-Z0-9_]+\$")
        for msg_id, entry in data.items():
            self.assertIsInstance(msg_id, str)
            self.assertTrue(msg_id)
            self.assertIsInstance(entry, dict)
            en_text = entry.get("en")
            tr_text = entry.get("tr")
            self.assertIsInstance(en_text, str)
            self.assertIsInstance(tr_text, str)
            self.assertTrue(en_text.strip(), f"Boş 'en' metni: {msg_id}")
            self.assertTrue(tr_text.strip(), f"Boş 'tr' metni: {msg_id}")
            self.assertEqual(
                sorted(placeholder_re.findall(en_text)),
                sorted(placeholder_re.findall(tr_text)),
                f"Placeholder uyuşmazlığı: {msg_id} ({en_text!r} vs {tr_text!r})",
            )

    def test_ide_overrides_valid_and_placeholders_match(self) -> None:
        data = patcher.load_json(os.path.join(REPO_ROOT, "ide_tr_overrides.json"))
        self.assertIsInstance(data, dict)
        self.assertGreater(len(data), 0)

        total = 0
        for mod, entries in data.items():
            self.assertIsInstance(mod, str)
            self.assertIsInstance(entries, dict)
            for key, entry in entries.items():
                self.assertIsInstance(key, str)
                self.assertIsInstance(entry, dict)
                en_text = entry.get("en")
                tr_text = entry.get("tr")
                self.assertIsInstance(en_text, str)
                self.assertIsInstance(tr_text, str)
                self.assertTrue(en_text.strip(), f"Boş 'en' metni: {mod}/{key}")
                self.assertTrue(tr_text.strip(), f"Boş 'tr' metni: {mod}/{key}")
                self.assertTrue(
                    patcher.placeholders_match(en_text, tr_text),
                    f"IDE placeholder uyuşmazlığı: {mod}/{key} ({en_text!r} vs {tr_text!r})",
                )
                total += 1
        self.assertEqual(total, 239)
        menubar = data.get("vs/workbench/browser/parts/titlebar/menubarControl", {})
        self.assertIn("mFile", menubar)
        self.assertIn("mHelp", menubar)

    def test_marketplace_tr_valid(self) -> None:
        data = patcher.load_json(os.path.join(REPO_ROOT, "marketplace_tr.json"))
        self.assertIsInstance(data, dict)
        self.assertEqual(len(data), 109)

        for en_text, tr_text in data.items():
            self.assertIsInstance(en_text, str)
            self.assertIsInstance(tr_text, str)
            self.assertTrue(en_text.strip(), "marketplace_tr içinde boş anahtar")
            self.assertTrue(tr_text.strip(), f"marketplace_tr içinde boş çeviri: {en_text!r}")


class TestAsarEngine(unittest.TestCase):
    def test_compute_asar_integrity_empty_and_nonempty(self) -> None:
        empty_int = patcher.compute_asar_integrity(b"")
        empty_hash = hashlib.sha256(b"").hexdigest()
        self.assertEqual(empty_int["algorithm"], "SHA256")
        self.assertEqual(empty_int["blockSize"], 4 * 1024 * 1024)
        self.assertEqual(empty_int["hash"], empty_hash)
        self.assertEqual(empty_int["blocks"], [empty_hash])

        payload = b"Merhaba Antigravity!" * 50
        non_empty_int = patcher.compute_asar_integrity(payload)
        expected_hash = hashlib.sha256(payload).hexdigest()
        self.assertEqual(non_empty_int["algorithm"], "SHA256")
        self.assertEqual(non_empty_int["blockSize"], 4 * 1024 * 1024)
        self.assertEqual(non_empty_int["hash"], expected_hash)
        self.assertEqual(non_empty_int["blocks"], [expected_hash])

    def test_asar_roundtrip_and_unpacked_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            src_asar = os.path.join(tmpdir, "src.asar")
            dst_asar = os.path.join(tmpdir, "dst.asar")
            orig_files = {
                "a.txt": b"alpha-content",
                "sub/b.bin": bytes(range(256)),
                "sub/c.txt": b"unchanged-content",
            }
            unpacked = {"native/helper.node": 1234}
            build_test_asar(src_asar, orig_files, unpacked_files=unpacked)

            hdr, data_offset = patcher.read_asar_header(src_asar)
            walked = dict(patcher.walk_asar_files(hdr))
            self.assertIn("a.txt", walked)
            self.assertIn("sub/b.bin", walked)
            self.assertIn("native/helper.node", walked)
            self.assertTrue(walked["native/helper.node"].get("unpacked"))

            with open(src_asar, "rb") as f:
                self.assertEqual(
                    patcher.read_asar_entry(f, hdr, data_offset, "sub/b.bin"),
                    orig_files["sub/b.bin"],
                )

            new_a = b"updated-alpha-with-utf8-\xc3\xb6\xc3\xa7\xc5\x9f"
            patcher.repack_asar(src_asar, dst_asar, {"a.txt": new_a})

            new_hdr, new_offset = patcher.read_asar_header(dst_asar)
            new_walked = dict(patcher.walk_asar_files(new_hdr))
            self.assertTrue(new_walked["native/helper.node"].get("unpacked"))
            self.assertEqual(new_walked["native/helper.node"]["size"], 1234)
            self.assertEqual(
                new_walked["a.txt"]["integrity"]["hash"],
                patcher.sha256_bytes(new_a),
            )
            self.assertEqual(new_walked["a.txt"]["size"], len(new_a))

            with open(dst_asar, "rb") as f:
                self.assertEqual(
                    patcher.read_asar_entry(f, new_hdr, new_offset, "a.txt"), new_a
                )
                self.assertEqual(
                    patcher.read_asar_entry(f, new_hdr, new_offset, "sub/b.bin"),
                    orig_files["sub/b.bin"],
                )
                self.assertEqual(
                    patcher.read_asar_entry(f, new_hdr, new_offset, "sub/c.txt"),
                    orig_files["sub/c.txt"],
                )


class TestDesktopPatchAndRestore(unittest.TestCase):
    def test_build_main_world_hook_js(self) -> None:
        tr_sample = {"1001": {"en": "Expand table", "tr": "Tabloyu genişlet"}}
        mkt_sample = {"Open Canvas": "Tuvali Aç"}
        js = patcher.build_main_world_hook_js(tr_sample, mkt_sample)
        self.assertIn("__AGY_TR_FETCH_HOOKED__", js)
        self.assertIn("MARKETPLACE_SCOPE", js)
        self.assertIn("SKIP_SELECTOR", js)
        self.assertIn("Expand table", js)
        self.assertIn("Open Canvas", js)
        self.assertIn(json.dumps("Tabloyu genişlet", ensure_ascii=True), js)
        self.assertIn(json.dumps("Tuvali Aç", ensure_ascii=True), js)

    def test_patch_desktop_js_files_all_six_without_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            asar_path = os.path.join(tmpdir, "app.asar")
            build_test_asar(asar_path, make_synthetic_desktop_files("2.43.0"))
            tr_sample = {"1": {"en": "Save", "tr": "Kaydet"}}
            mkt_sample = {"Plugins": "Eklentiler"}

            replacements, applied, warnings = patcher.patch_desktop_js_files(
                asar_path, tr_sample, mkt_sample
            )
            self.assertEqual(warnings, [], f"Beklenmeyen uyarılar: {warnings}")
            expected_files = {
                "dist/main.js",
                "dist/preload.js",
                "dist/updater.js",
                "dist/tray.js",
                "dist/computer/desktopTrayController.js",
                "dist/menu.js",
            }
            self.assertEqual(set(replacements.keys()), expected_files)
            self.assertEqual(len(applied), 6)

    def test_apply_idempotent_restore_and_update_safety(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            desktop_dir = os.path.join(tmpdir, "Desktop")
            backup_dir = os.path.join(tmpdir, "backups")
            asar_path = os.path.join(desktop_dir, "resources", "app.asar")
            build_test_asar(
                asar_path,
                make_synthetic_desktop_files("2.43.0"),
                unpacked_files={"native/test.node": 42},
            )
            orig_sha = patcher.sha256_file(asar_path)
            state: dict[str, object] = {}
            tr_sample = {"1": {"en": "Save", "tr": "Kaydet"}}
            mkt_sample = {"Plugins": "Eklentiler"}

            buf = io.StringIO()
            with redirect_stdout(buf):
                patcher.apply_desktop(
                    desktop_dir, backup_dir, state, tr_sample, mkt_sample
                )
            self.assertTrue(patcher.is_asar_patched(asar_path))
            self.assertEqual(patcher.get_desktop_version(desktop_dir), "2.43.0")
            first_patched_sha = patcher.sha256_file(asar_path)

            # Tekrar uygulama (idempotent, yedekten temiz oluşturma)
            with redirect_stdout(io.StringIO()):
                patcher.apply_desktop(
                    desktop_dir, backup_dir, state, tr_sample, mkt_sample
                )
            self.assertTrue(patcher.is_asar_patched(asar_path))
            self.assertEqual(patcher.sha256_file(asar_path), first_patched_sha)

            # Orijinaline dönüş
            with redirect_stdout(io.StringIO()):
                patcher.restore_desktop(desktop_dir, backup_dir, state, force=False)
            self.assertFalse(patcher.is_asar_patched(asar_path))
            self.assertEqual(patcher.sha256_file(asar_path), orig_sha)

            # Güncelleme güvenlik kilidi: daha yeni orijinal sürümün üzerine yazılmamalı
            build_test_asar(asar_path, make_synthetic_desktop_files("2.44.0"))
            newer_sha = patcher.sha256_file(asar_path)
            with redirect_stdout(io.StringIO()):
                patcher.restore_desktop(desktop_dir, backup_dir, state, force=False)
            self.assertEqual(patcher.sha256_file(asar_path), newer_sha)
            self.assertEqual(patcher.get_desktop_version(desktop_dir), "2.44.0")


class TestIdePatchAndRestore(unittest.TestCase):
    def test_ide_apply_skip_mismatch_restore_and_update_safety(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            ide_dir = os.path.join(tmpdir, "IDE")
            backup_dir = os.path.join(tmpdir, "backups")
            app_dir = os.path.join(ide_dir, "resources", "app")
            out_dir = os.path.join(app_dir, "out")
            os.makedirs(out_dir, exist_ok=True)

            patcher.save_json(
                os.path.join(app_dir, "product.json"), {"ideVersion": "2.10.0"}
            )
            keys = [
                ["vs/mod/antigravity", ["k.override", "k.mismatch"]],
                ["vs/mod/core", ["k.vscode", "k.untranslated"]],
            ]
            orig_msgs = [
                "Open {0}",
                "Delete {0} items from {1}",
                "Save File",
                "Keep English",
            ]
            msgs_path = os.path.join(out_dir, "nls.messages.json")
            main_js_path = os.path.join(out_dir, "main.js")
            patcher.save_json(os.path.join(out_dir, "nls.keys.json"), keys, indent=None)
            patcher.save_json(msgs_path, orig_msgs, indent=None)
            orig_main_js = (
                'import{session as $P}from"electron";'
                "$P.defaultSession.webRequest.onBeforeRequest((m,g)=>{return g({cancel:!1})});\n"
            )
            with open(main_js_path, "w", encoding="utf-8") as mf:
                mf.write(orig_main_js)
            orig_sha = patcher.sha256_file(msgs_path)
            orig_main_sha = patcher.sha256_file(main_js_path)

            ide_overrides = {
                "vs/mod/antigravity": {
                    "k.override": {"en": "Open {0}", "tr": "{0} Öğesini Aç"},
                    "k.mismatch": {"en": "Delete {0} items from {1}", "tr": "Sil {0}"},
                }
            }
            tr_sample = {"1": {"en": "No Project", "tr": "Proje Yok"}}
            mkt_sample = {"Plugins": "Eklentiler"}
            mock_vs_pack = {
                "vs/mod/core": {"k.vscode": "Dosyayı Kaydet"},
            }
            state: dict[str, object] = {}

            with mock.patch.object(
                patcher, "find_vscode_tr_pack", return_value=("mock/main.i18n.json", mock_vs_pack)
            ), redirect_stdout(io.StringIO()):
                patcher.apply_ide(
                    ide_dir, backup_dir, state, ide_overrides, tr_sample, mkt_sample
                )

            patched_msgs = patcher.load_json(msgs_path)
            self.assertEqual(
                patched_msgs,
                [
                    "{0} Öğesini Aç",
                    "Delete {0} items from {1}",  # placeholder uyuşmazlığında atlandı
                    "Dosyayı Kaydet",
                    "Keep English",
                ],
            )
            self.assertEqual(patcher.get_ide_version(ide_dir), "2.10.0")

            with open(main_js_path, "r", encoding="utf-8") as mf:
                patched_main_js = mf.read()
            self.assertIn(patcher.PATCH_MARKER, patched_main_js)
            self.assertIn('redirectURL:m.url.replace("/i18n/en.json","/i18n/tr.json")', patched_main_js)
            self.assertIn("session-created", patched_main_js)
            first_main_patched_sha = patcher.sha256_file(main_js_path)

            # Tekrar uygulama (idempotent, yedekten temiz oluşturma)
            with mock.patch.object(
                patcher, "find_vscode_tr_pack", return_value=("mock/main.i18n.json", mock_vs_pack)
            ), redirect_stdout(io.StringIO()):
                patcher.apply_ide(
                    ide_dir, backup_dir, state, ide_overrides, tr_sample, mkt_sample
                )
            self.assertEqual(patcher.sha256_file(main_js_path), first_main_patched_sha)

            # Geri yükleme
            with redirect_stdout(io.StringIO()):
                patcher.restore_ide(ide_dir, backup_dir, state, force=False)
            self.assertEqual(patcher.sha256_file(msgs_path), orig_sha)
            self.assertEqual(patcher.sha256_file(main_js_path), orig_main_sha)

            # Güncelleme güvenlik kilidi: dışarıdan değişen dosya üzerine yazılmamalı
            newer_msgs = ["New v2.11 string", "B", "C", "D"]
            patcher.save_json(msgs_path, newer_msgs, indent=None)
            newer_sha = patcher.sha256_file(msgs_path)
            newer_main_js = "// newer IDE v2.11 main.js\n"
            with open(main_js_path, "w", encoding="utf-8") as mf:
                mf.write(newer_main_js)
            newer_main_sha = patcher.sha256_file(main_js_path)
            with redirect_stdout(io.StringIO()):
                patcher.restore_ide(ide_dir, backup_dir, state, force=False)
            self.assertEqual(patcher.sha256_file(msgs_path), newer_sha)
            self.assertEqual(patcher.sha256_file(main_js_path), newer_main_sha)


class TestRepoFiles(unittest.TestCase):
    def test_batch_launchers_exist_and_reference_patcher(self) -> None:
        for bat_name in ("Türkçeyama.bat", "Orijinalinedön.bat"):
            bat_path = os.path.join(REPO_ROOT, bat_name)
            self.assertTrue(os.path.isfile(bat_path), f"Eksik dosya: {bat_name}")
            with open(bat_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            self.assertIn("patcher.py", content, f"{bat_name} içinde patcher.py referansı yok")

    def test_optional_gemini_rule_exists(self) -> None:
        rule_path = os.path.join(REPO_ROOT, "rules", "GEMINI.md")
        self.assertTrue(os.path.isfile(rule_path), "Eksik dosya: rules/GEMINI.md")
        with open(rule_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
        self.assertTrue(content, "rules/GEMINI.md boş")


if __name__ == "__main__":
    unittest.main()
