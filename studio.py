#!/usr/bin/env python3
import argparse
from pathlib import Path
import sys

from studio.images import export
from studio.project import Project, ProjectError
from studio.web import serve


def main():
    parser = argparse.ArgumentParser(description="Local tools for an artist-made webtoon.")
    parser.add_argument("--project", required=True, type=Path, help="Production project folder")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Create a blank project and its Obsidian vault")
    add = commands.add_parser("add", help="Create blank panel notes in bulk")
    add.add_argument("episode")
    add.add_argument("count", type=int)
    add.add_argument("--scene", default="S01")
    add.add_argument("--unplaced", action="store_true")
    scene = commands.add_parser("scene", help="Create an outline and script without creating panels")
    scene.add_argument("episode")
    scene.add_argument("scene")
    preview = commands.add_parser("serve", help="Open the local scroll preview and exporter")
    preview.add_argument("--port", type=int, default=8765)
    preview.add_argument("--no-browser", action="store_true")
    publish = commands.add_parser("export", help="Preflight and slice an episode")
    publish.add_argument("episode")
    publish.add_argument("--width", type=int, default=800)
    publish.add_argument("--slice-height", type=int, default=1280)
    args = parser.parse_args()
    project = Project(args.project)
    try:
        if args.command == "init":
            project.initialize()
            print(f"Open this Obsidian vault: {project.vault}")
        elif args.command == "add":
            ids = project.add(args.episode, args.scene, args.count, unplaced=args.unplaced)
            print(f"Created {len(ids)} blank notes in {args.episode}: {ids[0]} through {ids[-1]}")
        elif args.command == "scene":
            print(project.add_scene(args.episode, args.scene))
        elif args.command == "serve":
            serve(project, args.port, not args.no_browser)
        else:
            print(export(project, args.episode, args.width, args.slice_height))
    except (OSError, ProjectError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
