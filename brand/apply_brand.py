#!/usr/bin/env python3
"""Apply the kel1.com branding to a clean RustDesk source tree (AGPL-3.0).

Usage: python apply_brand.py <path-to-rustdesk-source>

Every replacement must match exactly the expected number of times, so an
upstream change stops the build instead of producing a half-branded app.
"""
import base64
import json
import os
import re
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ICO_SIZES = [(s, s) for s in (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)]

# click: the other side approves by clicking. both: approval or password.
ACCESS_MODES = {"click": "click", "password": "password", "both": "password-click"}


def load_brand():
    b = json.loads((HERE / "brand.json").read_text(encoding="utf-8-sig"))
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{1,29}", b["app_name"]):
        sys.exit("app_name: English letters, digits, - and _ only, no spaces (2-30 chars).")
    if "rustdesk" in b["app_name"].lower():
        sys.exit("app_name must be your own name and not contain 'RustDesk'.")
    for key in ("description", "company", "website"):
        if not b[key] or re.search(r"[\"'\\$\r\n]", b[key]):
            sys.exit(f"{key}: must not be empty or contain quotes, backslash or $.")
    if not b["website"].startswith("https://"):
        sys.exit("website must start with https://")
    if b.get("access_mode", "click") not in ACCESS_MODES:
        sys.exit("access_mode must be click, password or both.")
    if not isinstance(b.get("numeric_password", True), bool):
        sys.exit("numeric_password must be true or false (without quotes).")
    host, key = b.get("server_host", ""), b.get("server_key", "")
    if bool(host) != bool(key):
        sys.exit("server_host and server_key must be filled in together, or both left empty.")
    if host:
        if not re.fullmatch(r"[A-Za-z0-9.-]+(:\d{1,5})?", host):
            sys.exit("server_host: a domain or IP address, without https://")
        try:
            valid = len(base64.b64decode(key, validate=True)) == 32
        except ValueError:
            valid = False
        if not valid:
            sys.exit("server_key: paste the full content of id_ed25519.pub")
    return b


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = Path(sys.argv[1]).resolve()
    b = load_brand()
    name, site = b["app_name"], b["website"]
    repo = os.environ.get("GITHUB_REPOSITORY")
    source = f"https://github.com/{repo}" if repo else site

    def sub(rel, old, new, count=1):
        path = root / rel
        text = path.read_bytes().decode("utf-8")
        if "\r\n" in text:  # Git on Windows checks files out with CRLF
            old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
        found = text.count(old)
        if found != count:
            sys.exit(f"{rel}: expected {count} x {old!r}, found {found}")
        path.write_bytes(text.replace(old, new).encode("utf-8"))

    # Name used by the window, tray, service, installer and shortcuts.
    cfg = "libs/hbb_common/src/config.rs"
    sub(cfg, 'RwLock::new("RustDesk".to_owned())', f'RwLock::new("{name}".to_owned())')
    if b.get("server_host"):
        sub(cfg, '&["rs-ny.rustdesk.com"]', f'&["{b["server_host"]}"]')
        sub(cfg, "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=", b["server_key"])

    # Defaults only: each computer can still change them under Settings > Security.
    mode = ACCESS_MODES[b.get("access_mode", "click")]
    numeric = "Y" if b.get("numeric_password", True) else "N"
    settings = "pub static ref DEFAULT_SETTINGS: RwLock<HashMap<String, String>> = "
    sub(cfg, settings + "Default::default();", settings + f"""RwLock::new(HashMap::from([
        ("approve-mode".to_owned(), "{mode}".to_owned()),
        ("allow-numeric-one-time-password".to_owned(), "{numeric}".to_owned()),
    ]));""")

    # Windows file properties. The original copyright stays, as the license requires.
    copy_old = "Purslane Tech Pte. Ltd. All rights reserved."
    copy_new = f"Purslane Tech Pte. Ltd. Modified by {b['company']}. AGPL-3.0."
    for rel in ("Cargo.toml", "libs/portable/Cargo.toml"):
        sub(rel, copy_old, copy_new)
        sub(rel, 'ProductName = "RustDesk"', f'ProductName = "{name}"')
        sub(rel, 'FileDescription = "RustDesk Remote Desktop"',
            f'FileDescription = "{b["description"]}"')
    rc = "flutter/windows/runner/Runner.rc"
    sub(rc, copy_old, copy_new)
    sub(rc, '"CompanyName", "Purslane Tech Pte. Ltd."', f'"CompanyName", "{b["company"]}"')
    sub(rc, '"FileDescription", "RustDesk Remote Desktop"',
        f'"FileDescription", "{b["description"]}"')
    sub(rc, '"ProductName", "RustDesk"', f'"ProductName", "{name}"')

    # About page: own website, plus modification notice and link to the source.
    about = "flutter/lib/desktop/pages/desktop_setting_page.dart"
    sub(about, "launchUrlString('https://rustdesk.com');", f"launchUrlString('{site}');")
    sub(about, "Purslane Tech Pte. Ltd.\\n$license",
        f"Purslane Tech Pte. Ltd.\\nModified by {b['company']} - based on RustDesk, "
        f"AGPL-3.0\\nSource: {source}\\n$license")
    # The bundled Hebrew text means "powered by me"; name the actual project.
    sub("src/lang/he.rs", "מופעל דרכי", "מבוסס על RustDesk")

    # The connection window is always visible to the person being helped.
    sub("flutter/lib/main.dart",
        "final hide = await bind.cmGetConfig(name: \"hide_cm\") == 'true';",
        "const hide = false;")

    # Hebrew reads right to left even when Windows itself is in another language.
    dart = "flutter/lib/main.dart"
    sub(dart, "void _runApp(\n", """/// Hebrew when the app shows Hebrew texts; null keeps the Windows language.
Locale? _brandLocale() {
  final lang = bind.mainGetLocalOption(key: kCommConfKeyLang);
  final system = localeName.toLowerCase();
  final followsSystem = lang.isEmpty || lang == 'default';
  final hebrew = lang == 'he' ||
      (followsSystem && (system.startsWith('he') || system.startsWith('iw')));
  return hebrew ? const Locale('he') : null;
}

void _runApp(
""")
    # The windows that show the remote screen keep their own layout.
    sub(dart, "      supportedLocales: supportedLocales,\n      navigatorObservers",
        "      supportedLocales: supportedLocales,\n"
        "      // null: the installer, which opens before a window type is set.\n"
        "      locale: desktopType == null ||\n              desktopType == DesktopType.cm ||\n"
        "              desktopType == DesktopType.main\n"
        "          ? _brandLocale()\n          : null,\n      navigatorObservers")
    sub(dart, "          supportedLocales: supportedLocales,\n          navigatorObservers",
        "          supportedLocales: supportedLocales,\n"
        "          locale: _brandLocale(),\n          navigatorObservers")

    # In a right-to-left window "474 670 734" is drawn as "734 670 474", because plain
    # spaces split it into separate numbers. A no-break space keeps it one number
    # (Unicode bidi rule W4). Every reader of the ID therefore strips all whitespace.
    sub("flutter/lib/common/formatter/id_formatter.dart",
        'newID += " ${id2.substring(i, i + 3)}";',
        "newID += '\\u00A0${id2.substring(i, i + 3)}';")
    sub("flutter/lib/common.dart", "id = id.replaceAll(' ', '');", "id = trimID(id);")
    sub("flutter/lib/desktop/pages/desktop_home_page.dart",
        "ClipboardData(text: model.serverId.text)",
        "ClipboardData(\n                                text: model.serverId.text\n"
        "                                    .replaceAll('\\u00A0', ' '))")
    for page in ("desktop", "mobile"):
        sub(f"flutter/lib/{page}/pages/connection_page.dart",
            'textEditingValue.text.replaceAll(" ", "");', "trimID(textEditingValue.text);")

    # No "install me" card on the main screen. Installing stays available through
    # the copy of the EXE whose name ends with install.exe.
    if not b.get("show_install_card", False):
        sub("flutter/lib/desktop/pages/desktop_home_page.dart",
            """      if (!bind.mainIsInstalled()) {
        return buildInstallCard(
            "", bind.isOutgoingOnly() ? "" : "install_tip", "Install",
            () async {
          await rustDeskWinManager.closeAllSubWindows();
          bind.mainGotoInstall();
        });
      } else if (bind.mainIsInstalledLowerVersion()) {""",
            """      if (bind.mainIsInstalled() && bind.mainIsInstalledLowerVersion()) {""")

    # The credit line leaves the main screen; the About page above keeps the
    # copyright, the license and the link to the source, as the AGPL requires.
    if not b.get("show_credit_on_main", False):
        sub("flutter/lib/desktop/pages/desktop_home_page.dart",
            """      if (bind.isCustomClient())
        Align(
          alignment: Alignment.center,
          child: loadPowered(context),
        ),
""", "")

    # Icons
    logo = Image.open(HERE / "logo.png").convert("RGBA")
    side = max(logo.size)
    square = Image.new("RGBA", (side, side))
    square.paste(logo, ((side - logo.width) // 2, (side - logo.height) // 2))

    def png(rel, size):
        square.resize((size, size), Image.LANCZOS).save(root / rel)

    png("res/icon.png", 1024)
    png("res/mac-icon.png", 1024)
    for rel, size in (("32x32", 32), ("64x64", 64), ("128x128", 128), ("128x128@2x", 256)):
        png(f"res/{rel}.png", size)
    png("flutter/assets/icon.png", 256)
    png("flutter/assets/logo.png", 240)
    big = square.resize((256, 256), Image.LANCZOS)
    big.save(root / "res/icon.ico", sizes=ICO_SIZES)
    big.save(root / "flutter/windows/runner/resources/app_icon.ico", sizes=ICO_SIZES)
    big.save(root / "res/tray-icon.ico", sizes=[(32, 32)])
    print(f"Branding applied: {name}")


if __name__ == "__main__":
    main()
