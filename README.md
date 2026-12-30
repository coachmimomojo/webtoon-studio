# Webtoon Studio

A desktop workspace for human-written, hand-drawn webtoons. Plan scenes in Obsidian, stage your own 3D references in Blender, draw in Krita, and review the scroll before publishing.

## Download and install

Open [GitHub Releases](https://github.com/coachmimomojo/webtoon-studio/releases/latest) and download the file for your computer.

| Computer | Install |
| --- | --- |
| Windows x64 | Run **Webtoon-Studio-Setup-Windows-x64.exe**, then open **Webtoon Studio** from Start. |
| Mac with Apple silicon | If a Mac build is shown in the release assets, open **Webtoon-Studio-macOS-arm64.dmg** and drag the app into Applications. |

Install **Obsidian 1.14 or later**, **Blender 4.3 or later**, and **Krita** separately. The desktop download bundles the runtime. The Windows installer is unsigned and the Mac app is ad hoc signed.

## Workflow walkthrough

https://github.com/user-attachments/assets/ce92f230-05b1-40fa-9ab5-47be316f6610

[Open the 1:41 captioned video in its own tab](https://github.com/user-attachments/assets/ce92f230-05b1-40fa-9ab5-47be316f6610)

The video follows scene work, unplaced panels, and the Asset shelf through to the finished scroll. All story and artwork are made by the artist.

## Start a project

1. Open **Webtoon Studio** and choose **New Project**. Click **Quick Start** for the setup and file handoffs.
2. Open the project’s vault in Obsidian. **Series Plan**, **Episode Plan**, and **Panels.base** are starting points for your own writing, storyboard, and Kanban.
3. Open **Workspace** to switch between the **Draft board**, **Finished proof**, and **Asset shelf**. Use **Save Blender Add-on** to get the add-on for Blender’s **Install from Disk** menu.

## Work in any order

| If you want to work on… | Open… |
| --- | --- |
| The premise, outline, or script | The Series Plan or a scene’s Outline and Script. A scene can exist before it has any panels. |
| A scene comp or loose sketch | Import a comp into the scene or save an unattached sketch on the Asset shelf. |
| A panel idea | Add an unplaced panel and sketch, letter, or draw it. Set its reading order when you know where it belongs. |
| Pacing and workload | Open the Draft board. Review the script, thumbnail sequence, rough balloons, and the panel budget. |
| The finished episode | Open Finished proof, review ordered final PNGs at phone width, and export numbered slices. |

Draft imports keep earlier versions. Rough lettering is for the draft board. Save finished artwork from Krita as the panel PNG. The export uses final PNGs in reading order and reports unplaced panels separately.

To update, use the latest installer and open your existing project folder. The installer and your creative project are separate.

[Build and test from source](docs/DEVELOPMENT.md)
