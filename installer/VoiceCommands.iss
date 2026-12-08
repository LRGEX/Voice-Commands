; Voice Commands -- per-user Inno Setup script (Inno Setup 6.7.3).
;
; Build it with `py -3 build_installer.py`, never by hand: that script builds the
; app first and always passes the version from version.py with /DAppVersion=
; (this file holds NO version literal, so the version cannot drift).
;
; Everything here is per-user: PrivilegesRequired=lowest, installed under
; %LOCALAPPDATA%\Programs\VoiceCommands, one Start-menu shortcut, one Apps &
; features entry (the Uninstall key Inno writes for {#AppId}), no admin.
;
; Inno documentation used (Inno Setup 6 help, "Setup Script Sections" and
; "Support Functions Reference"):
;   AppId          https://jrsoftware.org/ishelp/index.php?topic=setup_appid
;                  ONE fixed GUID: the same value on every upgrade, and the name
;                  of the HKCU Uninstall subkey.
;   PrivilegesRequired
;                  https://jrsoftware.org/ishelp/index.php?topic=setup_privilegesrequired
;                  "lowest" = never asks for elevation; HKCU only.
;   DefaultDirName https://jrsoftware.org/ishelp/index.php?topic=setup_defaultdirname
;                  {localappdata} is the per-user AppData\Local folder.
;   [InstallDelete]
;                  https://jrsoftware.org/ishelp/index.php?topic=installdeletesection
;                  runs BEFORE [Files] extracts the new build, so it is the
;                  place to wipe the stale Python/DLL payload of an older one.
;   [Files]        https://jrsoftware.org/ishelp/index.php?topic=filessection
;                  ignoreversion recursesubdirs: only the files the NEW build
;                  ships are written; nothing the old build left is removed.
;   [Run]          https://jrsoftware.org/ishelp/index.php?topic=runsection
;                  postinstall + skipifsilent: the finish page launches the app,
;                  a silent install does not.
;   [Registry]     https://jrsoftware.org/ishelp/index.php?topic=registrysection
;                  "ValueType: none" writes NO value at install; uninsdeletevalue
;                  deletes that one value at uninstall (L42: only this value).
;   [Code]         https://jrsoftware.org/ishelp/index.php?topic=codesection
;   PrepareToInstall
;                  https://jrsoftware.org/ishelp/index.php?topic=scriptevents
;                  runs before any file is replaced: the place to end a running
;                  app (a file in use cannot be overwritten).
;   CurUninstallStepChanged / usUninstall
;                  https://jrsoftware.org/ishelp/index.php?topic=scriptevents
;                  runs before the files are removed; usUninstall is the last
;                  point where the app's own .exe still exists.
;   SuppressibleMsgBox
;                  https://jrsoftware.org/ishelp/index.php?topic=isxfunc_suppressiblemsgbox
;                  with /SILENT, /VERYSILENT or /SUPPRESSMSGBOXES it returns the
;                  given default button without showing anything (here: No).
;   Exec           https://jrsoftware.org/ishelp/index.php?topic=isxfunc_exec
;                  ewWaitUntilTerminated waits for the quit request to finish.
;   DelTree        https://jrsoftware.org/ishelp/index.php?topic=isxfunc_deltree
;                  removes the settings folder when the user says Yes.
;
; The /D switches below exist so a TEST can run the whole install/uninstall
; against its own AppId, Run value, events and folders: the defaults are the real
; ones, and a generated uninstaller repeats the Run value NAME and the quit
; arguments COMPILED INTO IT (L42 -- a "test install" would otherwise delete the
; user's real autostart value and could quit his real running app).
;
; Every /D value must be space-free: ISCC cannot carry a space in a /D value even
; when quoted (measured: `/DQuitArgs="--quit --quit-event X"` -> "Unknown
; option: --quit-event"), which is why the argument string is assembled here.

#ifndef AppVersion
  #error AppVersion is required: build with build_installer.py, or pass /DAppVersion=<version>
#endif

#ifndef AppId
  #define AppId "{{B4E1A0C7-3F52-4D8A-9C61-2F6D8E0A7B31}"
#endif
#ifndef AppName
  #define AppName "Voice Commands"
#endif
#ifndef ExeName
  #define ExeName "VoiceCommands.exe"
#endif
#ifndef RunKey
  #define RunKey "Software\Microsoft\Windows\CurrentVersion\Run"
#endif
#ifndef RunValue
  #define RunValue "VoiceCommands"
#endif
#ifndef SettingsFolder
  #define SettingsFolder "VoiceCommands"
#endif
#ifndef ProgramsFolder
  #define ProgramsFolder "{userprograms}"
#endif
#ifndef QuitEvent
  #define QuitEvent ""
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\VoiceCommands"
#endif
#ifndef OutputDir
  #define OutputDir "..\dist"
#endif
#ifndef OutputBaseFilename
  #define OutputBaseFilename "VoiceCommandsSetup-" + AppVersion
#endif

; `--quit` with no event name asks the REAL event; a test names its own.
#define QuitArgs "--quit"
#if QuitEvent != ""
  #define QuitArgs QuitArgs + " --quit-event " + QuitEvent
#endif

[Setup]
AppId={#AppId}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Voice Commands
DefaultDirName={localappdata}\Programs\VoiceCommands
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; The app is ended through its OWN exit path (PrepareToInstall below); Restart
; Manager's WM_CLOSE would only hide the window to the tray (window.py).
CloseApplications=no
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#ExeName}
VersionInfoVersion={#AppVersion}
VersionInfoProductName={#AppName}

[InstallDelete]
; https://jrsoftware.org/ishelp/index.php?topic=installdeletesection
; Inno applies this section before [Files], so an upgrade cannot leave a stale
; _internal (a leftover backports/zstd from an older build crashed the new
; build on startup). ONLY the bundled runtime is named: the user's settings
; under {userappdata}\{#SettingsFolder} are never touched (PrepareToInstall asks).
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Icons]
Name: "{#ProgramsFolder}\{#AppName}"; Filename: "{app}\{#ExeName}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#ExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#ExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
; v3-25: an UPDATE relaunches the app after a silent install, and only then;
; the line above ("/VERYSILENT" in CI and the tests) never launches anything.
Filename: "{app}\{#ExeName}"; Flags: nowait postinstall; Check: HasRelaunchSwitch

[Registry]
; Only the ONE autostart value is removed, and only at uninstall: installing
; creates nothing ("ValueType: none" writes no value). "Start with Windows"
; stays the app's own switch (autostart.py).
Root: HKCU; Subkey: "{#RunKey}"; ValueType: none; ValueName: "{#RunValue}"; Flags: uninsdeletevalue

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
(* v3-25: the in-app updater starts Setup with "/RELAUNCH" so the app comes
   back after the silent install. ParamCount/ParamStr are Inno Setup's own
   functions; case-insensitive, as Windows switches are.
   https://jrsoftware.org/ishelp/index.php?topic=isxfunc_paramcount
   https://jrsoftware.org/ishelp/index.php?topic=isxfunc_paramstr *)
function HasRelaunchSwitch(): Boolean;
var
  I: Integer;
begin
  for I := 1 to ParamCount do
    if Uppercase(ParamStr(I)) = '/RELAUNCH' then
    begin
      Result := True;
      Exit;
    end;
  Result := False;
end;

(* End a running instance through the app's own exit path. `--quit` waits for the
   app to be gone (10 s budget inside quit_request.py, README/BUILD.md) and
   returns 0. Any other exit code is logged and Setup continues: an UPGRADE from
   a build without `--quit` answers 2 (argparse), and Inno's own file-in-use
   handling then takes over. *)
procedure QuitRunningInstance();
var
  Exe: String;
  ResultCode: Integer;
begin
  Exe := ExpandConstant('{app}\{#ExeName}');
  if not FileExists(Exe) then
    Exit;
  if Exec(Exe, '{#QuitArgs}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
    Log(Format('quit request: "%s" %s -> exit code %d', [Exe, '{#QuitArgs}', ResultCode]))
  else
    Log(Format('quit request could not be started: "%s"', [Exe]));
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  QuitRunningInstance();
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  SettingsDir: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    QuitRunningInstance();
    SettingsDir := ExpandConstant('{userappdata}\{#SettingsFolder}');
    if DirExists(SettingsDir) then
    begin
      (* Default No, and a silent uninstall answers No without asking: the
         settings survive /SILENT and /VERYSILENT. *)
      if SuppressibleMsgBox('Also delete your settings?' + #13#10#13#10 +
                            SettingsDir, mbConfirmation, MB_YESNO, IDNO) = IDYES then
        DelTree(SettingsDir, True, True, True);
    end;
  end;
end;
