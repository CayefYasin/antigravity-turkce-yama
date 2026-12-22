"""Google Antigravity (Desktop & IDE) Türkçe Yama Uygulayıcı ve Geri Yükleyici.

Yalnızca yerel kaynakları kullanır (dış ağ erişimi yok).
- Antigravity Desktop: resources/app.asar içindeki Electron ana/preload/menü/tepsi
  dosyalarını günceller ve yerleşik language_server.exe i18n/tr.json kataloğunu
  tr_overrides.json ek çevirileriyle birleştirerek etkinleştirir.
- Antigravity IDE: resources/app/out/nls.messages.json dosyasını VS Code Türkçe
  dil paketi ve ide_tr_overrides.json ile yerelleştirir.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from typing import Any

# Türkçe kullanıcı adları / konsol kod sayfaları için UTF-8 zorunlu kıl
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PATCH_MARKER = "/* __ANTIGRAVITY_TR_PATCH_V1__ */"
ASAR_BLOCK_SIZE = 4 * 1024 * 1024  # 4 MiB


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def compute_asar_integrity(data: bytes) -> dict[str, Any]:
    file_hash = sha256_bytes(data)
    if not data:
        blocks = [file_hash]
    else:
        blocks = [
            sha256_bytes(data[i : i + ASAR_BLOCK_SIZE])
            for i in range(0, len(data), ASAR_BLOCK_SIZE)
        ]
    return {
        "algorithm": "SHA256",
        "hash": file_hash,
        "blockSize": ASAR_BLOCK_SIZE,
        "blocks": blocks,
    }


def read_asar_header(asar_path: str) -> tuple[dict[str, Any], int]:
    with open(asar_path, "rb") as f:
        hdr = f.read(16)
        if len(hdr) < 16:
            raise ValueError(f"Geçersiz ASAR dosyası (çok kısa): {asar_path}")
        _p1, header_size, _p2, json_len = struct.unpack("<IIII", hdr)
        json_bytes = f.read(json_len)
        header = json.loads(json_bytes.decode("utf-8"))
        data_offset = 8 + header_size
        return header, data_offset


def walk_asar_files(
    node: dict[str, Any], prefix: str = ""
) -> list[tuple[str, dict[str, Any]]]:
    items: list[tuple[str, dict[str, Any]]] = []
    for name, child in node.get("files", {}).items():
        rel = f"{prefix}/{name}" if prefix else name
        if "files" in child:
            items.extend(walk_asar_files(child, rel))
        else:
            items.append((rel, child))
    return items


def read_asar_entry(
    asar_file, header: dict[str, Any], data_offset: int, rel_path: str
) -> bytes:
    node = header
    for part in rel_path.split("/"):
        files = node.get("files", {})
        if part not in files:
            raise KeyError(f"ASAR içinde bulunamadı: {rel_path}")
        node = files[part]
    if node.get("unpacked"):
        raise ValueError(f"ASAR girişi unpacked, arşiv içinde değil: {rel_path}")
    asar_file.seek(data_offset + int(node["offset"]))
    return asar_file.read(int(node["size"]))


def repack_asar(
    src_asar: str, dst_asar: str, replacements: dict[str, bytes]
) -> None:
    """Saf Python ile ASAR arşivini yeniden paketler ve SHA-256 bütünlüğünü günceller."""
    src_header, src_data_offset = read_asar_header(src_asar)
    new_header = copy.deepcopy(src_header)

    packed_entries: list[tuple[str, dict[str, Any], bool]] = []

    def collect(node: dict[str, Any], prefix: str = "") -> None:
        for name, child in node.get("files", {}).items():
            rel = f"{prefix}/{name}" if prefix else name
            if "files" in child:
                collect(child, rel)
            elif child.get("unpacked"):
                # Unpacked girişler arşiv gövdesine yazılmaz, üst verisi korunur
                continue
            elif "link" in child:
                continue
            else:
                packed_entries.append((rel, child, rel in replacements))

    collect(new_header)

    # Gövde ofsetlerini ve bütünlük özetlerini hesapla
    cur_offset = 0
    for rel, meta, is_replaced in packed_entries:
        if is_replaced:
            data = replacements[rel]
            meta["size"] = len(data)
            meta["offset"] = str(cur_offset)
            meta["integrity"] = compute_asar_integrity(data)
        else:
            meta["offset"] = str(cur_offset)
        cur_offset += int(meta["size"])

    json_bytes = json.dumps(
        new_header, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    pad = (4 - (len(json_bytes) % 4)) % 4
    p2 = 4 + len(json_bytes) + pad
    header_size = 4 + p2
    pickle_hdr = struct.pack("<IIII", 4, header_size, p2, len(json_bytes))

    tmp_path = dst_asar + ".tmp"
    with open(src_asar, "rb") as src_f, open(tmp_path, "wb") as out_f:
        out_f.write(pickle_hdr)
        out_f.write(json_bytes)
        if pad:
            out_f.write(b"\x00" * pad)

        for rel, meta, is_replaced in packed_entries:
            if is_replaced:
                out_f.write(replacements[rel])
            else:
                # Kaynak ASAR'dan orijinal ofsetten akışla oku
                src_node = src_header
                for part in rel.split("/"):
                    src_node = src_node["files"][part]
                src_f.seek(src_data_offset + int(src_node["offset"]))
                remaining = int(src_node["size"])
                while remaining > 0:
                    chunk = src_f.read(min(1024 * 1024, remaining))
                    if not chunk:
                        raise IOError(f"ASAR okuma hatası: {rel}")
                    out_f.write(chunk)
                    remaining -= len(chunk)

    # Yazılan ASAR başlığını ve değiştirilen dosyaları doğrula
    verify_hdr, verify_offset = read_asar_header(tmp_path)
    with open(tmp_path, "rb") as vf:
        for rel in replacements:
            data = read_asar_entry(vf, verify_hdr, verify_offset, rel)
            if data != replacements[rel]:
                os.remove(tmp_path)
                raise IOError(f"ASAR doğrulama başarısız: {rel}")

    os.replace(tmp_path, dst_asar)


def check_running_processes(target: str) -> list[str]:
    targets: list[str] = []
    if target in ("all", "desktop"):
        targets.append("Antigravity.exe")
    if target in ("all", "ide"):
        targets.append("Antigravity IDE.exe")

    running: list[str] = []
    for exe in targets:
        try:
            res = subprocess.run(
                ["tasklist", "/NH", "/FO", "CSV", "/FI", f"IMAGENAME eq {exe}"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if f'"{exe.lower()}"' in res.stdout.lower():
                running.append(exe)
        except OSError:
            pass
    return running


def load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: Any, indent: int | None = 2) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        if indent is None:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(data, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


def build_main_world_hook_js(
    tr_overrides: dict[str, dict[str, str]],
    marketplace_tr: dict[str, str] | None = None,
) -> str:
    """Renderer (Hub) ana dünyasında çalışan güvenli fetch + dil + kapsam kilitli Pazar Yeri kancası üretir."""
    by_id: dict[str, list[str]] = {}
    by_en: dict[str, str] = {}
    for msg_id, entry in tr_overrides.items():
        en_msg = entry["en"]
        tr_msg = entry["tr"]
        by_id[msg_id] = [en_msg, tr_msg]
        by_en.setdefault(en_msg, tr_msg)

    payload_json = json.dumps(
        {"byId": by_id, "byEn": by_en},
        ensure_ascii=True,
        separators=(",", ":"),
    )
    mkt_json = json.dumps(
        marketplace_tr or {},
        ensure_ascii=True,
        separators=(",", ":"),
    )

    hook = f"""(() => {{
  if (window.__AGY_TR_FETCH_HOOKED__) return;
  window.__AGY_TR_FETCH_HOOKED__ = true;
  const DATA = {payload_json};
  const MARKETPLACE_TR = {mkt_json};
  const forceTrLocale = () => {{
    try {{
      if (document && document.documentElement) {{
        document.documentElement.lang = 'tr';
        document.documentElement.dir = 'ltr';
      }}
    }} catch {{}}
    try {{
      const ch = window.chrome || (window.chrome = {{}});
      const i18n = ch.i18n || (ch.i18n = {{}});
      i18n.getUILanguage = () => 'tr';
    }} catch {{}}
  }};
  forceTrLocale();
  const origFetch = window.fetch ? window.fetch.bind(window) : null;
  if (!origFetch) return;
  window.fetch = async function(input, init) {{
    let targetInput = input;
    let isI18nCatalog = false;
    try {{
      const rawUrl = typeof input === 'string'
        ? input
        : (input && typeof input.url === 'string' ? input.url : '');
      if (rawUrl) {{
        const parsed = new URL(rawUrl, window.location.href);
        const sameOrigin = parsed.origin === window.location.origin;
        if (sameOrigin && (parsed.pathname.endsWith('/i18n/en.json') || parsed.pathname.endsWith('/i18n/tr.json'))) {{
          isI18nCatalog = true;
          if (parsed.pathname.endsWith('/i18n/en.json')) {{
            parsed.pathname = parsed.pathname.slice(0, -'/i18n/en.json'.length) + '/i18n/tr.json';
            const rewritten = parsed.toString();
            targetInput = (typeof Request !== 'undefined' && input instanceof Request)
              ? new Request(rewritten, input)
              : rewritten;
          }}
        }}
      }}
    }} catch {{}}
    const resp = await origFetch(targetInput, init);
    if (!isI18nCatalog || !resp || !resp.ok) {{
      return resp;
    }}
    try {{
      const catalog = await resp.clone().json();
      if (catalog && typeof catalog === 'object' && !Array.isArray(catalog)) {{
        for (const [id, entry] of Object.entries(catalog)) {{
          if (!entry || typeof entry.message !== 'string') continue;
          const exact = DATA.byId[id];
          if (exact && entry.message === exact[0]) {{
            entry.message = exact[1];
          }} else {{
            const fallbackTr = DATA.byEn[entry.message];
            if (typeof fallbackTr === 'string') {{
              entry.message = fallbackTr;
            }}
          }}
        }}
        forceTrLocale();
        queueMicrotask(forceTrLocale);
        return new Response(JSON.stringify(catalog), {{
          status: 200,
          statusText: 'OK',
          headers: {{ 'Content-Type': 'application/json; charset=utf-8' }}
        }});
      }}
    }} catch {{}}
    return resp;
  }};
  const DOM_TR_MAP = {{
    'Knowledge Work': 'Bilgi \\u00c7al\\u0131\\u015fmas\\u0131',
    'Simplified interface for research, writing, and everyday tasks.': 'Ara\\u015ft\\u0131rma, yazma ve g\\u00fcnl\\u00fck g\\u00f6revler i\\u00e7in sadele\\u015ftirilmi\\u015f aray\\u00fcz.',
    'Software Engineering': 'Yaz\\u0131l\\u0131m M\\u00fchendisli\\u011fi',
    'Full interface for coding, developer tools, and managing agents.': 'Kodlama, geli\\u015ftirici ara\\u00e7lar\\u0131 ve ajan y\\u00f6netimi i\\u00e7in tam aray\\u00fcz.',
  }};
  const SKIP_SELECTOR = 'pre,code,textarea,input,script,style,[contenteditable="true"]';
  const MARKETPLACE_SCOPE = '[data-testid="customizations-marketplace"],[data-testid="customizations-installed"],[data-testid="plugin-detail"],[data-testid="bundle-detail"],[data-testid="project-customizations-content"],[data-testid="workspace-customizations-view"]';
  const translateTextNode = (node) => {{
    try {{
      if (!node || node.nodeType !== 3 || !node.nodeValue) return;
      const raw = node.nodeValue;
      const trimmed = raw.trim();
      if (!trimmed) return;
      const parent = node.parentElement;
      if (parent && typeof parent.closest === 'function' && parent.closest(SKIP_SELECTOR)) return;
      let mapped = DOM_TR_MAP[trimmed];
      let fromMarketplace = false;
      if (!mapped && parent && typeof parent.closest === 'function' && parent.closest(MARKETPLACE_SCOPE)) {{
        mapped = MARKETPLACE_TR[trimmed];
        fromMarketplace = !!mapped;
      }}
      if (!mapped) return;
      node.nodeValue = raw.replace(trimmed, mapped);
      if (fromMarketplace && parent && typeof parent.getAttribute === 'function' && typeof parent.setAttribute === 'function') {{
        if (!parent.getAttribute('title')) {{
          parent.setAttribute('title', trimmed);
        }}
      }}
    }} catch {{}}
  }};
  const scanDomTree = (root) => {{
    try {{
      if (!root) return;
      if (root.nodeType === 3) {{ translateTextNode(root); return; }}
      if (typeof document === 'undefined' || typeof document.createTreeWalker !== 'function') return;
      const walker = document.createTreeWalker(root, 4);
      let cur;
      while ((cur = walker.nextNode())) translateTextNode(cur);
    }} catch {{}}
  }};
  const startDomTranslator = () => {{
    try {{
      if (typeof document === 'undefined' || !document.body) return;
      scanDomTree(document.body);
      if (typeof MutationObserver === 'function') {{
        const obs = new MutationObserver((mutations) => {{
          for (const m of mutations) {{
            if (m.type === 'characterData') {{
              translateTextNode(m.target);
            }} else if (m.addedNodes) {{
              for (const n of m.addedNodes) scanDomTree(n);
            }}
          }}
        }});
        obs.observe(document.body, {{ childList: true, subtree: true, characterData: true }});
      }}
    }} catch {{}}
  }};
  if (typeof document !== 'undefined') {{
    if (document.readyState === 'loading') {{
      document.addEventListener('DOMContentLoaded', startDomTranslator, {{ once: true }});
    }} else {{
      startDomTranslator();
    }}
  }}
}})();"""
    return hook


def replace_once(text: str, old: str, new: str, label: str, warnings: list[str]) -> str:
    if old in text:
        return text.replace(old, new, 1)
    warnings.append(f"Beklenen kod parçası bulunamadı ({label})")
    return text


def patch_desktop_js_files(
    asar_path: str,
    tr_overrides: dict[str, dict[str, str]],
    marketplace_tr: dict[str, str] | None = None,
) -> tuple[dict[str, bytes], list[str], list[str]]:
    """app.asar içindeki ilgili dist/*.js dosyalarını bellek üzerinde yamalar."""
    header, data_offset = read_asar_header(asar_path)
    warnings: list[str] = []
    applied: list[str] = []
    replacements: dict[str, bytes] = {}

    with open(asar_path, "rb") as f:
        main_js = read_asar_entry(f, header, data_offset, "dist/main.js").decode("utf-8")
        preload_js = read_asar_entry(f, header, data_offset, "dist/preload.js").decode("utf-8")
        menu_js = read_asar_entry(f, header, data_offset, "dist/menu.js").decode("utf-8")
        tray_js = read_asar_entry(f, header, data_offset, "dist/tray.js").decode("utf-8")
        updater_js = read_asar_entry(f, header, data_offset, "dist/updater.js").decode("utf-8")
        dtc_js = read_asar_entry(
            f, header, data_offset, "dist/computer/desktopTrayController.js"
        ).decode("utf-8")

    # 1. dist/main.js: Ağ yönlendirme güvenlik ağı + Sistem Tepsisi (Tray) etiketleri
    hook_anchor = "(0, customScheme_1.registerCustomSchemeHandlers)();"
    hook_code = (
        hook_anchor
        + "\n    "
        + PATCH_MARKER
        + "\n    electron_1.session.defaultSession.webRequest.onBeforeRequest("
        + "{ urls: ['http://127.0.0.1:*/i18n/en.json*', 'http://localhost:*/i18n/en.json*'] }, "
        + "(details, callback) => { callback({ redirectURL: details.url.replace('/i18n/en.json', '/i18n/tr.json') }); });"
    )
    main_js_new = replace_once(main_js, hook_anchor, hook_code, "dist/main.js:webRequest", warnings)
    main_js_new = replace_once(
        main_js_new,
        "label: 'No agents running',",
        "label: 'Çalışan ajan yok',",
        "dist/main.js:tray-no-agents",
        warnings,
    )
    main_js_new = replace_once(
        main_js_new,
        "label: `Open ${electron_1.app.getName()}`,",
        "label: `${electron_1.app.getName()} Uygulamasını Aç`,",
        "dist/main.js:tray-open",
        warnings,
    )
    main_js_new = replace_once(
        main_js_new,
        "label: 'Quit',",
        "label: 'Çıkış',",
        "dist/main.js:tray-quit",
        warnings,
    )
    if main_js_new != main_js:
        replacements["dist/main.js"] = main_js_new.encode("utf-8")
        applied.append("dist/main.js (ağ yönlendirmesi + tepsi menüsü)")

    # 2. dist/preload.js: Ana dünya fetch + tr_overrides.json + marketplace_tr.json + lang='tr' enjeksiyonu
    mkt_dict = marketplace_tr or {}
    main_world_js = build_main_world_hook_js(tr_overrides, mkt_dict)
    preload_patch = (
        f"\n{PATCH_MARKER}\n"
        + "try {\n"
        + f"    void Promise.resolve(electron_1.webFrame?.executeJavaScript?.({json.dumps(main_world_js)})).catch(() => {{}});\n"
        + "} catch {}\n"
    )
    replacements["dist/preload.js"] = (preload_js + preload_patch).encode("utf-8")
    applied.append(
        f"dist/preload.js (i18n fetch kancası + {len(tr_overrides)} ek çeviri + {len(mkt_dict)} Pazar Yeri/beceri çevirisi)"
    )

    # 3. dist/updater.js: Güncelleme menüsü durumları
    upd_new = updater_js
    for old_s, new_s, lbl in [
        ('MenuUpdateStep["CheckForUpdates"] = "Check for Updates";', 'MenuUpdateStep["CheckForUpdates"] = "Güncellemeleri Kontrol Et";', "updater:CheckForUpdates"),
        ('MenuUpdateStep["CheckingForUpdates"] = "Checking for Updates...";', 'MenuUpdateStep["CheckingForUpdates"] = "Güncellemeler Kontrol Ediliyor...";', "updater:CheckingForUpdates"),
        ('MenuUpdateStep["DownloadingUpdate"] = "Downloading Update...";', 'MenuUpdateStep["DownloadingUpdate"] = "Güncelleme İndiriliyor...";', "updater:DownloadingUpdate"),
        ('MenuUpdateStep["RestartToUpdate"] = "Restart to Update";', 'MenuUpdateStep["RestartToUpdate"] = "Güncellemek İçin Yeniden Başlat";', "updater:RestartToUpdate"),
        ("title: 'Check for Updates',", "title: 'Güncellemeleri Kontrol Et',", "updater:dialog-title"),
        ("message: 'No updates available',", "message: 'Güncelleme yok',", "updater:no-updates"),
    ]:
        upd_new = replace_once(upd_new, old_s, new_s, lbl, warnings)
    if upd_new != updater_js:
        replacements["dist/updater.js"] = upd_new.encode("utf-8")
        applied.append("dist/updater.js (güncelleme mesajları)")

    # 4. dist/tray.js: Çalışan ajan sayacı
    tray_old = (
        "function formatRunningAgentsLabel(count) {\n"
        "    return ((count > 0 ? `${count}` : 'No') +\n"
        "        ' agent' +\n"
        "        (count === 1 ? '' : 's') +\n"
        "        ' running');\n"
        "}"
    )
    tray_new_fn = (
        "function formatRunningAgentsLabel(count) {\n"
        "    return count > 0 ? `${count} ajan çalışıyor` : 'Çalışan ajan yok';\n"
        "}"
    )
    tray_new = replace_once(tray_js, tray_old, tray_new_fn, "dist/tray.js:count", warnings)
    if tray_new != tray_js:
        replacements["dist/tray.js"] = tray_new.encode("utf-8")
        applied.append("dist/tray.js (tepsi ajan sayacı)")

    # 5. dist/computer/desktopTrayController.js: Masaüstü ajan tepsi öğeleri
    dtc_new = dtc_js
    for old_s, new_s, lbl in [
        ("label: sanitizeTrayLabel(a.actor.label) || 'Agent',", "label: sanitizeTrayLabel(a.actor.label) || 'Ajan',", "dtc:agent1"),
        ("label: 'Agent',", "label: 'Ajan',", "dtc:agent2"),
        ("items.push({ label: 'Review in Hub', click: () => a.review(r) });", "items.push({ label: \"Hub'da İncele\", click: () => a.review(r) });", "dtc:review"),
        ("label: r.status === 'needs_confirmation' ? 'Deny && Stop' : 'Stop',", "label: r.status === 'needs_confirmation' ? 'Reddet && Durdur' : 'Durdur',", "dtc:stop"),
        ("label: 'Stop all desktop agents',", "label: 'Tüm masaüstü ajanlarını durdur',", "dtc:stop-all"),
    ]:
        dtc_new = replace_once(dtc_new, old_s, new_s, lbl, warnings)
    if dtc_new != dtc_js:
        replacements["dist/computer/desktopTrayController.js"] = dtc_new.encode("utf-8")
        applied.append("dist/computer/desktopTrayController.js")

    # 6. dist/menu.js: Uygulama menüsü ve standart Electron rolleri
    menu_new = menu_js
    for old_s, new_s, lbl in [
        ("label: item.label || 'Toggle Developer Tools',", "label: 'Geliştirici Araçlarını Aç/Kapat',", "menu:devtools"),
        ("label: item.label || 'Actual Size',", "label: 'Gerçek Boyut',", "menu:actual-size"),
        ("label: item.label || 'Zoom In',", "label: 'Yakınlaştır',", "menu:zoom-in-1"),
        ("label: 'Zoom In',", "label: 'Yakınlaştır',", "menu:zoom-in-2"),
        ("label: item.label || 'Zoom Out',", "label: 'Uzaklaştır',", "menu:zoom-out"),
        ("label: 'New Window',", "label: 'Yeni Pencere',", "menu:new-window"),
        ("label: 'Docs',", "label: 'Belgeler',", "menu:docs"),
        ("return { label: 'Connect to WSL', submenu };", "return { label: \"WSL'ye Bağlan\", submenu };", "menu:wsl-connect"),
        ("return { label: 'Reopen Locally', click: () => relaunchWithWslDistro('') };", "return { label: 'Yerel Olarak Yeniden Aç', click: () => relaunchWithWslDistro('') };", "menu:wsl-reopen"),
    ]:
        menu_new = replace_once(menu_new, old_s, new_s, lbl, warnings)

    menu_new = replace_once(
        menu_new,
        "const submenuItem = appMenu.items.find((item) => item.label === submenuLabel);",
        "const aliases = { File: 'Dosya', Edit: 'Düzen', View: 'Görünüm', Window: 'Pencere', Help: 'Yardım' };\n"
        "    const submenuItem = appMenu.items.find((item) => item.label === submenuLabel || item.label === aliases[submenuLabel]);",
        "menu:addItemToSubmenu",
        warnings,
    )
    menu_new = replace_once(
        menu_new,
        "    // Re-apply the menu so the change takes effect.\n    electron_1.Menu.setApplicationMenu(menu);",
        "    translateMenuTreeTr(menu);\n    // Re-apply the menu so the change takes effect.\n    electron_1.Menu.setApplicationMenu(menu);",
        "menu:setup-apply",
        warnings,
    )
    menu_new = replace_once(
        menu_new,
        "    electron_1.Menu.setApplicationMenu(menu);\n}\n/** Relaunches",
        "    translateMenuTreeTr(menu);\n    electron_1.Menu.setApplicationMenu(menu);\n}\n/** Relaunches",
        "menu:wsl-apply",
        warnings,
    )
    menu_helper = """
const MENU_LABEL_TR_MAP = {
    'File': 'Dosya',
    'Edit': 'Düzen',
    'View': 'Görünüm',
    'Window': 'Pencere',
    'Help': 'Yardım',
    'Undo': 'Geri Al',
    'Redo': 'Yinele',
    'Cut': 'Kes',
    'Copy': 'Kopyala',
    'Paste': 'Yapıştır',
    'Paste and Match Style': 'Stili Eşleştirerek Yapıştır',
    'Delete': 'Sil',
    'Select All': 'Tümünü Seç',
    'Reload': 'Yeniden Yükle',
    'Force Reload': 'Zorla Yeniden Yükle',
    'Toggle Developer Tools': 'Geliştirici Araçlarını Aç/Kapat',
    'Actual Size': 'Gerçek Boyut',
    'Zoom In': 'Yakınlaştır',
    'Zoom Out': 'Uzaklaştır',
    'Toggle Full Screen': 'Tam Ekranı Aç/Kapat',
    'Minimize': 'Küçült',
    'Zoom': 'Yakınlaştır',
    'Close': 'Kapat',
    'Close Window': 'Pencereyi Kapat',
    'Quit': 'Çıkış',
    'Exit': 'Çıkış',
    'Learn More': 'Daha Fazla Bilgi',
    'Speech': 'Konuşma',
    'Start Speaking': 'Konuşmayı Başlat',
    'Stop Speaking': 'Konuşmayı Durdur',
    'Bring All to Front': 'Tümünü Öne Getir',
    'Services': 'Hizmetler',
};
function translateMenuTreeTr(menu) {
    if (!menu || !Array.isArray(menu.items)) return;
    for (const item of menu.items) {
        if (item && typeof item.label === 'string') {
            const clean = item.label.replace(/^&/, '');
            if (MENU_LABEL_TR_MAP[clean]) {
                item.label = MENU_LABEL_TR_MAP[clean];
            }
        }
        if (item && item.submenu) {
            translateMenuTreeTr(item.submenu);
        }
    }
}
"""
    menu_new = menu_new + "\n" + menu_helper
    if menu_new != menu_js:
        replacements["dist/menu.js"] = menu_new.encode("utf-8")
        applied.append("dist/menu.js (uygulama menüsü)")

    return replacements, applied, warnings


def is_asar_patched(asar_path: str) -> bool:
    header, data_offset = read_asar_header(asar_path)
    with open(asar_path, "rb") as f:
        preload = read_asar_entry(f, header, data_offset, "dist/preload.js").decode(
            "utf-8", errors="replace"
        )
    return PATCH_MARKER in preload


def get_desktop_version(desktop_dir: str) -> str:
    asar_path = os.path.join(desktop_dir, "resources", "app.asar")
    if os.path.isfile(asar_path):
        try:
            header, data_offset = read_asar_header(asar_path)
            with open(asar_path, "rb") as f:
                pkg = json.loads(
                    read_asar_entry(f, header, data_offset, "package.json").decode("utf-8")
                )
            if pkg.get("version"):
                return str(pkg["version"])
        except Exception:
            pass
    ver_file = os.path.join(desktop_dir, "version")
    if os.path.isfile(ver_file):
        with open(ver_file, "r", encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    return "unknown"


def get_ide_version(ide_dir: str) -> str:
    prod_file = os.path.join(ide_dir, "resources", "app", "product.json")
    if os.path.isfile(prod_file):
        try:
            prod = load_json(prod_file)
            return str(prod.get("ideVersion") or prod.get("version") or "unknown")
        except Exception:
            pass
    return "unknown"


def find_vscode_tr_pack() -> tuple[str | None, dict[str, dict[str, str]]]:
    userprofile = os.environ.get("USERPROFILE", "")
    patterns = [
        os.path.join(userprofile, ".vscode", "extensions", "ms-ceintl.vscode-language-pack-tr-*", "translations", "main.i18n.json"),
        os.path.join(userprofile, ".antigravity-ide", "extensions", "ms-ceintl.vscode-language-pack-tr-*", "translations", "main.i18n.json"),
    ]
    candidates: list[str] = []
    for pat in patterns:
        candidates.extend(glob.glob(pat))
    if not candidates:
        return None, {}
    candidates.sort(reverse=True)
    chosen = candidates[0]
    data = load_json(chosen)
    return chosen, data.get("contents", {})


def placeholders_match(en_text: str, tr_text: str) -> bool:
    return sorted(re.findall(r"\{\d+\}", en_text)) == sorted(
        re.findall(r"\{\d+\}", tr_text)
    )


def apply_desktop(
    desktop_dir: str,
    backup_dir: str,
    state: dict[str, Any],
    tr_overrides: dict[str, dict[str, str]],
    marketplace_tr: dict[str, str] | None = None,
) -> None:
    asar_path = os.path.join(desktop_dir, "resources", "app.asar")
    if not os.path.isfile(asar_path):
        print(f"[Desktop] Bulunamadı, atlanıyor: {asar_path}")
        return

    backup_asar = os.path.join(backup_dir, "desktop", "app.asar.orig")
    os.makedirs(os.path.dirname(backup_asar), exist_ok=True)
    version = get_desktop_version(desktop_dir)

    currently_patched = is_asar_patched(asar_path)
    if not currently_patched:
        # Temiz veya yeni güncellenmiş orijinal kurulum -> yedekle
        shutil.copy2(asar_path, backup_asar)
        orig_sha = sha256_file(backup_asar)
        source_asar = backup_asar
        print(f"[Desktop] Orijinal app.asar yedeklendi (sürüm {version}).")
    else:
        if not os.path.isfile(backup_asar):
            raise RuntimeError(
                "app.asar zaten yamalı görünüyor ancak orijinal yedek bulunamadı! "
                "Güncelleme veya yeniden kurulum sonrası tekrar deneyin."
            )
        if is_asar_patched(backup_asar):
            raise RuntimeError("Yedek app.asar bozuk veya yamalı; işlem durduruldu.")
        orig_sha = state.get("desktop", {}).get("orig_sha256") or sha256_file(backup_asar)
        source_asar = backup_asar
        print(f"[Desktop] Mevcut yama güncelleniyor (orijinal yedekten yeniden oluşturuluyor, sürüm {version}).")

    replacements, applied, warnings = patch_desktop_js_files(source_asar, tr_overrides, marketplace_tr)
    repack_asar(source_asar, asar_path, replacements)
    patched_sha = sha256_file(asar_path)

    state["desktop"] = {
        "asar_path": asar_path,
        "backup_path": backup_asar,
        "version": version,
        "orig_sha256": orig_sha,
        "patched_sha256": patched_sha,
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
    }

    print("[Desktop] Türkçe yama başarıyla uygulandı:")
    for item in applied:
        print(f"  + {item}")
    for w in warnings:
        print(f"  ! Uyarı: {w}")


def patch_ide_main_js_content(
    main_js: str,
    tr_overrides: dict[str, dict[str, str]],
    marketplace_tr: dict[str, str] | None = None,
) -> tuple[str, list[str]]:
    """IDE out/main.js içine gömülü Ajan Paneli için i18n yönlendirme ve ek çeviri kancasını ekler."""
    warnings: list[str] = []
    pattern = re.compile(
        r"(\.defaultSession\.webRequest\.onBeforeRequest\(\((\w+),(\w+)\)=>\{)"
    )

    def inject_redirect(match: re.Match[str]) -> str:
        prefix, req_var, cb_var = match.group(1), match.group(2), match.group(3)
        return (
            f"{prefix}try{{if(({req_var}.url.startsWith(\"http://127.0.0.1:\")||"
            f"{req_var}.url.startsWith(\"http://localhost:\"))&&"
            f"{req_var}.url.includes(\"/i18n/en.json\")){{"
            f"return {cb_var}({{redirectURL:{req_var}.url.replace(\"/i18n/en.json\",\"/i18n/tr.json\")}});}}}}catch{{}}"
        )

    patched, count = pattern.subn(inject_redirect, main_js, count=1)
    if count == 0:
        warnings.append("Beklenen kod parçası bulunamadı (IDE out/main.js:onBeforeRequest)")

    main_world_js = build_main_world_hook_js(tr_overrides, marketplace_tr or {})
    hook_block = (
        f"\n{PATCH_MARKER}\n"
        'import { app as __agyTrApp, webFrameMain as __agyTrWebFrameMain } from "electron";\n'
        "(() => {\n"
        "  try {\n"
        f"    const __AGY_TR_SCRIPT__ = {json.dumps(main_world_js)};\n"
        '    const __isLocalHubUrl = (u) => typeof u === "string" && (u.startsWith("http://127.0.0.1:") || u.startsWith("http://localhost:"));\n'
        "    const __injectFrame = (frame) => {\n"
        "      try {\n"
        "        if (frame && __isLocalHubUrl(frame.url)) {\n"
        "          Promise.resolve(frame.executeJavaScript(__AGY_TR_SCRIPT__)).catch(() => {});\n"
        "        }\n"
        "      } catch {}\n"
        "    };\n"
        '    __agyTrApp.on("session-created", (sess) => {\n'
        "      try {\n"
        '        sess.webRequest.onBeforeRequest(\n'
        '          { urls: ["http://127.0.0.1:*/i18n/en.json*", "http://localhost:*/i18n/en.json*"] },\n'
        '          (details, callback) => { callback({ redirectURL: details.url.replace("/i18n/en.json", "/i18n/tr.json") }); }\n'
        "        );\n"
        "      } catch {}\n"
        "    });\n"
        '    __agyTrApp.on("web-contents-created", (_ev, wc) => {\n'
        "      try {\n"
        '        wc.on("did-frame-navigate", (_e, url, _code, _status, _isMain, pid, rid) => {\n'
        "          try {\n"
        "            if (__isLocalHubUrl(url)) {\n"
        "              const frame = __agyTrWebFrameMain?.fromId?.(pid, rid);\n"
        "              if (frame) Promise.resolve(frame.executeJavaScript(__AGY_TR_SCRIPT__)).catch(() => {});\n"
        "            }\n"
        "          } catch {}\n"
        "        });\n"
        '        wc.on("did-frame-finish-load", (_e, _isMain, pid, rid) => {\n'
        "          try {\n"
        "            __injectFrame(__agyTrWebFrameMain?.fromId?.(pid, rid));\n"
        "          } catch {}\n"
        "        });\n"
        '        wc.on("dom-ready", () => {\n'
        "          try {\n"
        "            if (__isLocalHubUrl(wc.getURL())) {\n"
        "              Promise.resolve(wc.executeJavaScript(__AGY_TR_SCRIPT__)).catch(() => {});\n"
        "            }\n"
        "          } catch {}\n"
        "        });\n"
        "      } catch {}\n"
        "    });\n"
        "  } catch {}\n"
        "})();\n"
    )
    return patched + hook_block, warnings


def apply_ide(
    ide_dir: str,
    backup_dir: str,
    state: dict[str, Any],
    ide_overrides: dict[str, dict[str, dict[str, str]]],
    tr_overrides: dict[str, dict[str, str]] | None = None,
    marketplace_tr: dict[str, str] | None = None,
) -> None:
    out_dir = os.path.join(ide_dir, "resources", "app", "out")
    keys_path = os.path.join(out_dir, "nls.keys.json")
    msgs_path = os.path.join(out_dir, "nls.messages.json")
    if not (os.path.isfile(keys_path) and os.path.isfile(msgs_path)):
        print(f"[IDE] Antigravity IDE bulunamadı, atlanıyor: {out_dir}")
        return

    backup_msgs = os.path.join(backup_dir, "ide", "nls.messages.json.orig")
    os.makedirs(os.path.dirname(backup_msgs), exist_ok=True)
    ide_version = get_ide_version(ide_dir)

    cur_sha = sha256_file(msgs_path)
    last_patched_sha = state.get("ide", {}).get("patched_sha256")

    if cur_sha != last_patched_sha or not os.path.isfile(backup_msgs):
        shutil.copy2(msgs_path, backup_msgs)
        orig_sha = cur_sha
        print(f"[IDE] Orijinal nls.messages.json yedeklendi (sürüm {ide_version}).")
    else:
        orig_sha = state.get("ide", {}).get("orig_sha256") or sha256_file(backup_msgs)
        print(f"[IDE] Mevcut yama güncelleniyor (orijinal yedekten, sürüm {ide_version}).")

    keys = load_json(keys_path)
    orig_msgs: list[str] = load_json(backup_msgs)
    pack_path, vscode_tr = find_vscode_tr_pack()

    if pack_path:
        print(f"[IDE] VS Code Türkçe dil paketi bulundu: {os.path.basename(os.path.dirname(os.path.dirname(pack_path)))}")
    else:
        print("[IDE] Uyarı: Yerel VS Code Türkçe dil paketi bulunamadı; yalnızca yerleşik Antigravity IDE çevirileri uygulanacak.")

    new_msgs = list(orig_msgs)
    idx = 0
    cnt_vscode = 0
    cnt_override = 0

    for mod, mod_keys in keys:
        ov_mod = ide_overrides.get(mod, {})
        vs_mod = vscode_tr.get(mod, {})
        for k in mod_keys:
            key_name = k if isinstance(k, str) else k.get("key", "")
            orig_val = orig_msgs[idx]
            if key_name in ov_mod:
                tr_val = ov_mod[key_name]["tr"]
                if placeholders_match(orig_val, tr_val):
                    new_msgs[idx] = tr_val
                    cnt_override += 1
            elif key_name in vs_mod and isinstance(vs_mod[key_name], str):
                tr_val = vs_mod[key_name]
                if placeholders_match(orig_val, tr_val):
                    new_msgs[idx] = tr_val
                    cnt_vscode += 1
            idx += 1

    if idx != len(orig_msgs):
        raise RuntimeError(
            f"IDE anahtar/mesaj sayısı uyuşmuyor ({idx} != {len(orig_msgs)})"
        )

    save_json(msgs_path, new_msgs, indent=None)
    patched_sha = sha256_file(msgs_path)

    state["ide"] = {
        "msgs_path": msgs_path,
        "backup_path": backup_msgs,
        "version": ide_version,
        "orig_sha256": orig_sha,
        "patched_sha256": patched_sha,
        "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
    }

    total_tr = cnt_vscode + cnt_override
    pct = (total_tr * 100.0 / len(new_msgs)) if new_msgs else 0.0
    print(
        f"[IDE] Türkçe yama uygulandı: {total_tr}/{len(new_msgs)} metin (%{pct:.1f}) "
        f"[VS Code: {cnt_vscode}, Antigravity özel: {cnt_override}]"
    )

    main_js_path = os.path.join(out_dir, "main.js")
    if os.path.isfile(main_js_path):
        backup_main = os.path.join(backup_dir, "ide", "main.js.orig")
        os.makedirs(os.path.dirname(backup_main), exist_ok=True)
        with open(main_js_path, "r", encoding="utf-8", errors="replace") as f:
            cur_main_text = f.read()
        main_currently_patched = PATCH_MARKER in cur_main_text

        if not main_currently_patched:
            shutil.copy2(main_js_path, backup_main)
            main_orig_sha = sha256_file(backup_main)
            print("[IDE] Orijinal out/main.js yedeklendi.")
        else:
            if not os.path.isfile(backup_main):
                raise RuntimeError(
                    "IDE out/main.js zaten yamalı görünüyor ancak orijinal yedek bulunamadı! "
                    "Güncelleme veya yeniden kurulum sonrası tekrar deneyin."
                )
            with open(backup_main, "r", encoding="utf-8", errors="replace") as bf:
                if PATCH_MARKER in bf.read():
                    raise RuntimeError("Yedek IDE out/main.js bozuk veya yamalı; işlem durduruldu.")
            main_orig_sha = state.get("ide", {}).get("main_orig_sha256") or sha256_file(backup_main)
            print("[IDE] Mevcut out/main.js yaması güncelleniyor (orijinal yedekten).")

        with open(backup_main, "r", encoding="utf-8") as bf:
            orig_main_text = bf.read()
        patched_main_text, main_warnings = patch_ide_main_js_content(
            orig_main_text, tr_overrides or {}, marketplace_tr
        )
        tmp_main = main_js_path + ".tmp"
        with open(tmp_main, "w", encoding="utf-8") as out_f:
            out_f.write(patched_main_text)
        os.replace(tmp_main, main_js_path)
        main_patched_sha = sha256_file(main_js_path)

        state["ide"].update(
            {
                "main_path": main_js_path,
                "main_backup_path": backup_main,
                "main_orig_sha256": main_orig_sha,
                "main_patched_sha256": main_patched_sha,
            }
        )
        print("[IDE] Ajan paneli (out/main.js) i18n yönlendirmesi ve ek çeviriler uygulandı.")
        for w in main_warnings:
            print(f"  ! Uyarı: {w}")


def restore_desktop(
    desktop_dir: str, backup_dir: str, state: dict[str, Any], force: bool = False
) -> None:
    asar_path = os.path.join(desktop_dir, "resources", "app.asar")
    backup_asar = os.path.join(backup_dir, "desktop", "app.asar.orig")
    if not os.path.isfile(asar_path):
        print(f"[Desktop] Kurulum bulunamadı, atlanıyor: {asar_path}")
        return
    if not os.path.isfile(backup_asar):
        print("[Desktop] Yedek app.asar bulunamadı; geri yükleme atlandı.")
        return

    if not force and not is_asar_patched(asar_path):
        print("[Desktop] app.asar zaten orijinal durumda (veya uygulama güncellenmiş); üzerine yazılmadı.")
        return

    tmp = asar_path + ".restore.tmp"
    shutil.copy2(backup_asar, tmp)
    os.replace(tmp, asar_path)
    state.pop("desktop", None)
    print("[Desktop] Orijinal İngilizce app.asar başarıyla geri yüklendi.")


def restore_ide(
    ide_dir: str, backup_dir: str, state: dict[str, Any], force: bool = False
) -> None:
    out_dir = os.path.join(ide_dir, "resources", "app", "out")
    msgs_path = os.path.join(out_dir, "nls.messages.json")
    backup_msgs = os.path.join(backup_dir, "ide", "nls.messages.json.orig")
    if os.path.isfile(msgs_path):
        if os.path.isfile(backup_msgs):
            cur_sha = sha256_file(msgs_path)
            patched_sha = state.get("ide", {}).get("patched_sha256")
            if not force and (not patched_sha or cur_sha != patched_sha):
                print("[IDE] nls.messages.json zaten orijinal durumda veya IDE güncellenmiş; üzerine yazılmadı.")
            else:
                tmp = msgs_path + ".restore.tmp"
                shutil.copy2(backup_msgs, tmp)
                os.replace(tmp, msgs_path)
                print("[IDE] Orijinal İngilizce nls.messages.json başarıyla geri yüklendi.")
        else:
            print("[IDE] Yedek nls.messages.json bulunamadı; geri yükleme atlandı.")
    else:
        print(f"[IDE] Kurulum bulunamadı, atlanıyor: {msgs_path}")

    main_js_path = os.path.join(out_dir, "main.js")
    backup_main = os.path.join(backup_dir, "ide", "main.js.orig")
    if os.path.isfile(main_js_path) and os.path.isfile(backup_main):
        with open(main_js_path, "r", encoding="utf-8", errors="replace") as f:
            has_marker = PATCH_MARKER in f.read()
        cur_main_sha = sha256_file(main_js_path)
        main_patched_sha = state.get("ide", {}).get("main_patched_sha256")
        if not force and not has_marker and (not main_patched_sha or cur_main_sha != main_patched_sha):
            print("[IDE] out/main.js zaten orijinal durumda veya IDE güncellenmiş; üzerine yazılmadı.")
        else:
            tmp_main = main_js_path + ".restore.tmp"
            shutil.copy2(backup_main, tmp_main)
            os.replace(tmp_main, main_js_path)
            print("[IDE] Orijinal out/main.js başarıyla geri yüklendi.")

    state.pop("ide", None)


def show_status(desktop_dir: str, ide_dir: str, state: dict[str, Any]) -> None:
    asar_path = os.path.join(desktop_dir, "resources", "app.asar")
    if os.path.isfile(asar_path):
        patched = is_asar_patched(asar_path)
        ver = get_desktop_version(desktop_dir)
        print(f"[Desktop] Sürüm: {ver} | Durum: {'Türkçe Yamalı' if patched else 'Orijinal'}")
    else:
        print(f"[Desktop] Kurulu değil ({desktop_dir})")

    msgs_path = os.path.join(ide_dir, "resources", "app", "out", "nls.messages.json")
    if os.path.isfile(msgs_path):
        cur_sha = sha256_file(msgs_path)
        patched = cur_sha == state.get("ide", {}).get("patched_sha256")
        ver = get_ide_version(ide_dir)
        print(f"[IDE]     Sürüm: {ver} | Durum: {'Türkçe Yamalı' if patched else 'Orijinal'}")
    else:
        print(f"[IDE]     Kurulu değil ({ide_dir})")


def main() -> int:
    local_appdata = os.environ.get("LOCALAPPDATA", "")
    parser = argparse.ArgumentParser(description="Google Antigravity Türkçe Yama Aracı")
    parser.add_argument("action", choices=["apply", "restore", "status"])
    parser.add_argument("--target", choices=["all", "desktop", "ide"], default="all")
    parser.add_argument(
        "--desktop-dir",
        default=os.path.join(local_appdata, "Programs", "Antigravity"),
    )
    parser.add_argument(
        "--ide-dir",
        default=os.path.join(local_appdata, "Programs", "Antigravity IDE"),
    )
    parser.add_argument(
        "--backup-dir",
        default=os.path.join(SCRIPT_DIR, "backups"),
    )
    parser.add_argument("--no-process-check", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    state_path = os.path.join(args.backup_dir, "state.json")
    state: dict[str, Any] = load_json(state_path) if os.path.isfile(state_path) else {}

    if args.action == "status":
        print("============================================================")
        print("  Google Antigravity (Desktop & IDE) Türkçe Yama Durumu")
        print("============================================================\n")
        show_status(args.desktop_dir, args.ide_dir, state)
        return 0

    if args.action == "apply":
        print("============================================================")
        print("  Google Antigravity (Desktop & IDE) Türkçe Yama Aracı")
        print("============================================================\n")
    elif args.action == "restore":
        print("============================================================")
        print("  Google Antigravity - Orijinal İngilizceye Geri Dönüş")
        print("============================================================\n")

    if not args.no_process_check:
        running = check_running_processes(args.target)
        if running:
            print("============================================================")
            print("HATA: Antigravity şu anda çalışıyor!")
            print(f"Açık işlemler: {', '.join(running)}")
            print("Lütfen önce uygulamayı tamamen kapatıp (sistem tepsisi dahil)")
            print("bu dosyayı tekrar çalıştırın.")
            print("============================================================")
            return 1

    try:
        if args.action == "apply":
            tr_overrides = load_json(os.path.join(SCRIPT_DIR, "tr_overrides.json"))
            ide_overrides = load_json(os.path.join(SCRIPT_DIR, "ide_tr_overrides.json"))
            mkt_path = os.path.join(SCRIPT_DIR, "marketplace_tr.json")
            marketplace_tr = load_json(mkt_path) if os.path.isfile(mkt_path) else {}
            if args.target in ("all", "desktop"):
                apply_desktop(args.desktop_dir, args.backup_dir, state, tr_overrides, marketplace_tr)
            if args.target in ("all", "ide"):
                apply_ide(args.ide_dir, args.backup_dir, state, ide_overrides, tr_overrides, marketplace_tr)
            save_json(state_path, state)
            print("\n[BİLGİ] İşlem başarıyla tamamlandı! Antigravity uygulamasını açabilirsiniz.")
            return 0

        if args.action == "restore":
            if args.target in ("all", "desktop"):
                restore_desktop(args.desktop_dir, args.backup_dir, state, force=args.force)
            if args.target in ("all", "ide"):
                restore_ide(args.ide_dir, args.backup_dir, state, force=args.force)
            save_json(state_path, state)
            print("\n[BİLGİ] Geri yükleme tamamlandı! Antigravity uygulamasını açabilirsiniz.")
            return 0
    except Exception as exc:
        print(f"\n[HATA] İşlem başarısız oldu: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
