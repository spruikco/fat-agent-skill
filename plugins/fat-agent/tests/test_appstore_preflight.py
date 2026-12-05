"""Tests for appstore_preflight.py. Every fixture reproduces a real rejection."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import appstore_preflight as ap  # noqa: E402


def make(tmp_path, files):
    for rel, body in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, bytes):
            p.write_bytes(body)
        else:
            p.write_text(body, encoding="utf-8")
    return str(tmp_path)


def run(root, **kw):
    s = ap.Scan(root, network=False, **kw)
    s.run()
    return s


def has(scan, status, needle):
    return any(f["status"] == status and needle.lower() in (f["title"] + " " + f["guideline"]).lower() for f in scan.findings)


CAP_PKG = json.dumps({"dependencies": {"@capacitor/core": "8.0.0", "@capacitor/ios": "8.0.0", "@capacitor/android": "8.0.0"}})
PLIST = "<plist><key>ITSAppUsesNonExemptEncryption</key><false/></plist>"


def base(extra=None):
    files = {"package.json": CAP_PKG, "ios/App/App/Info.plist": PLIST, "capacitor.config.ts": "export default { appId: 'x' }"}
    files.update(extra or {})
    return files


# ----------------------------------------------------------- 3.1.1 tip jar
def test_tip_jar_link_is_a_blocker(tmp_path):
    s = run(make(tmp_path, base({"src/Profile.tsx": '<a href="https://buymeacoffee.com/bml">Buy us a banh mi</a>'})))
    assert has(s, "fail", "donation or tip link")
    f = next(f for f in s.findings if f["check"] == "tip jar")
    assert f["priority"] == "P0" and "TWICE" in f["lesson"]


def test_tip_jar_hidden_on_native_passes(tmp_path):
    body = "if (!Capacitor.isNativePlatform()) {\n  show('https://ko-fi.com/x')\n}"
    s = run(make(tmp_path, base({"src/Profile.tsx": body})))
    assert not has(s, "fail", "donation")
    assert has(s, "ok", "donation link hidden")


# ---------------------------------------------------------------- 1.2 UGC
def test_ugc_without_precautions_fails(tmp_path):
    s = run(make(tmp_path, base({"src/Chat.tsx": "function ChatRoom(){ createPost(); } // forum post\nconst userBio = ''"})))
    f = next(f for f in s.findings if f["check"] == "user-generated content")
    assert f["status"] == "fail" and f["priority"] == "P0"
    assert "report" in f["title"] and "block" in f["title"]


def test_ugc_with_all_precautions_passes(tmp_path):
    body = ("ChatRoom createPost reportContent blockUser acceptedTerms profanity filter")
    s = run(make(tmp_path, base({"src/Chat.tsx": body})))
    assert has(s, "ok", "terms, filter, report and block")


def test_code_comments_are_not_ugc(tmp_path):
    s = run(make(tmp_path, base({"src/a.ts": "// comments here\nwindow.postMessage('x')\n/* comment */"})))
    assert not any(f["check"] == "user-generated content" for f in s.findings)


# -------------------------------------------------------- 5.2.1 trademarks
def test_trademark_in_listing_fails(tmp_path):
    s = run(make(tmp_path, base({"store/listing.md": "Subtitle: Run your club to World Cup glory"})))
    assert has(s, "fail", "protected brand")


# ------------------------------------------------------- 2.3.7 price words
def test_free_in_subtitle_fails(tmp_path):
    s = run(make(tmp_path, base({"fastlane/metadata/en-AU/subtitle.txt": "Free Texas Hold'em poker"})))
    assert has(s, "fail", "price or 'free'")


def test_free_in_description_is_fine(tmp_path):
    s = run(make(tmp_path, base({"fastlane/metadata/en-AU/description.txt": "Free to play with optional upgrades."})))
    assert not has(s, "fail", "price or 'free'")


# ------------------------------------------------ 2.3.10 other platforms
def test_android_in_ios_listing_fails_but_play_section_ok(tmp_path):
    doc = ("# Store copy\n\n## App Store\n\n### Description\n\n```\nGreat on iPhone.\n```\n\n"
           "## Google Play\n\n### Full description\n\n```\nAndroid 8 or later with Google Play services.\n```\n")
    s = run(make(tmp_path, base({"store/release-copy.md": doc})))
    assert not has(s, "fail", "another platform")
    doc2 = doc.replace("Great on iPhone.", "Also on Google Play.")
    s2 = run(make(tmp_path, base({"store/release-copy.md": doc2})))
    assert has(s2, "fail", "another platform")


def test_commentary_outside_fences_is_ignored(tmp_path):
    doc = "# Listing\n\nThe description never names Google Play.\n\n### Description\n\n```\nTrack purchases.\n```\n"
    s = run(make(tmp_path, base({"store/appstore.md": doc})))
    assert not has(s, "fail", "another platform")


# ------------------------------------------------------- ads, ATT, rating
def test_ads_need_att_and_age_rating(tmp_path):
    pkg = json.loads(CAP_PKG)
    pkg["dependencies"]["@capacitor-community/admob"] = "7.0.0"
    s = run(make(tmp_path, base({"package.json": json.dumps(pkg), "src/ads.ts": "AdMob.showBanner()"})))
    assert has(s, "fail", "no App Tracking Transparency request")
    assert any(f["status"] == "live" and "Advertising = Yes" in f["title"] for f in s.findings)


def test_att_gated_behind_phone_banner_warns(tmp_path):
    body = "if (isPhone && bannerLoaded) {\n  await AppTrackingTransparency.requestPermission(); requestTrackingAuthorization()\n}"
    s = run(make(tmp_path, base({"src/ads.ts": body, "ios/App/App/Info.plist": PLIST + "NSUserTrackingUsageDescription"})))
    assert has(s, "warn", "ATT request sits behind")


# ------------------------------------------------------------ demo account
def test_otp_without_exemption_warns(tmp_path):
    files = base({"src/auth.ts": "supabase.auth.signInWithPassword(); supabase.auth.verifyOtp()",
                  "store/review-notes.md": "Demo account\nusername: appreviewer\n" + "Walk the club screens. " * 12})
    s = run(make(tmp_path, files))
    assert has(s, "warn", "ask for a code")


def test_otp_with_exemption_in_notes_passes(tmp_path):
    files = base({"src/auth.ts": "signInWithPassword(); verifyOtp()",
                  "store/review-notes.md": "Demo account username: appreviewer. Pre-verified, no code needed. " * 4})
    s = run(make(tmp_path, files))
    assert not has(s, "warn", "ask for a code")


def test_login_without_review_notes_warns(tmp_path):
    s = run(make(tmp_path, base({"src/auth.ts": "signInWithPassword()"})))
    assert has(s, "warn", "no review notes file")


# ------------------------------------------------------------- demo video
def test_cast_app_needs_demo_video(tmp_path):
    files = base({"src/cast.ts": "import GoogleCast from 'react-native-google-cast'",
                  "store/review-notes.md": "Open the test page https://example.org/test.mp4 and cast it."})
    s = run(make(tmp_path, files))
    assert has(s, "fail", "no demo video link")


def test_cast_app_with_demo_video_passes(tmp_path):
    files = base({"src/cast.ts": "GoogleCast",
                  "store/review-notes.md": "Demo video on a physical iPhone: https://youtu.be/abc123"})
    s = run(make(tmp_path, files))
    assert has(s, "ok", "demo video")


# ------------------------------------------------------------ 2.5.2 remote
def test_remote_url_shell_warns_once(tmp_path):
    cfg = "export default { server: { url: 'https://app.example.com/app?native=1' } }"
    files = base({"capacitor.config.ts": cfg, "ios/App/App/capacitor.config.json": '{"server":{"url":"https://app.example.com"}}'})
    s = run(make(tmp_path, files))
    hits = [f for f in s.findings if f["check"] == "remote code" and "loads the whole UI" in f["title"]]
    assert len(hits) == 1


def test_live_update_plugin_warns(tmp_path):
    pkg = json.loads(CAP_PKG)
    pkg["dependencies"]["@capgo/capacitor-updater"] = "6.0.0"
    s = run(make(tmp_path, base({"package.json": json.dumps(pkg)})))
    assert has(s, "warn", "over-the-air update plugin")


# -------------------------------------------------------- usage strings
def test_missing_camera_string_is_p0(tmp_path):
    s = run(make(tmp_path, base({"src/Profile.tsx": '<input type="file" accept="image/*">'})))
    f = next(f for f in s.findings if f["check"] == "usage strings" and f["status"] == "fail")
    assert f["priority"] == "P0" and "Take Photo" in f["lesson"]


def test_stripe_sdk_needs_camera_key(tmp_path):
    pkg = json.loads(CAP_PKG)
    pkg["dependencies"]["@stripe/stripe-react-native"] = "0.40.0"
    s = run(make(tmp_path, base({"package.json": json.dumps(pkg)})))
    assert has(s, "fail", "Stripe")


def test_xcodegen_project_yml_counts_as_plist(tmp_path):
    files = {"project.yml": "info:\n  properties:\n    NSLocalNetworkUsageDescription: find your TV\n    ITSAppUsesNonExemptEncryption: false\n",
             "App/Cast.swift": "import GoogleCast", "App/Info.plist": "<plist/>"}
    s = run(make(tmp_path, files))
    assert not has(s, "fail", "NSLocalNetworkUsageDescription")


# --------------------------------------------------------- Play target API
def test_old_capacitor_android_fails_target_api(tmp_path):
    pkg = json.loads(CAP_PKG)
    pkg["dependencies"]["@capacitor/android"] = "6.1.0"
    s = run(make(tmp_path, base({"package.json": json.dumps(pkg)})))
    assert has(s, "fail", "targets API 34")


def test_gradle_target_36_passes(tmp_path):
    s = run(make(tmp_path, base({"android/variables.gradle": "ext { targetSdkVersion = 36 }"})))
    assert has(s, "ok", "targetSdk 36")


# ------------------------------------------------------- gambling/contests
def test_poker_app_gets_gambling_live_check(tmp_path):
    s = run(make(tmp_path, base({"src/Table.tsx": "<h1>Texas Hold'em poker</h1>"})))
    assert any(f["status"] == "live" and "gambling" in f["check"] for f in s.findings)


def test_time_slot_is_not_gambling(tmp_path):
    s = run(make(tmp_path, base({"src/Booking.tsx": "pick a time slot"})))
    assert not any("gambling" in f["check"] for f in s.findings)


# ------------------------------------------------------------- own docs
def test_open_gap_in_store_doc_warns(tmp_path):
    s = run(make(tmp_path, base({"store/appstore.md": "Guideline 1.2 gap: no block user yet"})))
    assert has(s, "warn", "store docs record open gaps")


def test_ad_blocker_wording_is_not_a_gap(tmp_path):
    s = run(make(tmp_path, base({"store/appstore.md": "Do not add ad blocker to the keywords (Apple review)."})))
    assert not has(s, "warn", "store docs record open gaps")


# --------------------------------------------------------- support URL 1.5
def test_support_url_without_contact_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(ap, "http_get", lambda u: (200, "<html><h1>Forums</h1><p>Latest threads</p></html>"))
    root = make(tmp_path, base({"store/listing.md": "Support URL: https://game.example/forums/support"}))
    s = ap.Scan(root, network=True)
    s.run()
    assert has(s, "fail", "no way to contact support")


def test_support_url_with_email_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(ap, "http_get", lambda u: (200, "<p>Email hello@example.com</p>"))
    root = make(tmp_path, base({"store/listing.md": "Support URL: https://example.com/support"}))
    s = ap.Scan(root, network=True)
    s.run()
    assert has(s, "ok", "has contact details")


# ----------------------------------------------------------- app icon
def test_icon_with_alpha_fails(tmp_path):
    PIL = pytest.importorskip("PIL.Image")
    p = tmp_path / "ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    PIL.new("RGBA", (1024, 1024), (255, 0, 0, 0)).save(str(p))
    p2 = tmp_path / "ios/App/App/Assets.xcassets/AppIcon.appiconset/icon-1024.png"
    PIL.new("RGBA", (1024, 1024), (255, 0, 0, 0)).save(str(p2))
    s = run(make(tmp_path, base()))
    assert has(s, "fail", "transparent")


# ---------------------------------------------------- lessons are data
def test_private_lessons_file_is_merged(tmp_path):
    lessons = {"rules": [{"id": "house-no-crest", "guideline": "Apple 5.2.1", "scope": "ui", "pattern": "Leongatha FC crest",
                          "status": "fail", "priority": "P1", "title": "real club crest in the UI", "lesson": "private"}]}
    files = base({"src/Club.tsx": "<img alt='Leongatha FC crest'>", ".fat-work/appstore-lessons.json": json.dumps(lessons)})
    s = run(make(tmp_path, files))
    assert has(s, "fail", "real club crest")


def test_bundled_rules_file_is_valid():
    data = json.load(open(ap.RULES_FILE, encoding="utf-8"))
    import re
    for r in data["rules"]:
        re.compile(r["pattern"])
        assert r["status"] in ("fail", "warn") and r["priority"] in ("P0", "P1", "P2", "P3")
        assert r.get("lesson"), r["id"]
        assert "—" not in json.dumps(r, ensure_ascii=False) and "–" not in json.dumps(r, ensure_ascii=False)


# ------------------------------------------------------------- outputs
def test_json_and_exit_code(tmp_path, capsys):
    root = make(tmp_path, base({"src/Profile.tsx": "https://buymeacoffee.com/x"}))
    out = tmp_path / "out.json"
    code = ap.main([root, "--no-network", "--json", str(out), "--quiet"])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert code == 1 and data["summary"]["blockers"] >= 1
    assert any(p["module"] == "appstore" for p in data["punchlist"])


def test_clean_project_exits_zero(tmp_path):
    root = make(tmp_path, {"README.md": "nothing here"})
    assert ap.main([root, "--no-network", "--quiet"]) == 0


def test_ipad_live_check_always_present_for_ios(tmp_path):
    s = run(make(tmp_path, base()))
    assert any(f["check"] == "iPad" for f in s.findings)


# ------------------------------------------- Dec 2026: Banh Mi Locator 1.2.2
OTA_PKG = json.dumps({"dependencies": {"@capacitor/core": "6.2.0", "@capacitor/ios": "6.2.0", "@capacitor/android": "6.2.0",
                                       "@capacitor/app": "6.0.2", "@capgo/capacitor-updater": "6.50.2"}})


def test_ota_updater_in_ios_build_is_a_blocker(tmp_path):
    s = run(make(tmp_path, base({"package.json": OTA_PKG,
                                 "capacitor.config.ts": "export default { appId: 'x', plugins: { CapacitorUpdater: { autoUpdate: true } } }"})))
    f = next(f for f in s.findings if f["check"] == "remote code" and f["status"] == "fail")
    assert f["priority"] == "P0" and "includePlugins" in f["fix"]


def test_ota_updater_excluded_from_ios_passes(tmp_path):
    cfg = "export default { appId: 'x', ios: { includePlugins: ['@capacitor/app'] }, plugins: {} }"
    s = run(make(tmp_path, base({"package.json": OTA_PKG, "capacitor.config.ts": cfg})))
    assert not any(f["check"] == "remote code" and f["status"] == "fail" for f in s.findings)
    assert has(s, "ok", "excluded from the iOS build")


def test_min_sdk_below_24_fails_play_protection(tmp_path):
    s = run(make(tmp_path, base({"android/variables.gradle": "ext {\n    minSdkVersion = 23\n    targetSdkVersion = 36\n}",
                                 "android/capacitor-cordova-android-plugins/build.gradle": "minSdkVersion 22"})))
    f = next(f for f in s.findings if f["check"] == "Play minSdk")
    assert f["status"] == "fail" and "23" in f["title"]


def test_min_sdk_ignores_plugin_modules(tmp_path):
    s = run(make(tmp_path, base({"android/variables.gradle": "ext {\n    minSdkVersion = 24\n}",
                                 "android/capacitor-cordova-android-plugins/build.gradle": "minSdkVersion 22"})))
    assert not any(f["check"] == "Play minSdk" for f in s.findings)


def test_release_without_r8_warns(tmp_path):
    gradle = ("android {\n    signingConfigs {\n        release {\n            storeFile file('x')\n        }\n    }\n"
              "    buildTypes {\n        release {\n            minifyEnabled false\n        }\n    }\n}")
    s = run(make(tmp_path, base({"android/app/build.gradle": gradle, "android/variables.gradle": "minSdkVersion = 24"})))
    assert has(s, "warn", "R8 off")


def test_ugc_terms_acknowledged_when_posting_counts(tmp_path):
    src = ("function WriteReview(){ submitReview() } const avatarUpload = 1\n"
           "// reportReview flag, blockUser, moderation queue\n"
           "<p>By posting you agree to our Terms and that your review contains no objectionable or abusive content.</p>")
    s = run(make(tmp_path, base({"src/WriteReview.tsx": src})))
    assert not has(s, "fail", "terms (EULA)")


def test_audit_docs_are_not_listing_copy(tmp_path):
    s = run(make(tmp_path, base({"store-assets/REVIEW-COUNCIL.md": "# Council\nAndroid CI fails. TODO fix\n",
                                 "store-assets/store-listing.md": "## Release plan\n- **Android:** signed AAB to Play\n"})))
    assert not has(s, "fail", "mentions another platform")
    assert not has(s, "fail", "placeholder")
