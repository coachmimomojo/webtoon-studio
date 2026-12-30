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

[Download the 1:41 captioned MP4](https://github.com/coachmimomojo/webtoon-studio/releases/download/v0.3.0/Webtoon-Studio-Workflow.mp4)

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

## Where to publish your webtoon

All four platforms below offer free self-publishing. The fee column distinguishes the cost to post from optional paid plans and revenue sharing. Image dimensions are in pixels. Details checked December 29, 2026.

| Platform | What to prepare | Episode upload | Creator fees and monetization |
| --- | --- | --- | --- |
| **WEBTOON CANVAS** | Creator nickname, series title and summary, up to two categories, and a content-rating questionnaire. Series thumbnails are **1080 × 1080** (under 500 KB) and **1080 × 1920** (under 700 KB). Episode thumbnail **202 × 142** recommended (under 500 KB). | Use the website uploader. Webtoon Studio's default **800 × 1280** slices match CANVAS sizing. CANVAS can also slice longer images. [Setup](https://webtooncanvas.zendesk.com/hc/en-us/articles/18556588863380-How-to-Publish-on-WEBTOON) · [Rating](https://webtooncanvas.zendesk.com/hc/en-us/articles/48337973227412-WEBTOON-CANVAS-Content-Rating-Updates) · [Thumbnail specs](https://webtooncanvas.zendesk.com/hc/en-us/articles/32913712749588-Designing-Your-Series-Episode-Thumbnails-Sizes-Guidelines-and-Help) · [Image sizing](https://www.webtoons.com/en/notice/detail?noticeNo=1766) | **$0 to publish.** Ad sharing is optional. A series needs over 40,000 global monthly pageviews and over 1,000 subscribers to qualify for ad display. [Ad eligibility](https://webtooncanvas.zendesk.com/hc/en-us/articles/18556915800724-How-can-I-join-the-Ad-Revenue-Sharing-Program) |
| **Tapas** | Series title, URL slug, description, and genre choices. Series thumbnail **300 × 300** and cover **960 × 1440**, each under 2 MB. Add an episode title, a **300 × 300** episode thumbnail, and mature-content labels where applicable. [Series setup](https://help.tapas.io/hc/en-us/articles/1260802043989-Series-Basics-How-to-create-your-series-on-Tapas) | Set export width to **940**. Tapas accepts PNG or JPG with no height limit listed. Its creator guide gives the tighter target of under **2 MB per file** and **20 MB total per episode**. [Episode guide](https://help.tapas.io/hc/en-us/articles/1260802028970-Series-Basics-How-to-publish-a-comic-episode-on-Tapas) · [File size guide](https://www.creators.tapas.io/file-size-guide) | **$0 to publish.** Eligible creators can opt into ads at 100 subscribers on a series. Tapas says creators receive about 70% of ad revenue. [Free publishing](https://help.tapas.io/hc/en-us/articles/115005476687-How-do-I-publish-on-Tapas) · [Ad revenue](https://help.tapas.io/hc/en-us/articles/360007703773-Ad-Revenue) |
| **GlobalComix** | Creator or publisher profile, series title, description and cover, and a title for each release. Choose the vertical-scroll layout. A custom release cover is optional, with **1080 × 1670** recommended. [Publishing setup](https://globalcomix.com/publish) · [Release covers](https://www.youtube.com/watch?v=yv1rG3ke7lc) | Upload numbered PNG or JPG files in order. PDF and ZIP/CBZ are also supported. The platform prepares resized reader versions. [Upload FAQ](https://globalcomix.com/support/faq) | **$0 to publish** on the Free plan. It lists a 65% creator share of subscription revenue and 92% of donations. The optional **$19.99/month** Professional plan lists 70% and 95%, respectively. [Creator pricing](https://globalcomix.com/pricing) |
| **NamiComi** | Creator Profile, title, description, primary language, cover, content rating, and genre. Choose the long-strip format. Add a chapter number and thumbnail. The title and first chapter go through review. [Title setup](https://namicomi.com/en/academy/platform/creators/publish/create-a-title) · [Creator setup](https://namicomi.com/c/academy/platform/creators/publish/start-here) | For long strips, **1,200 px wide or more** is recommended. Limits are **2,000 × 80,000** and **100 MB per image**, plus **250,000 px** of total height and **500 MB per chapter**. [Chapter specs](https://namicomi.com/t/academy/platform/creators/publish/upload-a-chapter) | **$0 to publish.** Standard monetized content has an 85% creator and 15% platform split of net revenue. Payment-processing and payout fees can apply. [Creator overview](https://namicomi.com/en/creators) · [Revenue terms](https://namicomi.com/t/terms/content) · [Payout fees](https://namicomi.com/t/academy/platform/creators/makemoney/get-paid) |

Keep your full-resolution master files. In **Finished proof**, enter the target platform's width and slice height before exporting. Prep cover and thumbnail art separately, and check the uploader's file-size validation before scheduling. If an export exceeds a platform's byte limits, resize or compress copies of the upload images.

To update, use the latest installer and open your existing project folder. The installer and your creative project are separate.

[Build and test from source](docs/DEVELOPMENT.md)
