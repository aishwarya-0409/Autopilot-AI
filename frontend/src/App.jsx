import { useEffect, useState } from "react";

const API_BASE = "http://localhost:8000/api/v1";

export default function App() {
  const [instruction, setInstruction] = useState("");
  const [parsed, setParsed] = useState(null);
  const [workflows, setWorkflows] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  async function fetchWorkflows() {
    const res = await fetch(`${API_BASE}/workflows`);
    const data = await res.json();
    setWorkflows(data);
  }

  async function fetchLogs() {
    const res = await fetch(`${API_BASE}/logs`);
    const data = await res.json();
    setLogs(data);
  }

  useEffect(() => {
    fetchWorkflows();
    fetchLogs();
  }, []);

  async function parseIntent() {
    if (!instruction.trim()) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/parse-intent`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ instruction }),
      });
      const data = await res.json();
      setParsed(data.workflow);
    } finally {
      setLoading(false);
    }
  }

  async function createWorkflowFromParsed() {
    if (!parsed) return;
    const payload = {
      name: parsed.name,
      instruction,
      schedule_type: parsed.trigger.type,
      schedule_time_utc: parsed.trigger.time_utc,
      action_type: parsed.action.type,
      action_payload: parsed.action.payload ?? {},
      is_active: true,
    };
    await fetch(`${API_BASE}/workflows`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setParsed(null);
    setInstruction("");
    fetchWorkflows();
  }

  async function runWorkflow(workflowId) {
    await fetch(`${API_BASE}/workflows/${workflowId}/run`, { method: "POST" });
    fetchLogs();
  }

  return (
    <div className="container">
      <h1>AutoPilot AI</h1>
      <p>Natural language to autonomous workflow execution.</p>

      <section className="card">
        <h2>Create Workflow</h2>
        <textarea
          rows={4}
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          placeholder='Example: "Send me daily report at 9 PM"'
        />
        <div className="row">
          <button onClick={parseIntent} disabled={loading}>
            Parse Intent
          </button>
          <button onClick={createWorkflowFromParsed} disabled={!parsed}>
            Save Workflow
          </button>
        </div>
        {parsed ? <pre>{JSON.stringify(parsed, null, 2)}</pre> : null}
      </section>

      <section className="card">
        <h2>Workflows</h2>
        {workflows.map((workflow) => (
          <div key={workflow.id} className="item">
            <div>
              <strong>{workflow.name}</strong>
              <div>
                {workflow.schedule_type} at {workflow.schedule_time_utc} UTC | action: {workflow.action_type}
              </div>
            </div>
            <button onClick={() => runWorkflow(workflow.id)}>Run Now</button>
          </div>
        ))}
      </section>

      <section className="card">
        <h2>Execution Logs</h2>
        {logs.map((log) => (
          <div key={log.id} className="item">
            <div>
              <strong>{log.status}</strong> - {log.message}
            </div>
          </div>
        ))}
      </section>
    </div>
  );
}
