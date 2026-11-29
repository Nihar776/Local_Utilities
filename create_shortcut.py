"""
create_shortcut.py
Creates native Windows shortcuts (.lnk) for PDF Studio Pro on:
  1. Desktop
  2. Windows Start Menu (optional/included)
  3. Current Project Directory

Uses pythonw.exe so the app launches cleanly without a black console/terminal window,
with the custom application icon.
"""

import os
import sys
import subprocess
from pathlib import Path

def get_pythonw_path() -> Path:
    py_exe = Path(sys.executable)
    # Check next to python.exe
    pythonw = py_exe.parent / "pythonw.exe"
    if pythonw.exists():
        return pythonw
    # Fallback to python.exe
    return py_exe

def create_windows_shortcut(
    shortcut_path: Path,
    target_path: Path,
    arguments: str,
    working_dir: Path,
    icon_path: Path,
    description: str = "PDF Studio Pro"
):
    """Creates a .lnk shortcut using Windows PowerShell WScript.Shell."""
    ps_script = f"""
    $WshShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut('{shortcut_path}')
    $Shortcut.TargetPath = '{target_path}'
    $Shortcut.Arguments = '{arguments}'
    $Shortcut.WorkingDirectory = '{working_dir}'
    $Shortcut.IconLocation = '{icon_path}, 0'
    $Shortcut.Description = '{description}'
    $Shortcut.Save()
    """
    
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"Failed to create shortcut: {result.stderr}")
    print(f"Created shortcut: {shortcut_path}")

def main():
    base_dir = Path(__file__).parent.resolve()
    app_script = base_dir / "app_desktop.py"
    icon_ico = base_dir / "assets" / "icon.ico"
    pythonw = get_pythonw_path()

    if not app_script.exists():
        print(f"Error: Could not find {app_script}")
        sys.exit(1)

    if not icon_ico.exists():
        print(f"Icon not found at {icon_ico}, generating icon first...")
        from generate_icon import create_app_icon
        create_app_icon()

    args = f'"{app_script}"'
    desc = "PDF Studio Pro - Minimalist Native Desktop Toolkit"

    # 1. User Desktop Shortcut
    desktop_dir = Path(os.path.expanduser("~")) / "Desktop"
    if desktop_dir.exists():
        desktop_lnk = desktop_dir / "PDF Studio Pro.lnk"
        create_windows_shortcut(
            shortcut_path=desktop_lnk,
            target_path=pythonw,
            arguments=args,
            working_dir=base_dir,
            icon_path=icon_ico,
            description=desc
        )

    # 2. Local Directory Shortcut (for convenience inside the folder)
    local_lnk = base_dir / "PDF Studio Pro.lnk"
    create_windows_shortcut(
        shortcut_path=local_lnk,
        target_path=pythonw,
        arguments=args,
        working_dir=base_dir,
        icon_path=icon_ico,
        description=desc
    )

    # 3. Start Menu Shortcut (so it shows up in Windows Search)
    appdata = os.environ.get("APPDATA")
    if appdata:
        start_menu_programs = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        if start_menu_programs.exists():
            start_lnk = start_menu_programs / "PDF Studio Pro.lnk"
            create_windows_shortcut(
                shortcut_path=start_lnk,
                target_path=pythonw,
                arguments=args,
                working_dir=base_dir,
                icon_path=icon_ico,
                description=desc
            )

    print("\nAll shortcuts successfully installed!")
    print(f"Target executable: {pythonw}")
    print(f"Icon: {icon_ico}")

if __name__ == "__main__":
    main()
