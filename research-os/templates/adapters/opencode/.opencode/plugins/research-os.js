// research-os plugin for OpenCode: runs the project's write guard before every tool call, and the goal
// contract when a session goes idle. Both call tools/research-os/hook.py; outside a research-os project it does nothing.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";

export const ResearchOS = async ({ client, directory }) => {
  const hook = join(directory, "tools", "research-os", "hook.py");
  const call = (event, payload) => {
    if (!existsSync(hook)) return { status: 0, stdout: "", stderr: "" };
    const r = spawnSync("python3", [hook, event, "--tool", "opencode"], {
      input: JSON.stringify(payload), encoding: "utf8", cwd: directory, timeout: 120000,
    });
    return { status: r.status ?? 0, stdout: r.stdout || "", stderr: r.stderr || "" };
  };
  return {
    "tool.execute.before": async (input, output) => {
      const r = call("pre-tool", { tool: input.tool, args: output.args || {}, cwd: directory });
      if (r.status === 2) throw new Error(r.stderr.trim() || "blocked by the research-os write guard");
    },
    event: async ({ event }) => {
      if (!event || event.type !== "session.idle") return;
      const sid = event.properties && event.properties.sessionID;
      const r = call("stop", { sessionID: sid, cwd: directory });
      let dec = {};
      try { dec = JSON.parse(r.stdout.trim().split("\n")[0] || "{}"); } catch (e) { dec = {}; }
      if (dec.decision !== "block" || !sid) return;
      // Sends the unmet criteria back as the next prompt. This client call is not in the plugin docs: if it fails,
      // the rule in AGENTS.md (run goal.py check-stop before ending a turn) still holds.
      try {
        await client.session.prompt({ path: { id: sid }, body: { parts: [{ type: "text", text: dec.reason }] } });
      } catch (e) { /* best effort */ }
    },
  };
};
