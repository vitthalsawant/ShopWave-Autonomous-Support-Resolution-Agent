import React, { useEffect, useMemo, useState } from "https://esm.sh/react@18.3.1";
import { createRoot } from "https://esm.sh/react-dom@18.3.1/client";

const api = {
  async getSummary() {
    const res = await fetch("/api/summary");
    return res.json();
  },
  async seed() {
    const res = await fetch("/api/seed", { method: "POST" });
    return res.json();
  },
  async getTickets() {
    const res = await fetch("/api/tickets");
    return res.json();
  },
  async processTicket(ticketId) {
    const res = await fetch(`/api/tickets/${ticketId}/process`, { method: "POST" });
    return res.json();
  },
  async processAll() {
    const res = await fetch("/api/process-all", { method: "POST" });
    return res.json();
  },
  async getAuditLogs() {
    const res = await fetch("/api/audit-logs");
    return res.json();
  },
};

function App() {
  const [tickets, setTickets] = useState([]);
  const [logs, setLogs] = useState([]);
  const [summary, setSummary] = useState({ tickets: 0, audits: 0, status_breakdown: {} });
  const [loading, setLoading] = useState(false);
  const [activeTicket, setActiveTicket] = useState(null);
  const [statusFilter, setStatusFilter] = useState("all");

  async function refresh() {
    const [t, l, s] = await Promise.all([api.getTickets(), api.getAuditLogs(), api.getSummary()]);
    setTickets(t);
    setLogs(l);
    setSummary(s);
  }

  useEffect(() => {
    refresh();
  }, []);

  const visibleTickets = useMemo(() => {
    if (statusFilter === "all") return tickets;
    return tickets.filter((ticket) => (ticket.status || "new") === statusFilter);
  }, [tickets, statusFilter]);

  const activeLog = useMemo(() => {
    if (!activeTicket) return null;
    return logs.find((item) => item.ticket_id === activeTicket.ticket_id) || null;
  }, [logs, activeTicket]);

  async function onSeed() {
    setLoading(true);
    await api.seed();
    await refresh();
    setLoading(false);
  }

  async function onProcessAll() {
    setLoading(true);
    await api.processAll();
    await refresh();
    setLoading(false);
  }

  async function onProcessOne(ticketId) {
    setLoading(true);
    await api.processTicket(ticketId);
    await refresh();
    setLoading(false);
  }

  return (
    React.createElement("div", { className: "container" },
      React.createElement("div", { className: "header" },
        React.createElement("div", null,
          React.createElement("h1", null, "ShopWave Support Agent Console"),
          React.createElement("div", null, "React UI + FastAPI + MongoDB")
        ),
        React.createElement("div", { className: "row" },
          React.createElement("button", { onClick: onSeed, disabled: loading }, "Seed Mongo"),
          React.createElement("button", { className: "secondary", onClick: onProcessAll, disabled: loading }, "Process All Tickets")
        )
      ),

      React.createElement("div", { className: "card row" },
        React.createElement("span", { className: "pill" }, `Tickets: ${summary.tickets}`),
        React.createElement("span", { className: "pill" }, `Audit Logs: ${summary.audits}`),
        React.createElement("span", { className: "pill" }, `Statuses: ${JSON.stringify(summary.status_breakdown)}`),
        React.createElement("label", null, "Filter: "),
        React.createElement(
          "select",
          { value: statusFilter, onChange: (event) => setStatusFilter(event.target.value) },
          React.createElement("option", { value: "all" }, "All"),
          React.createElement("option", { value: "new" }, "New"),
          React.createElement("option", { value: "replied" }, "Replied"),
          React.createElement("option", { value: "escalated" }, "Escalated")
        )
      ),

      React.createElement("div", { className: "card" },
        React.createElement("h3", null, "Tickets"),
        React.createElement("table", null,
          React.createElement("thead", null,
            React.createElement("tr", null,
              React.createElement("th", null, "Ticket"),
              React.createElement("th", null, "Customer"),
              React.createElement("th", null, "Subject"),
              React.createElement("th", null, "Status"),
              React.createElement("th", null, "Actions")
            )
          ),
          React.createElement("tbody", null,
            visibleTickets.map((ticket) =>
              React.createElement("tr", { key: ticket.ticket_id },
                React.createElement("td", null, ticket.ticket_id),
                React.createElement("td", null, ticket.customer_email || ticket.email || "-"),
                React.createElement("td", null, ticket.subject || "-"),
                React.createElement("td", null, ticket.status || "new"),
                React.createElement("td", { className: "row" },
                  React.createElement("button", { onClick: () => onProcessOne(ticket.ticket_id), disabled: loading }, "Process"),
                  React.createElement("button", { className: "secondary", onClick: () => setActiveTicket(ticket) }, "View")
                )
              )
            )
          )
        )
      ),

      activeTicket && React.createElement("div", { className: "card" },
        React.createElement("div", { className: "row", style: { justifyContent: "space-between" } },
          React.createElement("h3", null, `Ticket Details: ${activeTicket.ticket_id}`),
          React.createElement("button", { className: "secondary", onClick: () => setActiveTicket(null) }, "Close")
        ),
        React.createElement("pre", null, JSON.stringify(activeTicket, null, 2)),
        React.createElement("h4", null, "Latest Audit"),
        React.createElement("pre", null, JSON.stringify(activeLog || { message: "No audit log yet for this ticket." }, null, 2))
      )
    )
  );
}

const root = createRoot(document.getElementById("root"));
root.render(React.createElement(App));
