# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop (Windows 10/11, CustomTkinter; not one of Impeccable's web/ios/android/adaptive values — judged from rendered screenshots, refined in CustomTkinter)

## Users
PC gamers on Windows who want hands-free clips and shortcuts while playing (user answer 2026-12-12: "both equally" — the developer's own daily gaming tool AND a public product on GitHub Releases with an in-app self-updater). The main job: say a short phrase mid-game and have the right key or action fire, reliably, with zero false triggers, without leaving the game.

## Product Purpose
Voice Commands is an offline voice trigger: a spoken phrase (default "discord clip that") fires an action (hotkey such as Discord's Alt+C clip, media key, typed text, launch an app, open a URL). It replaced VoiceAttack, which false-triggered on Arabic speech. Success = every intended phrase fires, nothing else ever does, and the user never has to look at the app while playing.

## Positioning
Fully offline (Vosk small English model, nothing leaves the PC) and grammar-restricted: the recognizer only knows the user's own phrases plus "[unk]", so other speech — including other languages — cannot trigger anything. Per-command confidence, cooldown, app filter (only in chosen games), aliases and silence re-fire.

## Operating Context
Runs from the Windows tray and starts with Windows. Used during full-screen games; the window is opened only to set up commands, pick the microphone, check the last trigger and the live mic level, or update. A global pause hotkey (Win32 RegisterHotKey, no keyboard hook — anti-cheat safe) toggles listening without opening the window. English and Arabic keyboard layouts in use.

## Capabilities and Constraints
- Window: header (animated logo while listening, title/subtitle, master Listening switch) and 3 tabs — Activity (banners, last trigger with keycaps, live mic meter, recent triggers), Commands (cards with ON/OFF, action summary, badges, Test; inline editor with action type, hotkey recorder, confidence, cooldown, app filter, aliases, silence re-fire), Settings (Microphone, General, Backup, Updates, About).
- Tech: Python + CustomTkinter on the Tk main thread only; pystray tray icon; dark / light / system theme; design tokens in `ui_theme.py` (from `design/ui-v2.html`).
- Constraints: recognition logic is frozen unless the user asks; no global keyboard hook; offline; Tk thread must never block; every change ships through the forge loop with tests.

## Brand Commitments
Name "Voice Commands". Logo: mark E "Solid key" — static green V (tray: green listening / grey paused / red error), animated V → bouncing bars + halo in the window header while listening. "Developed by" + LRGEX logo in About.

## Evidence on Hand
Shipped app (GitHub Releases, LRGEX/Voice-Commands, v2.4.1), `design/ui-v2.html` mockup, `assets/lrgex-logo-*.png`. No user testimonials or usage data — do not invent any.

## Product Principles
1. Never trigger by mistake: precision beats convenience.
2. Invisible while gaming: tray-first, the window is for setup and checking.
3. Offline and private by design.
4. Clear state at a glance: listening / paused / error must be obvious.
5. Safe for games: no hooks or injection that anti-cheat could flag.
