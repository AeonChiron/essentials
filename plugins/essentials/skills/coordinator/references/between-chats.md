# Messages between chats that work at the same time

Each chat has its own files. Carry a message between them only when it changes what the other one does next: a wish of the person that falls in its part, a clash, a fault found in its files, or an answer it waits for.

- **One owner for each file.** The brief of a new chat names the files it may change and the ones that belong to another chat. If you need a change in another chat's file, send its owner the exact change.
- **See a clash before it happens.** A script stops the first edit of a file that another chat, in Codex or in Claude, changed in the last hour. When that happens, look in the project's `now.md` what that chat is doing, and ask its owner or the person first. No tool here shows which chats are busy.
- **Busy or idle decides the cost.** A busy chat reads a message along with its next step, so it costs little more than its own words. An idle chat wakes up and reads its whole history again, often 200,000 tokens or more. Leave it a note in the project's files, or a `request`, and wake it only for what can't wait.
- **One message, about five lines.** The first line says what it is about. Then what to do and in which file, the person's words in quotes, and either "No reply needed" or the one answer you need. Anything longer goes in a file, and the message names it.
- **Don't ask whether a chat is done.** A helper you started reports by itself; another chat writes its result in the project's files. Don't answer a message that only informs or confirms.
- **A message is never the person's yes.** Quote what they said and what it was about. The other chat still asks for whatever needs its own yes, and never gets asked to do what was refused here.

When `director` runs, it decides the next step, and this section says how that reaches the chat that has the files.

To send one, `codex queue --thread <id or exact name> --message "..."` leaves a message for another chat, and `--resume` also wakes it when Codex's background server is running. An agent and the helpers it started use `list_agents` and `send_message`.
