LECTURE SNAP - STITCH UI REFINEMENT

This is based on the first Stitch-based Lecture Snap build. It does not include the rejected V2 OCR/PDF changes.

TECHNOLOGY
- Python
- PySide6
- PyMuPDF

INSTALL DEVELOPMENT DEPENDENCIES
1. Open PowerShell in the extracted project folder.
2. Create and activate a virtual environment:
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
3. Install packages:
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
4. Run:
   python main.py

BUILD WINDOWS EXECUTABLE
PyInstaller is included in requirements.txt. The existing package command is:

   pyinstaller --noconfirm --clean --onefile --windowed --name "Lecture Snap" --icon "assets\app_icon.ico" --add-data "assets;assets" --collect-all pymupdf main.py

STORAGE
- Internal screenshots are stored temporarily under:
  %LOCALAPPDATA%\LectureSnap\Sessions
- The Create New Lecture dialog lets the student choose the PDF export folder.
- Documents is the default PDF export folder.
- The Browse button selects the PDF destination only. It does not change internal screenshot storage.

CAPTURE WORKFLOW
1. Click Capture. A small always-on-top Capture panel opens.
2. Switch to Teams or any other application. The panel remains visible above it.
3. Click Capture Now on that panel.
4. The panel closes and the screen-region selection overlay appears.
5. Drag around the area to capture. Press Esc to cancel.

The capture panel is an independent top-level window. It does not bring the main Lecture Snap window to the foreground after Capture Now is clicked.

SELECTION AND PREVIEW
- Every screenshot card has a visible custom checkbox/tick.
- Clicking a card toggles its selection; Ctrl is not required for multi-selection.
- The Select All checkbox still selects/deselects all pages.
- Move Up and Move Down move one focused page at a time.
- The screenshot preview surface is white with a 2px black border.
- A subtle opacity animation gives selection changes a smoother response.

DIALOGS
- Create New Lecture, Delete Selected Slide(s), Clear All Captured Slides, and the close safeguard use frameless, styled dialogs.
- General information and error messages use the same dialog visual system.
- The native Windows folder picker and Save As dialog remain native Windows dialogs.
- The close safeguard offers Save as PDF & Exit, Discard & Exit, or Cancel.

PDF EXPORT
The existing PDF generation method has been preserved. This update only uses the folder selected in Create New Lecture as the default location in the Save PDF dialog. It does not add OCR or change PDF text/image processing.

FEATURES PRESERVED
- Local screen-region capture
- Global capture shortcut (default Ctrl+Shift+Q)
- Preview screenshots
- Checkbox and click-to-toggle multi-selection (no Ctrl required)
- Select All
- Move one page at a time
- Delete selected screenshots
- Clear All
- Export selected pages, or all pages when nothing is selected
- Right-click screenshot menu
- Shortcut configuration in Settings

NOT INCLUDED
- Lecture history
- Automatic session recovery
- Cloud sync
- OCR layer

SESSION CLEANUP
Before starting a new lecture or closing the app, if screenshots remain, the student can export all pages, discard them, or cancel. After export/discard and continue/exit, the temporary session folder is removed. A normal Export PDF while the application remains open does not delete screenshots.
