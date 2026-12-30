; Installs for the current person only, so it never asks for an administrator password.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
[Setup]
AppId={{7D0B8B52-6E0F-4B4B-9E1C-5B0C1D7A2F31}
AppName=Recipe Box
AppVersion={#AppVersion}
AppPublisher=TristanG115
AppPublisherURL=https://github.com/TristanG115/recipe-box
AppSupportURL=https://github.com/TristanG115/recipe-box/issues
AppCopyright=TristanG115, GNU AGPL 3.0
VersionInfoVersion={#AppVersion}
VersionInfoCompany=TristanG115
VersionInfoDescription=Recipe Box Setup
VersionInfoProductName=Recipe Box
DefaultDirName={%USERPROFILE}\Recipe Box Program
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableWelcomePage=no
DisableDirPage=no
OutputDir=..\dist
OutputBaseFilename=RecipeBoxSetup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\Recipe Box.exe
UninstallDisplayName=Recipe Box
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
SetupLogging=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Messages]
WelcomeLabel2=This puts Recipe Box on your computer and adds an icon to your desktop.%n%nYour recipes are kept in their own folder, so updating or removing the program never touches them.
SelectDirDesc=Where should the program go?
SelectDirLabel3=The program will go in this folder. You can leave it as it is.

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
; version 1.1 added a second icon that opened a folder; there is now only one
Type: files; Name: "{userdesktop}\My Recipes.lnk"

[Files]
Source: "..\dist\Recipe Box\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userdesktop}\Recipe Box"; Filename: "{app}\Recipe Box.exe"
Name: "{userprograms}\Recipe Box"; Filename: "{app}\Recipe Box.exe"

[Registry]
; lets the button on an invitation page open the app
Root: HKCU; Subkey: "Software\Classes\recipebox"; ValueType: string; ValueData: "Recipe Box invitation"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\recipebox"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\recipebox\shell\open\command"; ValueType: string; ValueData: """{app}\Recipe Box.exe"" ""%1"""

[Run]
Filename: "{app}\Recipe Box.exe"; Description: "Open Recipe Box now"; Flags: postinstall nowait skipifsilent
Filename: "{app}\Recipe Box.exe"; Parameters: "--updated"; Flags: nowait; Check: ReadyAgain

[Code]
// A virus scanner reads new files as soon as they are written. A program that starts at that moment cannot load them and shows an error.
// So this waits until nobody has them open, and then until that stays so for a second. It gives up after a minute.
function Free(Name: String): Boolean;
var F: TFileStream;
begin
  Result := True;
  if not FileExists(Name) then exit;
  try F := TFileStream.Create(Name, fmOpenRead or fmShareExclusive); F.Free; except Result := False; end;
end;
function AllFree(): Boolean;
var R: TFindRec; D: String;
begin
  D := ExpandConstant('{app}\');
  Result := Free(D + 'Recipe Box.exe');
  if Result and FindFirst(D + '_internal\*', R) then
    try
      repeat
        if (Pos('.dll', Lowercase(R.Name)) > 0) or (Pos('.pyd', Lowercase(R.Name)) > 0) or (Pos('.zip', Lowercase(R.Name)) > 0) then Result := Free(D + '_internal\' + R.Name);
      until not Result or not FindNext(R);
    finally FindClose(R); end;
end;
function ReadyAgain(): Boolean;
var N, Good: Integer;
begin
  Result := WizardSilent;
  if not Result then exit;
  Good := 0;
  for N := 1 to 240 do begin
    if AllFree() then Good := Good + 1 else Good := 0;
    if Good >= 5 then break;
    Sleep(250);
  end;
  Log('Waited for other programs: ' + IntToStr(N) + ' quarter seconds');
end;

// the app keeps a note of the folder if someone has moved their recipes
function RecipesAre(): String;
begin
  if FileExists(ExpandConstant('{userappdata}\Recipe Box\place.txt')) then Result := 'the folder you chose in Recipe Box'
  else Result := ExpandConstant('{userdocs}\Recipe Box\My Recipes');
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := 'The program goes here:' + NewLine + Space + WizardDirValue + NewLine + NewLine +
    'Your recipes are saved here:' + NewLine + Space + RecipesAre() + NewLine + NewLine +
    'One icon is added to your desktop:' + NewLine + Space + 'Recipe Box' + NewLine + NewLine +
    'Privacy:' + NewLine + Space + 'It looks for updates on GitHub when it opens. It has no ads and no tracking.' + NewLine + Space + 'More: github.com/TristanG115/recipe-box/blob/main/PRIVACY.md';
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpFinished then begin
    WizardForm.FinishedLabel.Height := ScaleY(150);
    WizardForm.FinishedLabel.Caption := 'Recipe Box is ready. Use the Recipe Box icon on your desktop to open it.' + #13#10#13#10 +
      'Your recipes are saved in:' + #13#10 + RecipesAre();
    WizardForm.RunList.Top := WizardForm.FinishedLabel.Top + ScaleY(160);
  end;
end;
