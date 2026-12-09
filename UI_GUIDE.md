# ChatPair Control - User Guide

## Purpose
The redesigned interface follows a simple flow: create a project, add participants, start a demonstration run, and inspect its progress. Routine use does not require JSON editing or knowledge of internal identifiers.

## Connect
1. Run `scripts/start-local.ps1`.
2. Open `http://127.0.0.1:8000/`.
3. Enter the access token printed in the local terminal. The token stays in the current tab memory.

## Project workflow
1. Create a project and optionally enter a description.
2. On Participants, add an Engineer and a Customer. These are local placeholder participants, not real web chats.
3. On Overview, select Start Work. ChatPair creates a demonstration run with one stage and one task assigned to the Engineer.
4. Review the workflow on the Work tab.
5. Diagnostics contains transcript, activity, audit, pending decisions and manual run-state controls.

## Current limitation
The application uses `MockAdapter`. It does not connect to ChatGPT or relay messages between ordinary chats. The sample workflow validates the interface and Core only. Live transport remains gated until a supported and authorized integration method is established.

## Run statuses
Created, Initializing, Running, Paused, Human Required, Completed, Failed and Stopped are shown as readable labels in the workspace.
