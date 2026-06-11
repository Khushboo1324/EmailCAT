import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { formatDistanceToNow } from "date-fns";

import { fetchInboxSnapshot, type InboxSnapshot } from "../lib/api";
import type { EmailMessage } from "../types/email";

const fallbackSnapshot: InboxSnapshot = {
  syncing: false,
  lastSyncedAt: new Date().toISOString(),
  messages: [
    {
      id: "demo-1",
      threadId: "t1",
      from: "sales@acme.io",
      subject: "Contract Renewal Follow-up",
      snippet:
        "Hi there, checking in on the renewal paperwork your team mentioned...",
      receivedAt: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
      category: "needs_reply",
      replyable: true,
      replySuggestion: {
        model: "gpt-4o-mini",
        generatedAt: new Date().toISOString(),
        confidence: 0.82,
        content:
          "Hi Alex,\n\nThanks for following up. We're finalizing the renewal this week and will send the signed contract by Friday.\n\nBest,\nJamie",
      },
    },
    {
      id: "demo-2",
      threadId: "t2",
      from: "newsletter@weeklytech.com",
      subject: "Your Weekly Tech Digest",
      snippet:
        "Latest stories on AI infrastructure, developer tooling, and more...",
      receivedAt: new Date(Date.now() - 1000 * 60 * 90).toISOString(),
      category: "newsletter",
      replyable: false,
    },
    {
      id: "demo-3",
      threadId: "t3",
      from: "ceo@contoso.com",
      subject: "Client escalation update",
      snippet:
        "Need to know timeline for the fix; the client expects a response tonight...",
      receivedAt: new Date(Date.now() - 1000 * 60 * 120).toISOString(),
      category: "important",
      replyable: true,
      replySuggestion: {
        model: "gpt-4o-mini",
        generatedAt: new Date().toISOString(),
        confidence: 0.65,
        content:
          "Hi Taylor,\n\nThanks for flagging this. Engineering is validating the patch now and will confirm deployment ETA within the next two hours.\n\nI'll keep you updated.\n\nBest,\nJamie",
      },
    },
    {
      id: "demo-4",
      threadId: "t4",
      from: "billing@vendor.io",
      subject: "Invoice INV-2309 is due next week",
      snippet:
        "Please process payment for the attached statement before Friday.",
      receivedAt: new Date(Date.now() - 1000 * 60 * 240).toISOString(),
      category: "finance",
      replyable: false,
    },
    {
      id: "demo-5",
      threadId: "t5",
      from: "hr@company.com",
      subject: "Interview schedule confirmation",
      snippet: "Looking forward to meeting the candidate tomorrow at 3 PM.",
      receivedAt: new Date(Date.now() - 1000 * 60 * 300).toISOString(),
      category: "hr",
      replyable: true,
    },
    {
      id: "demo-6",
      threadId: "t6",
      from: "support@acmecloud.com",
      subject: "Ticket #1149 - outage resolved",
      snippet: "We have restored service. Let us know if issues persist.",
      receivedAt: new Date(Date.now() - 1000 * 60 * 360).toISOString(),
      category: "support",
      replyable: true,
    },
  ],
};

function useInbox() {
  return useQuery({
    queryKey: ["inbox", "snapshot"],
    queryFn: fetchInboxSnapshot,
    staleTime: 30_000,
    placeholderData: fallbackSnapshot,
    retry: false,
  });
}

function computeCategoryStats(messages: EmailMessage[]) {
  return messages.reduce<Record<string, number>>((acc, message) => {
    acc[message.category] = (acc[message.category] ?? 0) + 1;
    return acc;
  }, {});
}

function MessageCard({ message }: { message: EmailMessage }) {
  return (
    <article className="rounded-xl border border-neutral-200 bg-white p-4 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-wide text-neutral-500">
            {message.category.replace("_", " ")}
          </p>
          <h3 className="mt-1 text-base font-semibold text-neutral-900">
            {message.subject}
          </h3>
          <p className="mt-1 text-sm text-neutral-600">{message.snippet}</p>
        </div>
        <span className="text-xs text-neutral-500">
          {formatDistanceToNow(new Date(message.receivedAt), {
            addSuffix: true,
          })}
        </span>
      </div>

      <div className="mt-3 flex items-center justify-between text-sm text-neutral-600">
        <span>From: {message.from}</span>
        <span>{message.replyable ? "Replyable" : "FYI"}</span>
      </div>

      {message.replySuggestion && (
        <div className="mt-4 rounded-lg border border-primary/30 bg-primary/5 p-4">
          <div className="flex items-center justify-between text-xs text-neutral-500">
            <span>Suggested reply ({message.replySuggestion.model})</span>
            <span>
              Confidence {(message.replySuggestion.confidence * 100).toFixed(0)}
              %
            </span>
          </div>
          <pre className="mt-2 whitespace-pre-wrap text-sm text-neutral-800">
            {message.replySuggestion.content}
          </pre>
          <button
            type="button"
            className="mt-3 inline-flex items-center justify-center rounded-lg bg-primary px-3 py-2 text-xs font-semibold text-primary-foreground transition hover:bg-primary/90"
            onClick={() => {
              if (navigator?.clipboard?.writeText) {
                void navigator.clipboard.writeText(
                  message.replySuggestion!.content
                );
              } else {
                console.warn("Clipboard API not available in this browser.");
              }
            }}
          >
            Copy suggestion
          </button>
        </div>
      )}
    </article>
  );
}

export function InboxPage() {
  const { data, isLoading, isError } = useInbox();

  const messages = data?.messages ?? fallbackSnapshot.messages;
  const [categoryQuery, setCategoryQuery] = useState("");
  const normalizedQuery = categoryQuery.trim().toLowerCase();

  const filteredMessages = useMemo(() => {
    if (!normalizedQuery) {
      return messages;
    }
    return messages.filter((message) =>
      message.category.toLowerCase().includes(normalizedQuery)
    );
  }, [messages, normalizedQuery]);

  const stats = useMemo(
    () => computeCategoryStats(filteredMessages),
    [filteredMessages]
  );

  return (
    <section className="flex flex-col gap-6">
      <header className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900">Inbox</h1>
          <p className="text-sm text-neutral-600">
            Categorized emails with LLM-powered reply suggestions.
          </p>
        </div>
        <div className="flex items-center gap-3 text-sm text-neutral-500">
          {data?.syncing ? (
            <span className="animate-pulse text-primary">
              Sync in progress…
            </span>
          ) : (
            <span>
              Last synced{" "}
              {data?.lastSyncedAt
                ? formatDistanceToNow(new Date(data.lastSyncedAt), {
                    addSuffix: true,
                  })
                : "never"}
            </span>
          )}
        </div>
      </header>

      <div className="flex flex-col items-end gap-2 md:flex-col md:items-end md:justify-between">
        <p className="text-sm text-neutral-600 text-right">
          Filter categories 
        </p>
        <input
          type="search"
          value={categoryQuery}
          onChange={(event) => setCategoryQuery(event.target.value)}
          placeholder="Filter by category (e.g. finance, support)"
          className="w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm text-neutral-700 shadow-sm outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/30 md:w-72"
        />
      </div>

      <section className="grid gap-4 md:grid-cols-5">
        {Object.entries(stats).map(([category, count]) => (
          <div
            key={category}
            className="rounded-xl border border-neutral-200 bg-white p-4 text-sm shadow-sm"
          >
            <p className="text-xs uppercase tracking-wide text-neutral-500">
              {category.replace("_", " ")}
            </p>
            <p className="mt-2 text-2xl font-semibold text-neutral-900">
              {count}
            </p>
          </div>
        ))}
      </section>

      <section className="grid gap-4">
        {isError && (
          <div className="rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-700">
            Failed to load messages from the backend. Showing the latest cached
            snapshot.
          </div>
        )}
        {isLoading ? (
          <div className="grid gap-3">
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="h-32 animate-pulse rounded-xl bg-neutral-200/60"
              />
            ))}
          </div>
        ) : (
          <div className="grid gap-4">
            {filteredMessages.length === 0 ? (
              <div className="rounded-lg border border-neutral-200 bg-white px-4 py-6 text-center text-sm text-neutral-500">
                No messages match the category filter.
              </div>
            ) : (
              filteredMessages.map((message) => (
                <MessageCard key={message.id} message={message} />
              ))
            )}
          </div>
        )}
      </section>
    </section>
  );
}
