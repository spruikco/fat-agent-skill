#!/usr/bin/env python3
"""
FAT App Store: pre-submission checks for iOS and Android builds.

Static checks over a project folder (no build, no simulator, no signing), plus a
generated live checklist for the things only App Store Connect and Play Console
can show. Every check exists because a real submission was rejected for it; the
rejection log is references/appstore/rejections.md and each finding carries the
lesson that created it.

Lessons are data as well as code: scripts/appstore_rules.json holds declarative
regex rules, and private lessons (client names, house rules) can live in
<project>/.fat-work/appstore-lessons.json or ~/.fat-agent/appstore-lessons.json,
which are merged in automatically. When a rejection lands, add a rule so it can
never cost a review cycle twice.

Usage:
  python appstore_preflight.py [project_dir] [--json OUT] [--lessons FILE]
                               [--no-network] [--quiet]
Exit: 0 clean or warnings only, 1 if any blocker (status fail).

Stdlib only (Pillow is used for the screenshot and icon checks when installed).
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_FILE = os.path.join(HERE, "appstore_rules.json")

SKIP_DIRS = {
    "node_modules", ".git", "dist", "build", ".next", "Pods", "vendor", "venv",
    ".venv", "out", ".output", "coverage", "www", ".fat-work", "__pycache__",
    "DerivedData", ".gradle", ".expo", ".turbo", ".cache",
}
# Capacitor/Cordova copy the built web bundle into the native project. Scanning it
# reports APIs the app never calls (a phantom Sign in with Apple failure came from
# an unused Supabase signInWithOAuth in a synced bundle).
GENERATED_PATH = re.compile(r"(src[/\\]main[/\\]assets[/\\]public|App[/\\]public|[/\\]www([/\\]|$))", re.I)
SOURCE_EXTS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".swift", ".kt", ".java", ".vue", ".svelte", ".html", ".m", ".mm", ".dart")
UI_EXTS = (".tsx", ".jsx", ".vue", ".svelte", ".html", ".swift", ".kt", ".dart", ".ts", ".js")
PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception:
        return ""


class Scan:
    """One preflight run over one project folder."""

    def __init__(self, root, network=True, lesson_files=None):
        self.root = os.path.abspath(root)
        self.network = network
        self.findings = []
        self._cache = {}
        self.lesson_files = lesson_files or []

    # ---------------------------------------------------------------- recording
    def add(self, status, check, guideline, title, fix="", priority=None, evidence=None, lesson=""):
        if priority is None:
            priority = {"fail": "P1", "warn": "P2", "live": "P2", "ok": "P3"}[status]
        self.findings.append({
            "status": status, "priority": priority, "check": check, "guideline": guideline,
            "title": title, "fix": fix, "evidence": list(evidence or [])[:8], "lesson": lesson,
        })

    def fail(self, check, guideline, title, fix="", priority="P1", **kw):
        self.add("fail", check, guideline, title, fix, priority, **kw)

    def warn(self, check, guideline, title, fix="", priority="P2", **kw):
        self.add("warn", check, guideline, title, fix, priority, **kw)

    def ok(self, check, guideline, title):
        self.add("ok", check, guideline, title, priority="P3")

    def live(self, check, guideline, title, fix="", priority="P2", lesson=""):
        self.add("live", check, guideline, title, fix, priority, lesson=lesson)

    def rel(self, p):
        return os.path.relpath(p, self.root).replace("\\", "/")

    # ------------------------------------------------------------------- files
    def files(self):
        if "files" not in self._cache:
            out = []
            for dirpath, dirnames, filenames in os.walk(self.root):
                dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
                if GENERATED_PATH.search(dirpath):
                    dirnames[:] = []
                    continue
                for fn in filenames:
                    out.append(os.path.join(dirpath, fn))
            self._cache["files"] = out
        return self._cache["files"]

    def source_files(self, exts=SOURCE_EXTS):
        """First-party app source: no tests, no marketing site or docs folders."""
        return [p for p in self.files() if p.endswith(exts)
                and not re.search(r"[/\\](tests?|__tests__|spec|e2e)[/\\]|\.(test|spec)\.", p)
                and not re.search(r"^(site|website|landing|marketing|docs|promo|store|store-assets)(/|$)", self.rel(p))]

    def text(self, p):
        key = ("t", p)
        if key not in self._cache:
            self._cache[key] = read(p)
        return self._cache[key]

    def source_text(self):
        if "src" not in self._cache:
            self._cache["src"] = "\n".join(self.text(p) for p in self.source_files())
        return self._cache["src"]

    def package_json(self):
        if "pkg" not in self._cache:
            texts = [self.text(p) for p in self.files() if os.path.basename(p) == "package.json"]
            self._cache["pkg"] = "\n".join(texts)
        return self._cache["pkg"]

    def config_text(self):
        """package.json, Podfile, gradle and app config files: where dependencies live."""
        if "cfg" not in self._cache:
            names = ("package.json", "Podfile", "Podfile.lock", "pubspec.yaml", "app.json", "app.config.js",
                     "app.config.ts", "capacitor.config.ts", "capacitor.config.json", "capacitor.config.js",
                     "config.xml", "Package.swift", "Package.resolved", "AndroidManifest.xml")
            texts = [self.text(p) for p in self.files()
                     if os.path.basename(p) in names or p.endswith((".gradle", ".gradle.kts", ".entitlements"))]
            self._cache["cfg"] = "\n".join(texts)
        return self._cache["cfg"]

    def ci_text(self):
        if "ci" not in self._cache:
            texts = []
            for p in self.files():
                r = self.rel(p)
                if os.path.basename(p) in ("codemagic.yaml", "codemagic.yml", "eas.json", "Fastfile", "bitrise.yml",
                                           ".gitlab-ci.yml", "Appfile", "Matchfile") or \
                        (r.startswith(".github/workflows/") and r.endswith((".yml", ".yaml"))):
                    texts.append(self.text(p))
            self._cache["ci"] = "\n".join(texts)
        return self._cache["ci"]

    def plist_text(self):
        """Everywhere an Info.plist key might be declared: the plist, or CI that injects
        it. A Capacitor/Expo ios/ dir is often gitignored and rebuilt, so the CI file is
        frequently the only real source of truth."""
        if "plist" not in self._cache:
            texts = [self.text(p) for p in self.files() if os.path.basename(p) in (
                "Info.plist", "app.json", "app.config.js", "app.config.ts", "project.pbxproj", "project.yml", "project.yaml")
                or p.endswith((".xcconfig", ".entitlements"))]
            self._cache["plist"] = "\n".join(texts) + "\n" + self.ci_text()
        return self._cache["plist"]

    def listing_files(self):
        """Store listing copy: fastlane metadata, store/ docs, *listing* files."""
        if "listing" not in self._cache:
            out = []
            for p in self.files():
                r = self.rel(p).lower()
                if not r.endswith((".md", ".txt", ".json", ".yml", ".yaml")):
                    continue
                if re.search(r"(^|/)(fastlane/metadata|metadata|store|store-assets|store-listing|listing|app-store|play-store|appstore)(/|$)", r) \
                        or re.search(r"store.?listing|listing|review.?notes|app.?store", os.path.basename(r)):
                    if os.path.basename(r) in ("package.json", "package-lock.json", "readme.md", "claude.md"):
                        continue
                    # audits, councils, specs and plans describe the app, they are not store copy
                    if re.search(r"council|audit|spec|plan|research|findings|changelog", os.path.basename(r)):
                        continue
                    out.append(p)
            self._cache["listing"] = out
        return self._cache["listing"]

    def listing_copy(self, p, ios_only=False):
        """(line_no, text) pairs of the actual store copy in a listing file. Markdown docs
        that keep copy in fenced blocks (and commentary around it) only yield the fenced
        lines and 'Field: value' lines; fences under a review-notes or claims heading are
        skipped, because notes legitimately explain other platforms and placeholders.
        ios_only drops sections headed Google Play / Android / Website."""
        t = self.text(p)
        lines = t.splitlines()
        if p in self.review_notes():
            return []
        out, fence, heading, section = [], False, "", ""
        fenced_doc = p.endswith(".md") and "```" in t
        for i, line in enumerate(lines, 1):
            if line.lstrip().startswith("```"):
                fence = not fence
                continue
            if not fence and line.startswith("#"):
                heading = line.lower()
                if re.match(r"#{1,2} ", line):
                    section = heading
            if ios_only and re.search(r"google|play|android|website|\bweb\b|site", section):
                continue
            if not fenced_doc:
                # unfenced markdown mixes copy with working notes: drop plan/status sections and
                # lines that are plainly about the build or past reviews, not store copy
                if p.endswith(".md") and (
                        re.search(r"review|notes|claims|answer|check|privacy|rating|export|plan|release|screenshot|status|"
                                  r"history|compliance|data safety|workflow|setup|\bci\b", heading)
                        or re.search(r"rejected|App Review|captured|Codemagic|TestFlight|workflow|versionCode|painted out|\u26a0|\u2192", line)):
                    continue
                out.append((i, line))
                continue
            skip = re.search(r"review|notes|claims|answer|check|privacy|rating|export|count|field", heading)
            if fence and not skip:
                out.append((i, line))
            elif not fence and re.match(r"\s*[*_]*(app name|name|subtitle|keywords|title|promotional text|short description)[*_]*\s*:", line, re.I):
                out.append((i, line))
        return out

    def is_ios_listing(self, p):
        r = self.rel(p).lower()
        return not re.search(r"android|play|google", r)

    def short_listing_fields(self):
        """Name, subtitle and keywords: the fields Apple holds to 2.3.7."""
        out = []
        for p in self.listing_files():
            base = os.path.basename(p).lower()
            t = self.text(p)
            if base in ("name.txt", "subtitle.txt", "keywords.txt", "title.txt", "short_description.txt"):
                out.append((p, t.strip()))
                continue
            for m in re.finditer(r"(?im)^\s*[*_#>\- ]*(app name|name|subtitle|keywords|title|short description)\s*[*_]*\s*[:|]\s*(.+)$", t):
                out.append((p, m.group(2).strip()))
            if p.endswith(".json"):
                try:
                    data = json.loads(t)
                except Exception:
                    data = None
                if isinstance(data, dict):
                    for k in ("name", "subtitle", "keywords", "title", "shortDescription", "short_description"):
                        v = data.get(k)
                        if isinstance(v, str):
                            out.append((p, v))
        return out

    def capacitor_configs(self):
        """Project capacitor configs, not the copies `cap sync` writes into ios/ and android/."""
        return [p for p in self.files() if re.match(r"capacitor\.config\.(ts|js|json)$", os.path.basename(p))
                and not re.search(r"(^|/)(ios|android)/", self.rel(p))]

    def remote_shell(self):
        for p in self.capacitor_configs():
            m = re.search(r"\burl[\"']?\s*:\s*[\"'](https?://[^\"']+)", self.text(p))
            if m and not re.search(r"localhost|127\.0\.0\.1|10\.0\.2\.2|192\.168\.", m.group(1)):
                return m.group(1)
        return None

    def is_android_code(self, p):
        return p.endswith((".kt", ".java")) or bool(re.search(r"(^|/)android/", self.rel(p)))

    def app_kind(self):
        cfg = self.config_text()
        if re.search(r"@capacitor/(core|ios|android)", cfg):
            return "capacitor"
        if re.search(r"\"expo\"|react-native", cfg):
            return "react-native"
        if re.search(r"cordova", cfg):
            return "cordova"
        if "flutter:" in cfg:
            return "flutter"
        if any(p.endswith(".swift") for p in self.files()):
            return "native-ios"
        if any(p.endswith((".kt", ".java")) for p in self.files()):
            return "native-android"
        return "unknown"

    def has_ios(self):
        return bool(re.search(r"@capacitor/ios|expo|react-native|flutter", self.config_text())) or \
            any(p.endswith((".swift", ".xcodeproj", "Info.plist", "Podfile")) for p in self.files()) or \
            bool(re.search(r"ios", self.ci_text(), re.I))

    def has_android(self):
        return bool(re.search(r"@capacitor/android|expo|react-native|flutter", self.config_text())) or \
            any(p.endswith((".gradle", ".gradle.kts", "AndroidManifest.xml")) for p in self.files())

    def review_notes(self):
        notes = [p for p in self.listing_files() + self.files()
                 if re.search(r"review.?notes|notes.?for.?review|review_information|app.?review", self.rel(p), re.I)
                 and p.endswith((".md", ".txt"))]
        seen, out = set(), []
        for p in notes:
            if p not in seen:
                seen.add(p)
                out.append(p)
        return out

    # ================================================================ checks
    def check_usage_strings(self):
        rules = [
            ("NSCameraUsageDescription", [
                r"<input[^>]*type=[\"']file[\"'][^>]*accept=[\"'][^\"']*image",
                r"accept=[\"'][^\"']*image[^\"']*[\"'][^>]*type=[\"']file",
                r"getUserMedia\s*\(\s*\{[^}]*video", r"@capacitor/camera|Camera\.getPhoto|ImagePicker|launchCamera",
                r"capture=[\"']?(camera|environment|user)", r"BarcodeScanner|@capacitor-mlkit/barcode|AVCaptureSession"],
             "camera (a file input that offers 'Take Photo' counts)"),
            ("NSPhotoLibraryUsageDescription", [
                r"<input[^>]*type=[\"']file[\"'][^>]*accept=[\"'][^\"']*image",
                r"accept=[\"'][^\"']*image[^\"']*[\"'][^>]*type=[\"']file",
                # PHPickerViewController runs out of process and needs no usage string.
                r"@capacitor/camera|photoLibrary|launchImageLibrary|UIImagePickerController"], "photo library"),
            ("NSLocationWhenInUseUsageDescription", [
                r"@capacitor/geolocation|navigator\.geolocation|getCurrentPosition|watchPosition|CLLocationManager"], "location"),
            ("NSMicrophoneUsageDescription", [r"getUserMedia\s*\(\s*\{[^}]*audio|AVAudioRecorder|@capacitor/voice-recorder|SpeechRecognition"], "microphone"),
            ("NSContactsUsageDescription", [r"@capacitor/contacts|CNContactStore|navigator\.contacts"], "contacts"),
            ("NSCalendarsUsageDescription", [r"EKEventStore|@capacitor/calendar"], "calendar"),
            ("NSFaceIDUsageDescription", [r"LAContext|FaceID|BiometricAuth|@capacitor/biometric|NativeBiometric"], "Face ID"),
            ("NSUserTrackingUsageDescription", [r"AppTrackingTransparency|requestTrackingAuthorization|@capacitor-community/admob|google-mobile-ads|GoogleMobileAds"], "app tracking (IDFA, any ads SDK)"),
            ("NSLocalNetworkUsageDescription", [r"GoogleCast|react-native-google-cast|@capgo/capacitor-cast|chromecast|NWBrowser|NetService|Bonjour|zeroconf"], "local network (Cast, Bonjour, LAN discovery)"),
            ("NSBluetoothAlwaysUsageDescription", [r"CoreBluetooth|CBCentralManager|@capacitor-community/bluetooth-le|react-native-ble"], "Bluetooth"),
        ]
        src = "\n".join(self.text(p) for p in self.source_files() if not self.is_android_code(p))
        # Third-party SDKs demand keys too: the upload is flagged (ITMS-90683) even
        # when first-party code never touches the API. Appening, 1 Dec 2026: Stripe's
        # SDK needed NSCameraUsageDescription.
        dep_rules = [
            (r"@stripe/stripe-react-native|@stripe/stripe-terminal|stripe-terminal|StripePaymentSheet|card\.io|@capacitor-community/stripe", "NSCameraUsageDescription", "Stripe / card scanning SDK"),
            (r"GoogleCast|react-native-google-cast|capacitor-cast", "NSLocalNetworkUsageDescription", "Google Cast SDK"),
        ]
        if not src.strip() and not self.config_text().strip():
            return
        declared = self.plist_text()
        if not declared.strip():
            if self.has_ios():
                self.warn("usage strings", "Apple 2.1(a)", "no Info.plist or CI plist injection found; usage strings cannot be verified")
            return
        for key, pats, human in rules:
            if any(re.search(p, src, re.I) for p in pats):
                if key in declared:
                    self.ok("usage strings", "Apple 2.1(a)", f"{human}: {key} declared")
                else:
                    self.fail("usage strings", "Apple 2.1(a)",
                              f"app touches {human} but {key} is not declared: iOS kills the app on first use",
                              f"add {key} to Info.plist (or to the CI step that writes it)", priority="P0",
                              lesson="Banh Mi Locator 1.0 (4 Aug 2026): crashed on Profile > Take Photo during review.")
        cfg = self.config_text()
        for pat, key, human in dep_rules:
            if re.search(pat, cfg, re.I) and key not in declared:
                self.fail("usage strings", "Apple ITMS-90683",
                          f"{human} is a dependency and needs {key}, which is not declared",
                          f"declare {key} even though your own code never calls the API; the upload is flagged otherwise",
                          priority="P1", lesson="Appening, 1 Dec 2026: Stripe SDK pulled in a camera key requirement.")

    def check_ios_build_floor(self):
        if not self.has_ios():
            return
        declared = self.plist_text() + "\n" + self.config_text()
        today = datetime.date.today()
        # Apple raises the SDK floor each April: iOS 26 SDK from 28 Apr 2026, iOS 27
        # SDK from April 2027 (ITMS-90725 warnings already say so, Nov 2026).
        min_xcode = 27 if today >= datetime.date(2027, 4, 28) else 26
        found = re.findall(r"IPHONEOS_DEPLOYMENT_TARGET\s*=\s*([0-9.]+)", declared)
        found += re.findall(r"platform\s*:ios,\s*['\"]([0-9.]+)['\"]", declared)
        found += re.findall(r"deploymentTarget[\"']?\s*[:=]\s*[\"']?([0-9.]+)", declared, re.I)
        vals = []
        for v in found:
            try:
                vals.append(float(".".join(v.split(".")[:2])))
            except ValueError:
                pass
        if vals:
            lowest = min(vals)
            if lowest < 15.0:
                self.warn("SDK floor", "Apple upload requirement",
                          f"lowest iOS deployment target is {lowest:g}, below 15.0",
                          f"uploads must be built with Xcode {min_xcode}, which cannot target below iOS 15; raise it in the "
                          "Xcode project and Podfile (patch them in CI if ios/ is generated)")
            else:
                self.ok("SDK floor", "Apple upload requirement", f"iOS {lowest:g} meets the 15.0 floor")
        for m in re.finditer(r"xcode:\s*[\"']?([0-9]+)(?:\.[0-9.]+)?", self.ci_text(), re.I):
            if int(m.group(1)) < min_xcode:
                self.warn("SDK floor", "Apple upload requirement",
                          f"CI pins Xcode {m.group(1)}; uploads need Xcode {min_xcode}+",
                          "bump the xcode version in the CI config")
        if today < datetime.date(2027, 4, 28) and today >= datetime.date(2026, 10, 1):
            self.live("SDK floor", "Apple upload requirement",
                      "from late April 2027 uploads must be built with the iOS 27 SDK (Xcode 27); plan the CI image bump",
                      priority="P3")

    def check_export_compliance(self):
        if not self.has_ios():
            return
        declared = self.plist_text()
        if declared.strip() and "ITSAppUsesNonExemptEncryption" not in declared:
            self.warn("export compliance", "Apple export compliance",
                      "ITSAppUsesNonExemptEncryption not set; every upload will prompt for encryption answers",
                      "add ITSAppUsesNonExemptEncryption=false if you only use standard HTTPS/TLS", priority="P3")
        crypto = re.search(r"NetworkExtension|WireGuardKit|OpenSSL|libsodium|CryptoKit|CommonCrypto|openvpn|tweetnacl", self.source_text() + self.config_text())
        if crypto and re.search(r"ITSAppUsesNonExemptEncryption</key>\s*<false|ITSAppUsesNonExemptEncryption[\"']?\s*[:=]\s*false", declared, re.I):
            self.warn("export compliance", "Apple export compliance",
                      f"app ships its own cryptography ({crypto.group(0)}) but declares no non-exempt encryption",
                      "check whether the use is exempt; a VPN or custom crypto usually needs a declaration or documentation",
                      priority="P2", lesson="Spruik VPN, 31 Oct 2026: recorded usesNonExemptEncryption=false for a WireGuard app.")

    def check_privacy_manifest(self):
        if not self.has_ios():
            return
        reasons = [
            (r"\bUserDefaults\b|NSUserDefaults|@capacitor/preferences", "NSPrivacyAccessedAPICategoryUserDefaults"),
            (r"creationDate|\.fileModificationDate|NSFileCreationDate|NSFileModificationDate", "NSPrivacyAccessedAPICategoryFileTimestamp"),
            (r"systemUptime|mach_absolute_time", "NSPrivacyAccessedAPICategorySystemBootTime"),
            (r"volumeAvailableCapacity|NSFileSystemFreeSize", "NSPrivacyAccessedAPICategoryDiskSpace"),
            (r"activeInputModes", "NSPrivacyAccessedAPICategoryActiveKeyboards"),
        ]
        manifests = [p for p in self.files() if os.path.basename(p) == "PrivacyInfo.xcprivacy"]
        native = "\n".join(self.text(p) for p in self.source_files((".swift", ".m", ".mm")))
        hits = [cat for pat, cat in reasons if re.search(pat, native)]
        if manifests:
            text = "\n".join(self.text(m) for m in manifests)
            missing = [c for c in hits if c not in text]
            if missing:
                self.fail("privacy manifest", "Apple 5.1.2 / ITMS-91053",
                          "native code uses required-reason APIs missing from PrivacyInfo.xcprivacy: " + ", ".join(missing),
                          "add each category with an approved reason code")
            else:
                self.ok("privacy manifest", "Apple 5.1.2", f"PrivacyInfo.xcprivacy present ({len(manifests)})")
            return
        m = re.search(r"\"@capacitor/ios\"\s*:\s*\"[^0-9]*([0-9]+)", self.package_json())
        if m and int(m.group(1)) >= 6:
            self.ok("privacy manifest", "Apple 5.1.2", f"@capacitor/ios {m.group(1)} template ships PrivacyInfo.xcprivacy")
        elif hits:
            self.fail("privacy manifest", "Apple 5.1.2 / ITMS-91053",
                      "no PrivacyInfo.xcprivacy but native code uses required-reason APIs (" + ", ".join(hits) + ")",
                      "create one declaring each category with an approved reason code")
        else:
            self.warn("privacy manifest", "Apple 5.1.2 / ITMS-91053",
                      "no PrivacyInfo.xcprivacy found and the template could not be confirmed to ship one",
                      "verify the built .app contains a privacy manifest", priority="P3")

    def check_android_target_sdk(self):
        cap = re.search(r'"@capacitor/android"\s*:\s*"[^0-9]*([0-9]+)', self.package_json())
        gradle = "\n".join(self.text(p) for p in self.files()
                           if p.endswith((".gradle", ".gradle.kts", "gradle.properties")) or os.path.basename(p) in ("app.json", "app.config.js", "app.config.ts"))
        gradle += "\n" + self.ci_text()
        if not gradle.strip() and not cap:
            return
        # Google raises the floor every August: API 36 from 31 Aug 2026, expect 37
        # from 31 Aug 2027.
        today = datetime.date.today()
        floor = 37 if today >= datetime.date(2027, 8, 31) else 36
        lines = [l for l in gradle.splitlines() if "hasProperty(" not in l and "?" not in l]
        found = [int(v) for v in re.findall(r"targetSdk(?:Version)?\s*[=:]?\s*\(?\s*[\"']?([0-9]{2})", "\n".join(lines))]
        lesson = "Banh Mi Locator, Play policy status Dec 2026: 'App updates with these issues will be rejected: must target API 36'."
        if found:
            lowest = min(found)
            if lowest < floor:
                self.fail("Play target API", "Play target API policy", f"lowest targetSdk is {lowest}, below {floor}",
                          f"raise targetSdkVersion to {floor} (android/variables.gradle for Capacitor) and re-test",
                          priority="P0", lesson=lesson)
            else:
                self.ok("Play target API", "Play target API policy", f"targetSdk {lowest} meets the {floor} floor")
            return
        if cap:
            major = int(cap.group(1))
            default = {5: 33, 6: 34, 7: 35, 8: 36}.get(major)
            if default is not None and default < floor:
                self.fail("Play target API", "Play target API policy",
                          f"@capacitor/android {major} template targets API {default} and no override is committed",
                          f"upgrade @capacitor/android (8+ targets 36) or patch targetSdkVersion in CI after cap add android",
                          priority="P0", lesson=lesson)
            elif default is None:
                self.warn("Play target API", "Play target API policy",
                          f"@capacitor/android {major}: confirm targetSdk >= {floor} on the build machine")
            else:
                self.ok("Play target API", "Play target API policy", f"@capacitor/android {major} targets API {default}")

    def check_android_build(self):
        """Play: automatic protection needs minSdk 24; release builds without R8 trip the DEX optimisation check."""
        if not self.has_android():
            return
        # the app module and Capacitor's variables.gradle only: bundled plugin modules
        # (capacitor-cordova-android-plugins and friends) carry their own older minSdk
        gradle_files = [p for p in self.files()
                        if re.search(r"(^|/)(app/build\.gradle(\.kts)?|variables\.gradle)$", self.rel(p).replace(os.sep, "/"))
                        and "/build/" not in self.rel(p).replace(os.sep, "/")]
        text = "\n".join(self.text(p) for p in gradle_files)
        mins = [int(v) for v in re.findall(r"minSdk(?:Version)?\s*[=:]?\s*\(?\s*([0-9]{2})\b", text)]
        if mins and min(mins) < 24:
            self.fail("Play minSdk", "Play automatic protection", f"minSdk is {min(mins)}; Play refuses the upload below 24",
                      "raise minSdkVersion to 24 (android/variables.gradle for Capacitor). Play shows how many devices drop off "
                      "(about 6% of phone models, almost no active users), or turn off automatic protection in App integrity",
                      priority="P1", lesson="Banh Mi Locator 1.2.2 upload, 5 Dec 2026: 'Play automatic protection requires a minimum "
                      "SDK version of 24 or higher. The uploaded App Bundle has a minimum SDK version of 23.'")
        # signingConfigs has a release block too, so look at every one
        r8_off = any(re.search(r"minifyEnabled\s*(=\s*)?false|isMinifyEnabled\s*=\s*false", m.group(1))
                     for m in re.finditer(r"release\s*\{(.*?)\n\s*\}", text, re.S))
        if r8_off:
            self.warn("Play DEX optimisation", "Play app quality",
                      "release build has R8 off (minifyEnabled false)",
                      "set minifyEnabled true (and shrinkResources true) with keep rules for Capacitor plugins, then run the signed "
                      "release on a device: Play flags apps under 25% obfuscation and limits visibility from Feb 2027",
                      priority="P2", lesson="Banh Mi Locator, Dec 2026: Play flagged 'DEX code optimization below threshold, "
                      "obfuscation 1%'. R8 also cut the install from 8.9 MB to 3.4 MB.")

    def check_screenshots(self):
        try:
            from PIL import Image
        except ImportError:
            self.warn("screenshots", "Apple 2.3.10", "Pillow not installed, screenshot checks skipped", "pip install Pillow", priority="P3")
            return
        sizes = {
            (1320, 2868), (2868, 1320), (1290, 2796), (2796, 1290), (1260, 2736), (2736, 1260),
            (1284, 2778), (2778, 1284), (1242, 2688), (2688, 1242), (1242, 2208), (2208, 1242),
            (1179, 2556), (2556, 1179), (1170, 2532), (2532, 1170), (1206, 2622), (2622, 1206),
            (2064, 2752), (2752, 2064), (2048, 2732), (2732, 2048), (1668, 2388), (2388, 1668),
        }
        shots = []
        for p in self.files():
            r = self.rel(p)
            if re.search(r"(^|/|[-_])(orig|originals?|backup|archive|old|raw)(/|$)|-orig\.|\.xcassets/|/res/(drawable|mipmap)|splash|icon", r, re.I):
                continue
            if re.search(r"screenshot|store-assets|fastlane|metadata|ios", os.path.dirname(r), re.I) and \
                    p.lower().endswith((".png", ".jpg", ".jpeg")) and re.search(r"screen|shot|ios-\d|\d{2}-", os.path.basename(p), re.I):
                shots.append(p)
        if not shots:
            if self.has_ios():
                self.warn("screenshots", "Apple 2.3.10", "no screenshots found in the repo; the live Media Manager sweep is the only check", priority="P3")
            return
        bad_bar, bad_size = [], []
        for p in sorted(shots):
            r = self.rel(p)
            if re.search(r"android|play|google", r, re.I):
                continue
            try:
                im = Image.open(p).convert("RGB")
            except Exception:
                continue
            w, h = im.size
            if (w, h) not in sizes:
                bad_size.append(f"{r} ({w}x{h})")
            band, prev = None, None
            for y in range(0, min(int(h * 0.06), 200)):
                row = [im.getpixel((x, y)) for x in range(0, w, max(1, w // 24))]
                avg = tuple(sum(c[i] for c in row) // len(row) for i in range(3))
                if prev is not None and max(abs(a - b) for a, b in zip(avg, prev)) > 30:
                    band = (y, prev)
                    break
                prev = avg
            if band:
                y, colour = band
                if max(colour) - min(colour) < 18 and sum(colour) / 3 < 170 and y >= 20:
                    bad_bar.append(f"{r} (top {y}px solid {colour})")
        if bad_bar:
            self.fail("screenshots", "Apple 2.3.10", "iOS screenshots show what looks like an Android status bar",
                      "recapture on an iOS simulator or paint the strip out; then re-check Media Manager, which keeps old uploads",
                      evidence=bad_bar, lesson="Banh Mi Locator, 12 Aug 2026: stale iPad uploads still had the Android bar.")
        if bad_size:
            self.warn("screenshots", "Apple 2.3.10", "screenshots at sizes App Store Connect does not accept", evidence=bad_size)

    def check_app_icon(self):
        """1024px marketing icon must be opaque (no alpha) and exactly 1024x1024."""
        if not self.has_ios():
            return
        try:
            from PIL import Image
        except ImportError:
            return
        cands = [p for p in self.files() if p.lower().endswith(".png") and (
            ("appiconset" in p.lower() and re.search(r"1024|marketing|ios-marketing", os.path.basename(p), re.I)) or
            re.search(r"(^|/)(resources|assets|store-assets)/(icon|icon-only|app-?icon)(-1024)?\.png$", self.rel(p), re.I))]
        for p in cands[:6]:
            try:
                im = Image.open(p)
            except Exception:
                continue
            problems = []
            if im.size != (1024, 1024) and "appiconset" in p.lower():
                problems.append(f"{im.size[0]}x{im.size[1]}, not 1024x1024")
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                alpha = im.convert("RGBA").getchannel("A")
                lo = alpha.getextrema()[0]
                if lo < 255:
                    problems.append("has transparent pixels")
                else:
                    problems.append("has an alpha channel (opaque, but App Store Connect rejects any alpha)")
            if problems:
                self.fail("app icon", "Apple upload (ITMS-90717)", f"{self.rel(p)}: " + "; ".join(problems),
                          "export the 1024px icon as an opaque RGB PNG with no alpha channel", priority="P1")

    def check_listing(self):
        files = self.listing_files()
        if not files:
            self.warn("listing", "Apple 2.3", "no store listing files in the repo (fastlane/metadata or store/); listing text was not checked",
                      "keep the listing in the repo (store/listing.md or fastlane/metadata) so it can be checked like code", priority="P3")
            return
        text = "\n".join(self.text(p) for p in files)
        for ph in ("lorem ipsum", "TODO", "TBD", "example.com", "FIXME", "[placeholder]", "PLACEHOLDER"):
            for p in files:
                hit = [i for i, line in self.listing_copy(p)
                       if re.search(r"(?<![\w.])" + re.escape(ph) + r"(?![\w])", line, 0 if ph.isupper() else re.I)]
                if hit:
                    self.fail("listing", "Apple 2.3", f"listing copy contains placeholder text {ph!r}", "replace before submitting",
                              evidence=[f"{self.rel(p)}:{hit[0]}"])
                    break
        self.check_urls(text)

    def check_urls(self, text):
        urls = sorted(set(u.rstrip(".,;:") for u in re.findall(r"https?://[^\s)\]\"'>`]+", text)))
        support = [u for u in urls if re.search(r"support|help|contact", u, re.I)]
        policy = [u for u in urls if re.search(r"privacy|terms|policy|eula", u, re.I)]
        if not self.network:
            return
        for u in (support + policy)[:10]:
            status, body = http_get(u)
            if status != 200:
                self.fail("listing URLs", "Apple 2.3 / 5.1.1", f"{u} answers {status}", "App Review opens these; a dead link is a rejection")
                continue
            if u in support:
                low = re.sub(r"<[^>]+>", " ", body).lower()
                if not re.search(r"mailto:|[\w.+-]+@[\w-]+\.[\w.]+|contact (us|form)|support form|get in touch|help cent", body.lower() + low) or \
                        re.search(r"forum|community|discord", u, re.I):
                    self.fail("support URL", "Apple 1.5",
                              f"{u} is up but shows no way to contact support (no email or contact form found)",
                              "point the Support URL at a dedicated support page with an email address or form, help topics, "
                              "how to report content and how to delete an account",
                              lesson="Manager 11 1.0.1 (2 Sep 2026): Support URL pointed at in-game forums, rejected under 1.5.")
                else:
                    self.ok("support URL", "Apple 1.5", f"{u} has contact details")
            else:
                self.ok("listing URLs", "Apple 5.1.1", f"{u} -> 200")

    def check_account_deletion(self):
        src = self.source_text()
        if not re.search(r"signUp|createUser|register\(|signInWithPassword|createAccount|auth\.sign", src, re.I):
            return
        if re.search(r"delete[-_ ]?account|deleteUser|delete[-_ ]?my[-_ ]?account|close[-_ ]?account|remove[-_ ]?account|"
                     r"account[-_ ]?delet(e|ion)|deactivate[-_ ]?account", src, re.I):
            self.ok("account deletion", "Apple 5.1.1(v)", "in-app account deletion present")
        elif self.remote_shell():
            self.warn("account deletion", "Apple 5.1.1(v) / Play account deletion",
                      f"no in-app deletion path in this repo, but the UI is served from {self.remote_shell()}",
                      "run the preflight on the web app's repo too, and confirm Delete account is reachable inside the app",
                      priority="P1")
        else:
            self.fail("account deletion", "Apple 5.1.1(v) / Play account deletion",
                      "app creates accounts but no in-app deletion path was found",
                      "add Delete account inside the app (a support email is not enough); Play also needs a public deletion URL")

    def check_sign_in_with_apple(self):
        if not self.has_ios():
            return
        src = self.source_text()
        social = re.search(r"signInWithOAuth\(\s*\{\s*provider:\s*[\"'](google|facebook|twitter|github|discord)|GoogleSignIn|GoogleAuth\.signIn|FacebookLogin|"
                           r"provider:\s*[\"'](google|facebook|twitter)", src, re.I)
        apple = re.search(r"signInWithApple|SignInWithApple|provider:\s*[\"']apple|ASAuthorizationAppleID", src)
        if social and not apple:
            self.fail("Sign in with Apple", "Apple 4.8", "third-party social login present with no Sign in with Apple option",
                      "offer Sign in with Apple alongside Google/Facebook on iOS", evidence=[social.group(0)])

    def check_donations(self):
        donation = re.compile(r"buymeacoffee\.com|ko-fi\.com|patreon\.com|paypal\.me|paypal\.com/donate|liberapay\.com|"
                              r"opencollective\.com|github\.com/sponsors|donate\.stripe\.com", re.I)
        guard = re.compile(r"isNativePlatform\(\)|Platform\.OS\s*===?\s*[\"']web|getPlatform\(\)\s*===?\s*[\"']web|kIsWeb", re.I)
        hits, guarded = [], []
        for p in self.source_files():
            lines = self.text(p).splitlines()
            for i, line in enumerate(lines):
                if donation.search(line):
                    window = "\n".join(lines[max(0, i - 8): i + 1])
                    (guarded if guard.search(window) else hits).append(f"{self.rel(p)}:{i + 1}")
        if hits:
            self.fail("tip jar", "Apple 3.1.1 / Play Payments", "donation or tip link in shipped source",
                      "tips to the developer must use In-App Purchase / Play Billing; hide the link on native "
                      "(Capacitor.isNativePlatform()) or remove it. Only registered charities are exempt",
                      priority="P0", evidence=hits,
                      lesson="Banh Mi Locator was rejected for this TWICE: 1.1.0 (28 Aug 2026) and 1.1.4 (22 Sep 2026). "
                             "Repeat rejections bring Extended Review warnings.")
        for g in guarded[:3]:
            self.ok("tip jar", "Apple 3.1.1", f"donation link hidden on native: {g}")

    def check_ugc(self):
        """Guideline 1.2: user content needs terms, filtering, reporting and blocking."""
        src = self.source_text()
        surfaces = sorted(set(m.group(0).lower() for m in re.finditer(
            r"\b(chat ?room|chatMessages?|forum ?(post|thread)s?|direct ?messages?|guestbook|createPost|createComment|addComment|"
            r"postComment|postReply|newThread|writeReview|submitReview|profile ?bio|user ?bio|avatar ?upload|feed ?post|"
            r"clubhouse|community ?wall)\b", src, re.I)))
        if len(surfaces) < 2:
            return
        need = {
            "a report or flag control": r"report(Content|Post|User|Message|Abuse)?\b|flag(Content|Post)|reportReason",
            "a block-user control": r"block(ed)?_?users?|blockUser|\bblock\b.*\buser|unblock",
            "terms (EULA) accepted at sign-up": r"accept(ed)?_?terms|agree(d)?(_to)?_?terms|eula|termsAccepted|accept.*terms of (use|service)|"
                                                r"no objectionable|objectionable or abusive|by (posting|submitting|signing up|continuing)[^\n]{0,80}terms",
            "an objectionable-content filter": r"profan|bad-?words|blocklist|banned_?words|moderat|obscen|leo-profanity|content ?filter",
        }
        missing = [k for k, pat in need.items() if not re.search(pat, src, re.I)]
        lesson = ("Manager 11 1.0 was rejected under 1.2 on 19 Aug and again 26 Aug 2026; its own store doc had named the gap "
                  "five weeks earlier. Apple accepted terms + filter + report + block + 24-hour action, shown in a screen recording.")
        if missing:
            self.fail("user-generated content", "Apple 1.2 / Play UGC policy",
                      "users can publish content (" + ", ".join(surfaces[:5]) + ") but the app lacks " + ", ".join(missing),
                      "add every precaution: required terms tick-box with zero tolerance wording, a filter, Report on every item, "
                      "Block user, and a moderation queue acted on within 24 hours. Record a device video of report/block for the review notes",
                      priority="P0", lesson=lesson)
        else:
            self.ok("user-generated content", "Apple 1.2", "terms, filter, report and block all present")
            self.live("user-generated content", "Apple 1.2",
                      "attach a physical-device recording of sign-up terms, Report and Block to the review notes, and answer "
                      "Play's content rating (IARC) user-interaction questions with block/report = Yes", priority="P2", lesson=lesson)

    def check_ads_and_att(self):
        src, cfg = self.source_text(), self.config_text()
        ads = re.search(r"@capacitor-community/admob|google-mobile-ads|GoogleMobileAds|react-native-google-mobile-ads|"
                        r"applovin|AppLovin|unity-ads|UnityAds|ironsource|IronSource|chartboost|InMobi|vungle|"
                        r"meta-audience-network|FBAudienceNetwork|adsbygoogle", src + cfg)
        att_call = re.search(r"requestTrackingAuthorization|AppTrackingTransparency\.request|trackingAuthorization|requestTracking", src)
        lesson_att = ("Manager 11 1.0.6 (28 Nov 2026): the ATT prompt only fired when the phone ad banner loaded, "
                      "so the iPad reviewer never saw it (2.1 Information Needed).")
        if ads:
            self.live("ads", "Apple 2.3.6 age rating",
                      f"ads SDK present ({ads.group(0)}): set Age Rating > Advertising = Yes, App Privacy = tracking + Device ID + "
                      "Advertising Data + Coarse Location, and in Play: Contains ads + Advertising ID declaration",
                      priority="P1",
                      lesson="Manager 11 (16 Nov 2026): automated rejection because the build had AdMob and the age rating said no ads.")
            if self.has_android():
                manifest = "\n".join(self.text(p) for p in self.files() if p.endswith("AndroidManifest.xml"))
                if manifest and "com.google.android.gms.permission.AD_ID" not in manifest and "admob" in (src + cfg).lower():
                    self.warn("ads", "Play Advertising ID policy", "ads SDK present but AD_ID permission not found in a committed manifest",
                              "declare com.google.android.gms.permission.AD_ID (the AdMob plugin usually merges it; confirm in the built AAB)",
                              priority="P2")
            if self.has_ios() and not att_call:
                self.fail("ATT", "Apple 5.1.2 / 2.1", "ads SDK present but no App Tracking Transparency request found",
                          "request ATT on launch before any ad or tracking data loads, or configure ads as non-personalised and say so",
                          priority="P1", lesson=lesson_att)
        if att_call and self.has_ios():
            gated = []
            for p in self.source_files():
                t = self.text(p)
                for m in re.finditer(r"requestTrackingAuthorization|requestTracking\w*\(", t):
                    window = t[max(0, m.start() - 600): m.start()]
                    if re.search(r"isPhone|isTablet|iPad|innerWidth|matchMedia|userInterfaceIdiom|isSignedIn|isLoggedIn|session\b|user\s*&&|"
                                 r"onBannerLoad|bannerLoaded|BannerAd|showBanner|adLoaded", window):
                        gated.append(f"{self.rel(p)}:{t.count(chr(10), 0, m.start()) + 1}")
            if gated:
                self.warn("ATT", "Apple 2.1", "ATT request sits behind a device, sign-in or ad-load condition",
                          "ask for tracking permission on first launch on every device (iPhone and iPad), before sign-in and before ads load",
                          priority="P1", evidence=gated, lesson=lesson_att)
            self.live("ATT", "Apple 2.1", "fresh install on an iPad: the tracking prompt must appear on the first screen", priority="P2",
                      lesson=lesson_att)

    def check_remote_code(self):
        """2.5.2: code that can change behaviour after review."""
        cap_files = self.capacitor_configs()
        lesson = ("Banh Mi Locator (22 Sep 2026): rejected under 2.5.2 for code able to change the app after review, "
                  "with an Extended Review warning. Apple cites remote scripts, dlopen, performSelector and method swizzling.")
        for p in cap_files:
            t = self.text(p)
            m = re.search(r"server\s*:\s*\{[^}]*\burl\s*:\s*[\"'](https?://[^\"']+)", t, re.S) or \
                re.search(r"\"server\"\s*:\s*\{[^}]*\"url\"\s*:\s*\"(https?://[^\"]+)", t, re.S)
            if m and not re.search(r"localhost|127\.0\.0\.1|10\.0\.2\.2|192\.168\.", m.group(1)):
                self.warn("remote code", "Apple 2.5.2 / 4.2",
                          f"{self.rel(p)} loads the whole UI from {m.group(1)}",
                          "a remote-URL shell can change after review (2.5.2) and reads as a repackaged website (4.2). Bundle the web "
                          "build, or give the reviewer native value (push, offline, device features) and say in the notes the UI is served live",
                          priority="P1", lesson=lesson)
        # over-the-air update plugins: the declarative rule (remote-code-live-update) warns on
        # any platform; an updater that also ships in the iOS binary is a blocker.
        ota = re.search(r'"(@capgo/capacitor-updater|@capawesome/capacitor-live-update|capacitor-live-update|'
                        r'@ionic/live-updates|cordova-plugin-ionic)"', self.package_json())
        if ota and self.has_ios():
            excluded = False
            for p in cap_files:
                t = self.text(p)
                m = re.search(r"\bios\b\s*[:=]?\s*\{.*?includePlugins\s*[\"']?\s*:\s*\[(.*?)\]", t, re.S)
                if m and ota.group(1) not in m.group(1):
                    excluded = True
            if excluded:
                self.ok("remote code", "Apple 2.5.2", f"{ota.group(1)} is excluded from the iOS build (ios.includePlugins)")
            else:
                self.fail("remote code", "Apple 2.5.2 / 3.3.1(b)",
                          f"{ota.group(1)} ships in the iOS build: Apple rejects code that can change the app after review",
                          "exclude it from iOS with ios.includePlugins in capacitor.config (list every other plugin), call it only "
                          "on Android, make the update server refuse iOS, and add a CI step that fails if it reaches the Podfile",
                          priority="P0", lesson=lesson + " Fixed in 1.2.2 (Dec 2026) by excluding the Capgo updater from iOS: it had "
                          "pushed a whole redesign to store installs over the air.")
        hits = []
        for p in self.source_files((".swift", ".m", ".mm")):
            t = self.text(p)
            for m in re.finditer(r"\b(dlopen|dlsym|NSClassFromString|performSelector|method_exchangeImplementations|class_replaceMethod)\b", t):
                hits.append(f"{self.rel(p)}: {m.group(1)}")
        for p in self.source_files((".js", ".ts", ".tsx", ".jsx", ".vue", ".html")):
            t = self.text(p)
            if re.search(r"\beval\s*\(|new Function\s*\(", t) and re.search(r"fetch\(|axios|XMLHttpRequest", t):
                hits.append(f"{self.rel(p)}: eval/new Function near a network call")
            for m in re.finditer(r"<script[^>]+src=[\"'](https?://[^\"']+)", t):
                if not re.search(r"googletagmanager|google-analytics|gstatic|stripe|recaptcha|maps\.googleapis|apple|plausible|umami|sentry", m.group(1)):
                    hits.append(f"{self.rel(p)}: remote script {m.group(1)}")
        if hits:
            self.warn("remote code", "Apple 2.5.2", "code that can load or call code at runtime",
                      "remove dynamic loading and remote scripts from the shipped bundle, or bundle the script locally",
                      priority="P1", evidence=hits, lesson=lesson)

    def check_demo_account(self):
        src = self.source_text()
        login = re.search(r"signIn|logIn|login\(|signInWithPassword|auth\.sign|LoginScreen|/login", src)
        if not login:
            return
        notes = self.review_notes()
        notes_text = "\n".join(self.text(p) for p in notes)
        lesson = ("Manager 11 1.0.6 (26 Nov 2026): the demo account still had an unconfirmed email, so sign-in asked the reviewer "
                  "for a six-digit code. Manager 11 1.0.1 (2 Sep 2026): the review account was pinned to 'terms not accepted' and "
                  "the Agree button looked dead.")
        if not notes:
            self.warn("demo account", "Apple 2.1 / Play App access",
                      "the app has a login but no review notes file in the repo",
                      "keep store/review-notes.md with the demo account, what to test and how; paste it into App Review Information "
                      "and Play App access, then confirm the field in App Store Connect shows the full text",
                      priority="P1", lesson="CastAway (Nov 2026): the App Store Connect notes field held 28 characters; the 3,705-character notes never got pasted.")
        else:
            if not re.search(r"(user(name)?|email|login)\s*[:=]|demo account|test account|reviewer", notes_text, re.I):
                self.warn("demo account", "Apple 2.1", "review notes do not mention a demo account", priority="P1", evidence=[self.rel(p) for p in notes])
            if len(notes_text.strip()) < 200:
                self.warn("demo account", "Apple 2.1", "review notes are very short; reviewers reject what they cannot find",
                          "explain the main flows, where paid or hidden features are, and any hardware needed", priority="P2")
        gate = re.search(r"verifyOtp|signInWithOtp|one[- ]time (code|password)|verification code|confirm your email|emailConfirmed|"
                         r"email_confirmed|isEmailVerified|two[- ]factor|2fa|totp|magic ?link|sendEmailVerification", src, re.I)
        if gate:
            exempt = re.search(r"no (code|2fa|verification)|pre-?verified|already (confirmed|verified)|bypass|exempt", notes_text, re.I)
            if not exempt:
                self.warn("demo account", "Apple 2.1(a) Information Needed",
                          f"sign-in can ask for a code ({gate.group(0)}) and the review notes do not say the demo account skips it",
                          "pre-confirm the demo account's email, exempt it from 2FA/OTP, seed it with data, and state that in the notes",
                          priority="P1", lesson=lesson)
        self.live("demo account", "Apple 2.1",
                  "sign in as the demo account on a clean device (iPhone AND iPad) right before submitting: no code prompt, "
                  "terms accept works, every gated screen reachable", priority="P1", lesson=lesson)

    def check_physical_demo(self):
        src = self.source_text() + self.config_text() + self.plist_text()
        hw = re.search(r"GoogleCast|react-native-google-cast|capacitor-cast|chromecast|AirPlay|AVRoutePickerView|CoreBluetooth|"
                       r"bluetooth-le|NSLocalNetworkUsageDescription|HealthKit|HomeKit|CoreNFC|nfc|CarPlay|ExternalAccessory|"
                       r"proximity-reader|Tap ?to ?Pay|MatterSupport|wearable|WatchConnectivity", src, re.I)
        if not hw:
            return
        notes_text = "\n".join(self.text(p) for p in self.review_notes())
        has_video = re.search(r"(demo|recording|walkthrough|screen ?cast)[^\n]{0,160}https?://|https?://\S*(youtu\.?be|vimeo|loom\.com)",
                              notes_text, re.I)
        lesson = ("CastAway 1.0.0 (30 Sep 2026): 2.1 Information Needed, Apple asked for a demo video on a physical iPhone showing "
                  "every feature and permission prompt; unanswered for five weeks, which blocked the next release.")
        if not has_video:
            self.fail("demo video", "Apple 2.1 Information Needed",
                      f"app depends on hardware or local devices ({hw.group(0)}) and the review notes have no demo video link",
                      "record the app on a physical iPhone showing every feature and permission prompt (Local Network, notifications, "
                      "third-party terms), host it, and put the link in Notes for Review before submitting",
                      priority="P1", lesson=lesson)
        else:
            self.ok("demo video", "Apple 2.1", "review notes link a demo video")

    def check_gambling_contests(self):
        text = self.source_text() + "\n" + "\n".join(self.text(p) for p in self.listing_files())
        m = re.search(r"\b(poker|casino|slot machines?|pokies|blackjack|roulette|baccarat|sportsbet|wager|betting|bet slip|jackpot|"
                      r"sweepstakes?|win (cash|prizes?|a prize)|prize pool|tipping comp|join now to win|lottery)\b", text, re.I)
        if not m:
            return
        self.live("gambling and contests", "Apple 5.3 / Play Real-Money Gambling, Games and Contests",
                  f"gambling or contest content detected ('{m.group(0)}'): age rating must declare simulated gambling (17+/18+); "
                  "contests need official rules in the app and the listing, a statement that Apple and Google are not sponsors, "
                  "and no purchase to enter; real money needs a licence and geo-restriction; review territory availability",
                  priority="P1",
                  lesson="A poker app (Play, enforced 17 Nov 2026): restricted in some countries under the Real-Money Gambling, Games and "
                         "Contests policy. A football tipping app (21 Jul 2026): 'join now to win' looped back to login during review.")

    def check_version_pinning(self):
        if not self.has_ios():
            return
        ios_committed = any(re.search(r"(^|/)ios/App/App\.xcodeproj/project\.pbxproj$", self.rel(p)) for p in self.files())
        if self.app_kind() == "capacitor" and not ios_committed and re.search(r"cap(acitor)? add ios|npx cap add ios", self.ci_text()):
            if not re.search(r"MARKETING_VERSION|CFBundleShortVersionString|agvtool new-marketing-version|set-marketing-version", self.ci_text()):
                self.warn("version string", "App Store Connect",
                          "ios/ is generated in CI but nothing sets the marketing version, so every build says 1.0",
                          "set MARKETING_VERSION / CFBundleShortVersionString from package.json in CI next to the build-number bump; "
                          "a build only attaches to a version with the same string, and approved versions close their train",
                          priority="P1", lesson="Manager 11 (Sep 2026) and a client shop app (1 Nov 2026).")

    def check_ci_env(self):
        """Gitignored .env + VITE_/EXPO_PUBLIC_ vars read without CI values = white screen."""
        gi = "\n".join(self.text(p) for p in self.files() if os.path.basename(p) == ".gitignore")
        if not re.search(r"(?m)^\.env(\*|\.local)?\s*$|^\*\.env|^\.env\*", gi):
            return
        names = sorted(set(re.findall(r"import\.meta\.env\.(VITE_[A-Z0-9_]+)|process\.env\.(EXPO_PUBLIC_[A-Z0-9_]+)", self.source_text())))
        names = sorted(set(a or b for a, b in names))
        if not names:
            return
        committed = "\n".join(self.text(p) for p in self.files() if re.match(r"\.env\.(production|example|defaults)$", os.path.basename(p)))
        ci = self.ci_text()
        missing = [n for n in names if n not in ci and n not in committed]
        if missing and re.search(r"codemagic|workflow|eas", ci + "x", re.I) and ci.strip():
            self.warn("build env", "Apple 2.1(a)",
                      "build-time variables read by the app are not defined in CI: " + ", ".join(missing[:6]),
                      "define them in the CI environment group (or commit a .env.production for public keys); missing values ship a blank app",
                      priority="P1", lesson="Banh Mi Locator TestFlight build 11 (13 Jul 2026): gitignored .env, white screen on device.")

    def check_push_entitlement(self):
        if not self.has_ios():
            return
        cfg = self.config_text() + self.source_text()
        if not re.search(r"@capacitor/push-notifications|@capacitor-firebase/messaging|firebase/messaging|expo-notifications|"
                         r"registerForRemoteNotifications|OneSignal", cfg):
            return
        ent = self.ci_text() + self.plist_text()
        if "aps-environment" not in ent:
            self.warn("push", "Apple capabilities", "push notifications used but no aps-environment entitlement found",
                      "enable Push on the App ID, regenerate and fetch the provisioning profile, and add aps-environment "
                      "(in CI if ios/ is generated); then update App Privacy (Device ID) and Play Data safety",
                      priority="P1", lesson="Vend16 1.1.0 (27 Oct 2026).")

    def check_restricted_entitlements(self):
        ent = "\n".join(self.text(p) for p in self.files() if p.endswith(".entitlements")) + self.ci_text()
        m = re.findall(r"com\.apple\.developer\.(proximity-reader[\w.-]*|carplay[\w.-]*|usernotifications\.critical-alerts|"
                       r"healthkit\.access|family-controls|networking\.multicast|contacts\.notes|exposure-notification)", ent)
        if m:
            self.warn("entitlements", "Apple distribution", "restricted entitlements need Apple's distribution grant: " + ", ".join(sorted(set(m))),
                      "confirm the entitlement is approved for App Store distribution (not development only) before building",
                      priority="P1", lesson="A client shop app (2 Nov 2026): Tap to Pay was granted for development only, App Store builds failed.")

    def check_signing(self):
        ci = self.ci_text()
        if re.search(r"fetch-signing-files[^\n]*--create", ci) and re.search(r"openssl genrsa|ssh-keygen", ci):
            self.warn("signing", "Apple signing", "CI mints a throwaway certificate key per build",
                      "store one distribution key in CI; Apple allows three distribution certificates and new builds fail once they are used",
                      priority="P2", lesson="Banh Mi Locator CI, Oct 2026.")
        if re.search(r"pod install", ci) and re.search(r"codemagic", ci + " ".join(self.rel(p) for p in self.files()), re.I) and \
                "keychain initialize" not in ci and "xcode-project use-profiles" in ci:
            self.warn("signing", "Apple signing", "Codemagic signs without 'keychain initialize'",
                      "add keychain initialize before fetch-signing-files or codesign fails with errSecInternalComponent", priority="P2")

    def check_old_webview(self):
        if self.app_kind() not in ("capacitor", "cordova"):
            return
        vite = "\n".join(self.text(p) for p in self.files() if re.match(r"vite\.config\.(ts|js|mjs)$", os.path.basename(p)))
        if vite and not re.search(r"build\s*:\s*\{[^}]*target|plugin-legacy", vite, re.S):
            self.warn("old WebViews", "Play quality", "Vite build has no target or legacy plugin; old Android WebViews will not parse the bundle",
                      "set build.target (e.g. ['es2019','chrome61','safari14']) or add @vitejs/plugin-legacy", priority="P2",
                      lesson="A client NZ app (Nov 2026): ?? and ?. in the bundle, splash never hid on older devices.")

    def check_android_permissions(self):
        manifest = "\n".join(self.text(p) for p in self.files() if p.endswith("AndroidManifest.xml"))
        perms = sorted(set(re.findall(r"android\.permission\.(ACCESS_FINE_LOCATION|ACCESS_BACKGROUND_LOCATION|BLUETOOTH_\w+|NFC|"
                                      r"READ_MEDIA_\w+|READ_EXTERNAL_STORAGE|MANAGE_EXTERNAL_STORAGE|QUERY_ALL_PACKAGES|"
                                      r"READ_SMS|SEND_SMS|READ_CALL_LOG|SYSTEM_ALERT_WINDOW|USE_FULL_SCREEN_INTENT|FOREGROUND_SERVICE_\w+)", manifest)))
        if perms:
            self.live("sensitive permissions", "Play permissions declarations",
                      "sensitive Android permissions need a Play Console declaration (and often a video): " + ", ".join(perms),
                      priority="P2", lesson="A client shop app (Nov 2026): Tap to Pay permissions triggered the location and sensitive-permissions forms.")
        if re.search(r"androidx\.camera:camera-\w+:1\.[0-3]\.", self.config_text()):
            self.warn("16 KB pages", "Play 16 KB page size", "old CameraX native libraries are not 16 KB page aligned",
                      "upgrade androidx.camera to 1.4+ (and the NDK/AGP) or Play warns the app may crash on 16 KB devices", priority="P2",
                      lesson="A client app (26 Nov 2026).")

    def check_store_parity(self):
        caps = self.capacitor_configs()
        if not caps:
            return
        ci = self.ci_text()
        for cap in caps:
            mob = os.path.dirname(cap)
            for platform in ("android", "ios"):
                committed = os.path.isdir(os.path.join(mob, platform, "app" if platform == "android" else "App"))
                gen = re.search(r"@capacitor/assets\s+generate[^\n]*(--" + platform + r"\b)", ci) or \
                    re.search(r"@capacitor/assets\s+generate(?!\s+--)", ci)
                if not committed and not gen:
                    self.fail("store parity", "Play Misleading Claims / Apple 2.3",
                              f"{platform}/ is CI-generated but CI never runs '@capacitor/assets generate --{platform}': the build ships "
                              "the default Capacitor icon and splash",
                              "add the asset generation step after cap add", priority="P1",
                              lesson="Manager 11 (8 Aug 2026): Play reviewers installed the default robot icon, rejected as Misleading Claims.")
        self.live("store parity", "Play Misleading Claims",
                  "install the store-track build: home-screen icon, launcher name and first-launch splash must match the listing", priority="P2")

    def check_data_safety(self):
        src = self.source_text() + self.config_text()
        sdks = [
            (r"gtag\s*\(|googletagmanager|firebase[/-]analytics|@capacitor-firebase/analytics|firebase-analytics|\breact-ga\b|ReactGA",
             "Google Analytics / Firebase", "Approximate location (from IP), App activity, Device or other IDs",
             "Usage Data, Identifiers, Coarse Location (analytics)"),
            (r"klaviyo", "Klaviyo", "Email address, App activity, Device or other IDs, Approximate location",
             "Contact Info, Usage Data, Identifiers"),
            (r"api\.mapbox\.com|mapbox|maptiler|tile\.openstreetmap|maps\.googleapis\.com",
             "Map tiles / geocoding", "Approximate or Precise location", "Location (if coordinates leave the device)"),
            (r"\bsentry\b|bugsnag|crashlytics", "Crash reporting", "Crash logs, Diagnostics, Device or other IDs",
             "Diagnostics (crash, performance)"),
            (r"mixpanel|amplitude|analytics\.segment|cdn\.segment|posthog", "Product analytics",
             "App activity, Device or other IDs, Approximate location", "Usage Data, Identifiers"),
            (r"@capacitor-community/admob|google-mobile-ads|GoogleMobileAds|applovin|unity-ads", "Ads SDK",
             "Device or other IDs (Advertising ID), Approximate location, App interactions; Contains ads = Yes",
             "Identifiers (Device ID), Advertising Data, Coarse Location, used for tracking"),
            (r"@capacitor/push-notifications|@capacitor-firebase/messaging|firebase/messaging|expo-notifications|OneSignal|onesignal",
             "Push notifications", "Device or other IDs", "Identifiers (Device ID), app functionality, not tracking"),
            (r"revenuecat|purchases-", "RevenueCat", "Purchase history, Device or other IDs", "Purchases, Identifiers"),
        ]
        found = [(n, play, apple) for pat, n, play, apple in sdks if re.search(pat, src, re.I)]
        if not found:
            return
        self.live("privacy labels", "Play Data safety + Apple App Privacy",
                  "declare what these SDKs send, as collected AND shared: " +
                  "; ".join(f"{n} -> Play: {play} | Apple: {apple}" for n, play, apple in found),
                  priority="P1",
                  lesson="A client incident app (13 Aug 2026): GA4 sent an IP-derived approximate location the Data safety form did not "
                         "declare, update rejected. Manager 11 (Nov 2026) and Vend16 (Oct 2026): labels had to change when ads and push were added.")

    def check_iap(self):
        src = self.source_text() + self.config_text()
        if not re.search(r"StoreKit|Transaction\.updates|SKPaymentQueue|BillingClient|queryProductDetails|capacitor-iap|"
                         r"cordova-plugin-purchase|react-native-iap|expo-in-app-purchases|revenuecat|purchases-|in_app_purchase", src, re.I):
            return
        self.live("in-app purchases", "Apple 3.1.1 / 2.1",
                  "every product must be APPROVED (Apple) / ACTIVE (Play) or production returns an empty store with no error; the "
                  "first consumable AND the first non-consumable must ride on a version submission (add each from the product's page, "
                  "then pick the draft on the version page); each product needs a review screenshot of its own purchase screen; "
                  "Paid Apps agreement, banking and tax must be active; the reviewer's sandbox purchase must succeed against the server they hit",
                  priority="P1",
                  lesson="Manager 11: products created 7 Aug 2026 were never submitted, the store sat empty until 2 Sep. Season Pass (19 Nov 2026): "
                         "FIRST_NON_CONSUMABLE_MUST_BE_SUBMITTED_ON_VERSION, the API cannot attach it.")

    def check_ipad(self):
        if not self.has_ios():
            return
        self.live("iPad", "Apple 2.1 / 2.4.1",
                  "Apple reviews on an iPad Air 11-inch even for iPhone-first apps (10 of our 11 dated rejections in 2026 named an "
                  "iPad). Walk every flow on an iPad simulator or device: sign-up, terms accept, ATT prompt, purchases, the main loop",
                  priority="P1",
                  lesson="Manager 11: Agree button dead on iPad (2 Sep 2026); ATT prompt missing on iPad (28 Nov 2026).")

    def check_own_docs(self):
        """Your own store docs often name the gap before Apple does."""
        hits = []
        for p in self.files():
            r = self.rel(p)
            if not (p.endswith(".md") and re.search(r"(^|/)(store|submission|release|app-?store|play-?store)[^/]*(/|\.md$)", r, re.I)):
                continue
            for i, line in enumerate(self.text(p).splitlines()):
                if re.search(r"\b(gap:|not (yet )?implemented|still open|is a blocker|blocker:|TODO|FIXME)", line) and \
                        re.search(r"guideline|\b[1-5]\.\d|apple|review|play|policy", line, re.I):
                    hits.append(f"{r}:{i + 1}: {line.strip()[:120]}")
        if hits:
            self.warn("own docs", "process", "your store docs record open gaps; resolve them before submitting",
                      priority="P1", evidence=hits,
                      lesson="Manager 11: the store doc named the Guideline 1.2 gap five weeks before Apple rejected it.")

    def check_debug_leftovers(self):
        hits = []
        for p in self.source_files((".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte", ".html", ".dart")):
            for m in re.finditer(r"https?://(localhost|127\.0\.0\.1|10\.0\.2\.2|[\w.-]*ngrok[\w.-]*|[\w.-]*staging[\w.-]*)[^\s\"'`]*", self.text(p)):
                hits.append(f"{self.rel(p)}: {m.group(0)}")
        if hits:
            self.warn("leftovers", "Apple 2.1 / 2.3", "local or staging URLs in shipped source", priority="P2", evidence=hits)

    # ------------------------------------------------------- declarative rules
    def rules(self):
        if "rules" in self._cache:
            return self._cache["rules"]
        rules = []
        paths = [RULES_FILE] + [os.path.join(self.root, ".fat-work", "appstore-lessons.json"),
                                os.path.join(os.path.expanduser("~"), ".fat-agent", "appstore-lessons.json")] + self.lesson_files
        for path in paths:
            if not os.path.isfile(path):
                continue
            try:
                data = json.loads(read(path))
            except ValueError as e:
                self.warn("lessons", "config", f"{path} is not valid JSON ({e})", priority="P3")
                continue
            for r in data.get("rules", []) if isinstance(data, dict) else data:
                if isinstance(r, dict) and r.get("pattern"):
                    r = dict(r)
                    r["_source"] = os.path.basename(path)
                    rules.append(r)
        self._cache["rules"] = rules
        return rules

    def check_rules(self):
        for r in self.rules():
            scope = r.get("scope", "any")
            try:
                pat = re.compile(r["pattern"], re.I)
                unless = re.compile(r["unless"], re.I) if r.get("unless") else None
            except re.error as e:
                self.warn("lessons", "config", f"rule {r.get('id')} has a bad regex ({e})", priority="P3")
                continue
            evidence = []
            if scope == "listing-short":
                for p, val in self.short_listing_fields():
                    if pat.search(val):
                        evidence.append(f"{self.rel(p)}: {val[:80]}")
            else:
                if scope == "listing":
                    targets = [p for p in self.listing_files() if p not in self.review_notes()]
                elif scope == "listing-ios":
                    targets = [p for p in self.listing_files() if self.is_ios_listing(p) and p not in self.review_notes()]
                elif scope == "ui":
                    targets = self.source_files(UI_EXTS)
                    if r.get("platform") == "ios":
                        targets = [p for p in targets if not self.is_android_code(p)]
                        if self.app_kind() == "native-ios":
                            # a native app's web folders are its website, not its UI
                            targets = [p for p in targets if p.endswith((".swift", ".m", ".mm"))]
                elif scope == "source":
                    targets = self.source_files()
                elif scope == "config":
                    targets = [p for p in self.files() if os.path.basename(p) in ("package.json", "Podfile", "pubspec.yaml") or p.endswith((".gradle", ".gradle.kts"))]
                elif scope == "ci":
                    targets = [p for p in self.files() if os.path.basename(p) in ("codemagic.yaml", "codemagic.yml", "eas.json", "Fastfile", "bitrise.yml")
                               or (self.rel(p).startswith(".github/workflows/") and p.endswith((".yml", ".yaml")))]
                else:
                    targets = self.source_files() + self.listing_files()
                for p in targets:
                    t = self.text(p)
                    if unless and unless.search(t):
                        continue
                    pairs = self.listing_copy(p, ios_only=(scope == "listing-ios")) if scope.startswith("listing") else enumerate(t.splitlines(), 1)
                    for i, line in pairs:
                        m = pat.search(line)
                        if m:
                            if scope in ("ui", "source") and re.match(r"\s*(//|#|\*|/\*)", line):
                                continue
                            evidence.append(f"{self.rel(p)}:{i}: {m.group(0)}")
            if evidence:
                status = r.get("status", "warn")
                self.add(status if status in ("fail", "warn") else "warn", r.get("id", "rule"), r.get("guideline", ""),
                         r.get("title", r.get("id", "lesson rule")), r.get("fix", ""), r.get("priority"),
                         evidence=evidence, lesson=r.get("lesson", ""))

    # ------------------------------------------------------------ live checklist
    def live_checklist(self):
        ios, android = self.has_ios(), self.has_android()
        if ios:
            for t in [
                "App Store Connect > App Review: read every open message first. Never resubmit over an unanswered thread "
                "(repeat issues trigger Extended Review warnings)",
                "Check the team/provider name top-right before trusting any App Store Connect page",
                "Agreements: Paid Apps agreement, banking and tax all Active (needed for IAP and paid apps)",
                "Age rating questionnaire answered in full (Advertising, Social Media, AI chatbot, gambling, UGC) and matching the build",
                "App Privacy labels match every SDK in the build",
                "Media Manager: walk every iPhone and iPad size row and every locale; no Android chrome, no trademarks, current UI",
                "1024px icon opaque; name, subtitle and keywords free of prices, 'free' and other platforms",
                "Support URL is a real support page; privacy policy URL loads",
                "App Review Information: demo account, phone, and the FULL notes text pasted (read it back from the page)",
                "Content rights declared; export compliance answered; pricing and availability (territories) set",
                "What's New filled in for every locale",
                "IAP and subscriptions: every product Ready to Submit or Approved, each with its own review screenshot",
            ]:
                self.live("App Store Connect", "console", t, priority="P2")
        if android:
            for t in [
                "Play Console > Policy status: no open issues on the app (target API, gambling, permissions)",
                "Every testing track (closed Alpha, open, internal) carries the new build or is paused: an old release left "
                "active on a test track keeps the target-API flag and blocks updates (Banh Mi Locator, Dec 2026)",
                "Simulated gambling (poker, slots, casino): drop the markets Play restricts from country targeting so the "
                "policy flag clears (Rise Poker, Nov 2026: Algeria, Iran, Libya, Qatar, Syria, Yemen)",
                "Data safety matches every SDK (collected AND shared) and the privacy policy",
                "App content: App access (demo credentials), Ads, Content rating, Target audience, News, Health, Financial features",
                "Trader status declared (required for all developers by February 2027 or apps are removed)",
                "Publishing overview shows no blocking tasks; one production release at a time; managed publishing as intended",
                "Products ACTIVE in Monetize > Products; testers on Google accounts",
            ]:
                self.live("Play Console", "console", t, priority="P2")

    # -------------------------------------------------------------------- run
    def run(self):
        for fn in (self.check_usage_strings, self.check_ios_build_floor, self.check_android_target_sdk, self.check_android_build,
                   self.check_export_compliance, self.check_privacy_manifest, self.check_app_icon, self.check_screenshots,
                   self.check_listing, self.check_account_deletion, self.check_sign_in_with_apple, self.check_donations,
                   self.check_ugc, self.check_ads_and_att, self.check_remote_code, self.check_demo_account,
                   self.check_physical_demo, self.check_gambling_contests, self.check_version_pinning, self.check_ci_env,
                   self.check_push_entitlement, self.check_restricted_entitlements, self.check_signing, self.check_old_webview,
                   self.check_android_permissions, self.check_store_parity, self.check_data_safety, self.check_iap,
                   self.check_ipad, self.check_own_docs, self.check_debug_leftovers, self.check_rules, self.live_checklist):
            try:
                fn()
            except Exception as e:  # one broken check must not hide the others
                self.warn("internal", "preflight", f"{fn.__name__} crashed: {e}", priority="P3")
        self.findings.sort(key=lambda f: ({"fail": 0, "warn": 1, "live": 2, "ok": 3}[f["status"]], PRIORITY_ORDER.get(f["priority"], 9)))
        return self.findings

    def summary(self):
        c = {"fail": 0, "warn": 0, "live": 0, "ok": 0}
        for f in self.findings:
            c[f["status"]] += 1
        return {"root": self.root, "kind": self.app_kind(), "ios": self.has_ios(), "android": self.has_android(),
                "blockers": c["fail"], "warnings": c["warn"], "live_checks": c["live"], "passed": c["ok"],
                "generated": datetime.datetime.now().isoformat(timespec="seconds")}


def http_get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (FAT Agent appstore preflight)"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read(400000).decode("utf-8", "ignore")
    except Exception as e:
        code = getattr(e, "code", None)
        return (code or f"error: {e}"), ""


def to_punchlist(findings):
    """FAT punch-list shaped findings (module appstore) for .fat-work."""
    out = []
    for f in findings:
        if f["status"] in ("fail", "warn"):
            out.append({"module": "appstore", "priority": f["priority"], "title": f["title"], "guideline": f["guideline"],
                        "fix": f["fix"], "evidence": f["evidence"], "lesson": f["lesson"]})
    return out


def render_text(scan):
    s = scan.summary()
    lines = [f"FAT App Store preflight  ->  {s['root']}  ({s['kind']}; iOS {'yes' if s['ios'] else 'no'}, Android {'yes' if s['android'] else 'no'})", ""]
    groups = [("fail", "BLOCKERS (these get you rejected)"), ("warn", "WARNINGS"), ("live", "LIVE CHECKS (consoles and devices, before every submission)"), ("ok", "PASSED")]
    for status, head in groups:
        items = [f for f in scan.findings if f["status"] == status]
        if not items:
            continue
        lines.append(head)
        for f in items:
            tag = {"fail": "FAIL", "warn": "warn", "live": "live", "ok": " ok "}[status]
            lines.append(f"  [{tag}] {f['priority']} {f['guideline']}: {f['title']}")
            for e in f["evidence"][:5]:
                lines.append(f"         at {e}")
            if f["fix"] and status != "ok":
                lines.append(f"         fix: {f['fix']}")
            if f["lesson"] and status in ("fail", "warn"):
                lines.append(f"         why: {f['lesson']}")
        lines.append("")
    lines.append(f"{s['blockers']} blockers, {s['warnings']} warnings, {s['live_checks']} live checks, {s['passed']} passed")
    lines.append("A clean run is necessary, not sufficient: do the live checks, then walk the app on an iPhone AND an iPad.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="FAT App Store preflight: catch App Store and Play rejections before you submit")
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--json", metavar="OUT", help="write findings JSON here ('-' for stdout)")
    ap.add_argument("--lessons", action="append", default=[], help="extra lessons JSON file (repeatable)")
    ap.add_argument("--no-network", action="store_true", help="skip fetching listing URLs")
    ap.add_argument("--quiet", action="store_true", help="no text report")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    scan = Scan(args.project, network=not args.no_network, lesson_files=args.lessons)
    scan.run()
    payload = {"summary": scan.summary(), "findings": scan.findings, "punchlist": to_punchlist(scan.findings)}
    if args.json == "-":
        print(json.dumps(payload, indent=2))
    else:
        if args.json:
            with open(args.json, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        elif os.path.isdir(os.path.join(scan.root, ".fat-work")):
            with open(os.path.join(scan.root, ".fat-work", "appstore.json"), "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        if not args.quiet:
            print(render_text(scan))
    return 1 if scan.summary()["blockers"] else 0


if __name__ == "__main__":
    sys.exit(main())
