# Debugging techniques and tools

Open only the part that fits the failure in front of you.

## Backward root-cause tracing

When an error fires deep inside a helper or library:
1. Find the exact bad value at the crash site (e.g., `None`, empty path, wrong ID, stale timestamp).
2. Walk one caller up at a time and ask: *"Where did this value come from?"*
3. Stop only at the first place the value was created or transformed wrongly. Fix it there, not at the final consumer.

## Multi-component boundary instrumentation

When a bug crosses processes (browser -> API -> worker -> database, or CLI -> build -> deploy):
1. Do not guess which layer broke.
2. In a single run, record the exact payload, status, and relevant env/config entering and leaving each boundary.
3. Compare the last good boundary to the first bad boundary. Only read the code inside that one layer.

## Headless runtime introspection (when static reads stall)

Read the live state with the program for that case, instead of adding and removing temporary `print` / `console.log` calls. If the program is missing or fails, say so and fall back on logging at one seam:

- **Backend / CLI stacks (`debugmcp/mcp-debugger`)**: Headless Debug Adapter Protocol (DAP) server (`npx -y @debugmcp/mcp-debugger stdio`) supporting Python (`debugpy`), JS/TS (`js-debug`), Ruby, Rust/C++ (`CodeLLDB`), and others without an IDE. Set a breakpoint or logpoint at the suspect seam and inspect live stack frames and variables directly. Its tools are there only while it is connected as an MCP server, and in the app they are loaded with ToolSearch first (`+mcp-debugger`). To stop at one item of many, give the breakpoint a condition. When the tools are missing and the bug needs them, ask the person whether to connect it: `claude mcp add --scope user mcp-debugger -- npx -y @debugmcp/mcp-debugger stdio` (on Windows `cmd /c npx ...` after the `--`). Python also needs `python -m pip install debugpy`.
- **Web / frontend repos (`ChromeDevTools/chrome-devtools-mcp`)**: Use only on web/UI repos (keep disabled on backend-only repos to save tokens). Read source-mapped console errors, network payloads, and DevTools logpoints directly in an isolated dev profile (`--isolated`). Its command line needs no connection (`npm i -g chrome-devtools-mcp`): `chrome-devtools start --headless --no-usage-statistics --no-performance-crux`, then `chrome-devtools new_page URL`, which prints the errors of loading the page. `get_console_message PAGE MESSAGE` adds the file and line, `list_network_requests PAGE` shows the traffic, and `chrome-devtools stop` at the end, because the browser keeps running. The two flags stop it from sending usage data and page addresses to Google. The app's own browser pane can show an empty console for an error that happened while the page loaded, so an empty console there proves nothing.

## Condition-based waiting (ban flaky sleeps)

Never fix an async race or timing flake by adding `sleep(2)` or `setTimeout(..., 1000)`.
- Wait for the actual observable condition (DOM element state, port listening, file written, event emitted, response received) with a short poll interval and a clear hard timeout that prints the last observed state on failure.

## 4-layer defense-in-depth (for invalid-state bugs)

When bad data slipped through once, guard at the layers that matter so future refactors cannot reintroduce it:
1. **Entry boundary:** reject malformed or missing input at the API, CLI, or parser edge.
2. **Core logic:** enforce invariants where state transitions happen.
3. **Environment guard:** block destructive actions in unsafe contexts (for example, refusing file wipes outside temp directories during tests).
4. **Diagnostic logging:** log enough context on rejection to trace future callers in one look.

## Encode lessons in structure (prevention ladder)

When a bug is part of a recurring class, prevent it at the highest practical rung:
1. **Architecture / API shape** (make the invalid state unrepresentable)
2. **Types / schemas** (catch it at compile or validation time)
3. **Lint / CI check** (catch it automatically before merge)
4. **Automated regression test** (catch it on every run)
5. **Docs / comments** (last resort—only when higher rungs cannot express it)
