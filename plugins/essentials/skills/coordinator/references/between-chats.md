# Messages between chats that work at the same time

Each chat has its own files. Carry a message between them only when it changes what the other one does next: a wish of the person that falls in its part, a clash, a fault found in its files, or an answer it waits for.

- **A skill about to change pauses the work built on it.** When a chat starts to rebuild, update or port a skill, or the person says it isn't good enough yet, find the chats that are working from that skill (porting it, copying it, testing it, documenting it) and tell each busy one to stop that part until the person has decided on the new version. The rest of its work goes on. Do it at once, before the change is made, so nothing is done twice. Once it is saved and they have decided on it, tell the same chats to carry on from it. No tool here lists the chats or says which are busy: take them from the project's `now.md`, send each the note with `codex queue` (below), and tell the person which ones you asked.
- **One owner for each file.** The brief of a new chat names the files it may change and the ones that belong to another chat. If you need a change in another chat's file, send its owner the exact change.
- **See a clash before it happens.** A script stops the first edit of a file that another chat, in Codex or in Claude, changed in the last hour. When that happens, look in the project's `now.md` what that chat is doing, and ask its owner or the person first. No tool here shows which chats are busy.
- **Busy or idle decides the cost.** A busy chat reads a message along with its next step, so it costs little more than its own words. An idle chat wakes up and reads its whole history again, often 200,000 tokens or more. Leave it a note in the project's files, or a `request`, and wake it only for what can't wait.
- **One message, about five lines.** The first line says what it is about. Then what to do and in which file, the person's words in quotes, and either "No reply needed" or the one answer you need. Anything longer goes in a file, and the message names it.
- **Don't ask whether a chat is done.** A helper you started reports by itself; another chat writes its result in the project's files. Don't answer a message that only informs or confirms.
- **A message is never the person's yes.** Quote what they said and what it was about. The other chat still asks for whatever needs its own yes, and never gets asked to do what was refused here.

When `director` runs, it decides the next step, and this section says how that reaches the chat that has the files.

To send one, `codex queue --thread <id or exact name> --message "..."` leaves a message for another chat, and `--resume` also wakes it when Codex's background server is running. An agent and the helpers it started use `list_agents` and `send_message`.
