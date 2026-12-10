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


## Dialogue
The Dialogue tab is the default view when a project is opened. It displays the unified chronological message stream for the selected run, including sender, recipient, message type, timestamp and queue/delivery state. Select two participants, enter a message and choose Send Message. The message is persisted in the queue. Choose Process Queue to pass queued messages through the current MockAdapter; its test reply is added to the same conversation stream. The queue processor is bounded to 20 messages per click. This is a mock exchange only: it does not send messages to ChatGPT or other real web chats. A run must be RUNNING and at least two participants must exist.


### Simplified message round trip
The main action is now Send and receive reply. After a message is added to the run queue, ChatPair automatically processes the mock queue and refreshes the conversation. The separate Process Queue button remains available as a manual fallback. Participant role labels are localized in the composer. This is still a deterministic MockAdapter demonstration, not an AI-generated answer from a real chat.


### Dialogue run controls
The Dialogue panel shows the current run state, handoff usage (used/maximum), response timeout and total duration limit. Owner controls: Pause, Continue, Finish, Stop. Finish and Stop are terminal actions and require confirmation. HUMAN_REQUIRED remains protected and cannot be bypassed by the ordinary Continue action; only the Human Decision Queue may release that gate. Automatic queue processing is bounded to 20 dispatch attempts per click/send operation and also respects the run handoff limit.

### Participant settings
Open the Participants tab and use Configure on an existing participant to edit the display name, role, instructions and enabled state. Save applies the changes immediately. The participant ID remains stable so existing message and workflow references are preserved. Only Engineer and Customer roles are selectable in this editor.
